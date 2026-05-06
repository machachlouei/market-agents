import uuid
from itertools import combinations

from ..agents.base import BaseAgent, ToolDefinition
from ..config import Config
from ..models.analysis import Contradiction
from ..models.claims import ClaimCategory, ExtractedClaim
from ..models.messages import ContradictionOutput, ExtractionOutput
from ..pipeline.trace import Tracer

SYSTEM_PROMPT = """\
You are a financial analyst reviewing claims extracted from investment documents.

You will be given pairs of claims from different source documents that may contradict each other.
Use the submit_contradiction tool if two claims are genuinely contradictory.

A contradiction exists when:
- Two claims make conflicting statements about the same fact or metric
- The conflict cannot be explained by different time periods or measurement contexts

Do not flag claims as contradictions if they simply describe different aspects of the same topic.\
"""

# Maximum qualitative pairs to send per LLM call (to stay within context limits)
MAX_PAIRS_PER_CALL = 10


class ContradictionAgent(BaseAgent):
    """Detects contradictions between claims.

    Two-pass approach:
    1. Deterministic: numeric claims with same category+unit but different values across docs
    2. LLM: qualitative claims in the same category from different documents
    """

    name = "ContradictionAgent"
    system_prompt = SYSTEM_PROMPT

    def __init__(self, config: Config, tracer: Tracer):
        super().__init__(config, tracer)
        self._contradictions: list[Contradiction] = []

        self._register_tool(ToolDefinition(
            name="submit_contradiction",
            description="Submit a detected contradiction between two claims",
            input_schema={
                "type": "object",
                "properties": {
                    "claim_a_id": {"type": "string"},
                    "claim_b_id": {"type": "string"},
                    "description": {
                        "type": "string",
                        "description": "Plain-English explanation of the conflict",
                    },
                    "severity": {"type": "string", "enum": ["high", "medium", "low"]},
                },
                "required": ["claim_a_id", "claim_b_id", "description", "severity"],
            },
            fn=self._submit_contradiction,
        ))

    def _submit_contradiction(
        self,
        claim_a_id: str,
        claim_b_id: str,
        description: str,
        severity: str,
    ) -> dict:
        c = Contradiction(
            id=str(uuid.uuid4()),
            claim_a_id=claim_a_id,
            claim_b_id=claim_b_id,
            description=description,
            severity=severity,
        )
        self._contradictions.append(c)
        return {"contradiction_id": c.id}

    def _numeric_pass(self, claims: list[ExtractedClaim]) -> set[tuple[str, str]]:
        """Flag numeric claims with same category+unit but different values across documents."""
        by_key: dict[tuple, list[ExtractedClaim]] = {}
        for claim in claims:
            if claim.value and claim.unit:
                key = (claim.category, claim.unit.lower())
                by_key.setdefault(key, []).append(claim)

        flagged: set[tuple[str, str]] = set()
        for (category, unit), group in by_key.items():
            for a, b in combinations(group, 2):
                if a.source_document_id != b.source_document_id and a.value != b.value:
                    self._contradictions.append(Contradiction(
                        id=str(uuid.uuid4()),
                        claim_a_id=a.id,
                        claim_b_id=b.id,
                        description=(
                            f"Conflicting {category.value} values: "
                            f"'{a.value} {unit}' (doc: {a.source_document_id}) vs "
                            f"'{b.value} {unit}' (doc: {b.source_document_id})"
                        ),
                        severity="high",
                    ))
                    flagged.add((a.id, b.id))

        return flagged

    def run(self, input: ExtractionOutput) -> ContradictionOutput:
        self._contradictions = []
        claims = input.claims

        already_flagged = self._numeric_pass(claims)
        self.tracer.log(
            agent=self.name,
            step="numeric_pass",
            contradictions_found=len(self._contradictions),
        )

        # LLM pass: qualitative cross-document pairs per category
        by_category: dict[ClaimCategory, list[ExtractedClaim]] = {}
        for claim in claims:
            if not (claim.value and claim.unit):
                by_category.setdefault(claim.category, []).append(claim)

        for category, group in by_category.items():
            pairs = [
                (a, b) for a, b in combinations(group, 2)
                if a.source_document_id != b.source_document_id
                and (a.id, b.id) not in already_flagged
            ]
            if not pairs:
                continue

            pairs_text = "\n\n---\n\n".join(
                f"Claim A (id={a.id}, doc={a.source_document_id}):\n{a.text}\n\n"
                f"Claim B (id={b.id}, doc={b.source_document_id}):\n{b.text}"
                for a, b in pairs[:MAX_PAIRS_PER_CALL]
            )
            self._run_loop(
                f"Review these {category.value} claim pairs from different documents "
                f"for contradictions:\n\n{pairs_text}"
            )

        self.tracer.log(
            agent=self.name,
            step="contradiction_complete",
            total_contradictions=len(self._contradictions),
        )
        return ContradictionOutput(contradictions=self._contradictions)
