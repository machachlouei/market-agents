from ..agents.base import BaseAgent, ToolDefinition
from ..config import Config
from ..models.analysis import Finding, FindingVerdict, MemoStatus
from ..models.claims import ExtractedClaim
from ..models.messages import VerificationInput, VerificationOutput
from ..pipeline.trace import Tracer

SYSTEM_PROMPT = """\
You are a verification agent. Decide whether a finding is grounded in the cited claims.

Verdicts:
- supported: every quantitative or factual assertion in the finding can be traced to the cited claims
- partially_supported: some assertions are grounded, others are not in the claims
- unsupported: the finding cannot be substantiated from the cited claims

Be strict. If a number, date, or named entity in the finding does not appear in the
cited claims, return partially_supported or unsupported.

Call submit_verdict exactly once.\
"""


class VerificationAgent(BaseAgent):
    """Re-checks each finding against its cited evidence.

    Two passes:
      1. Deterministic — every supporting_claim_id must reference a real claim.
      2. LLM — the finding's text must be supported by the cited claims.

    If no findings survive verification the memo is marked ABSTAINED with a
    failure-contract narrative; otherwise PARTIAL or VERIFIED.
    """

    name = "VerificationAgent"
    system_prompt = SYSTEM_PROMPT

    def __init__(self, config: Config, tracer: Tracer):
        super().__init__(config, tracer)
        self._current_verdict: FindingVerdict | None = None

        self._register_tool(ToolDefinition(
            name="submit_verdict",
            description="Submit a verification verdict for a finding",
            input_schema={
                "type": "object",
                "properties": {
                    "verdict": {
                        "type": "string",
                        "enum": ["supported", "partially_supported", "unsupported"],
                    },
                    "reason": {"type": "string"},
                },
                "required": ["verdict", "reason"],
            },
            fn=self._submit_verdict,
        ))

    def _submit_verdict(self, verdict: str, reason: str) -> dict:
        self._current_verdict = FindingVerdict(
            finding_index=-1,
            verdict=verdict,
            reason=reason,
        )
        return {"status": "recorded"}

    def _verify_finding(
        self,
        finding: Finding,
        index: int,
        claims_by_id: dict[str, ExtractedClaim],
    ) -> FindingVerdict:
        if not finding.supporting_claim_ids:
            return FindingVerdict(
                finding_index=index,
                verdict="unsupported",
                reason="No supporting claim IDs cited",
            )
        missing = [cid for cid in finding.supporting_claim_ids if cid not in claims_by_id]
        if missing:
            return FindingVerdict(
                finding_index=index,
                verdict="unsupported",
                reason=f"Cited claim IDs not in extracted claims: {missing}",
            )

        cited = [claims_by_id[cid] for cid in finding.supporting_claim_ids]
        cited_text = "\n\n---\n\n".join(
            f"[claim {c.id[:8]}, source_chunk={c.source_chunk_id}]\n{c.text}"
            + (f"\n(value={c.value} {c.unit})" if c.value else "")
            for c in cited
        )
        self._current_verdict = None
        self._run_loop(
            f"Finding title: {finding.title}\n\n"
            f"Finding summary: {finding.summary}\n\n"
            f"Cited claims (the only evidence allowed):\n{cited_text}\n\n"
            "Decide whether the finding is supported by these claims."
        )
        if self._current_verdict is None:
            return FindingVerdict(
                finding_index=index,
                verdict="unsupported",
                reason="Verifier did not return a verdict",
            )
        return FindingVerdict(
            finding_index=index,
            verdict=self._current_verdict.verdict,
            reason=self._current_verdict.reason,
        )

    def run(self, input: VerificationInput) -> VerificationOutput:
        memo = input.memo
        claims_by_id = {c.id: c for c in input.claims}

        verdicts = [
            self._verify_finding(f, i, claims_by_id)
            for i, f in enumerate(memo.key_findings)
        ]

        kept: list[Finding] = []
        rejected: list[Finding] = []
        for finding, v in zip(memo.key_findings, verdicts):
            if v.verdict == "supported":
                kept.append(finding)
            else:
                rejected.append(finding)

        total = len(memo.key_findings)
        if total == 0 or not kept:
            status = MemoStatus.ABSTAINED
            abstention_reason = (
                "Verification rejected all findings — no claim survived re-grounding."
                if total > 0
                else "Synthesis produced no findings."
            )
            narrative = (
                f"[ABSTAINED] {abstention_reason} "
                "See contradictions and gaps for what was inspected."
            )
            overall_confidence = 0.0
        elif rejected:
            status = MemoStatus.PARTIAL
            abstention_reason = None
            narrative = memo.narrative
            overall_confidence = memo.overall_confidence * (len(kept) / total)
        else:
            status = MemoStatus.VERIFIED
            abstention_reason = None
            narrative = memo.narrative
            overall_confidence = memo.overall_confidence

        verified_memo = memo.model_copy(update={
            "key_findings": kept,
            "rejected_findings": rejected,
            "status": status,
            "abstention_reason": abstention_reason,
            "narrative": narrative,
            "overall_confidence": overall_confidence,
        })

        self.tracer.log(
            agent=self.name,
            step="verification_complete",
            kept=len(kept),
            rejected=len(rejected),
            status=status.value,
        )
        return VerificationOutput(memo=verified_memo, verdicts=verdicts)
