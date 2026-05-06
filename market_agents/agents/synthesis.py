from datetime import datetime, timezone

from ..agents.base import BaseAgent, ToolDefinition
from ..config import Config
from ..models.analysis import Finding, InvestmentMemo
from ..models.messages import SynthesisInput, SynthesisOutput
from ..pipeline.trace import Tracer
from ..retrieval.embeddings import EmbeddingModel
from ..retrieval.store import ChromaStore

SYSTEM_PROMPT = """\
You are a senior investment analyst preparing a research memo for an accredited investor.

You have:
- Extracted claims from deal documents (in the user message)
- A search tool to retrieve verbatim supporting evidence from source chunks
- Tools to submit key findings and finalize the memo

Your memo must:
1. Identify 3–5 key findings with supporting evidence (use search_chunks before each finding)
2. Acknowledge all contradictions explicitly — do not hide or resolve them
3. Flag all information gaps
4. Include [source: chunk_id] citations for important claims in the narrative
5. Reflect calibrated confidence — state uncertainty clearly

Do not introduce information not present in the source documents.
Call finalize_memo once when complete.\
"""


class SynthesisAgent(BaseAgent):
    """Synthesizes claims, contradictions, and gaps into an InvestmentMemo."""

    name = "SynthesisAgent"
    system_prompt = SYSTEM_PROMPT

    def __init__(self, config: Config, tracer: Tracer, store: ChromaStore, embedder: EmbeddingModel):
        super().__init__(config, tracer)
        self.store = store
        self.embedder = embedder
        self._findings: list[Finding] = []
        self._memo: InvestmentMemo | None = None
        self._input: SynthesisInput | None = None

        self._register_tool(ToolDefinition(
            name="search_chunks",
            description="Search source document chunks for relevant evidence",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "n_results": {
                        "type": "integer",
                        "description": "Number of results to return (default 5)",
                    },
                },
                "required": ["query"],
            },
            fn=self._search_chunks,
        ))

        self._register_tool(ToolDefinition(
            name="submit_finding",
            description="Submit a key finding for the investment memo",
            input_schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "summary": {"type": "string"},
                    "supporting_claim_ids": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "IDs of extracted claims that support this finding",
                    },
                    "confidence": {"type": "number", "description": "Confidence 0.0–1.0"},
                },
                "required": ["title", "summary", "supporting_claim_ids", "confidence"],
            },
            fn=self._submit_finding,
        ))

        self._register_tool(ToolDefinition(
            name="finalize_memo",
            description="Finalize the investment memo with a narrative section",
            input_schema={
                "type": "object",
                "properties": {
                    "narrative": {
                        "type": "string",
                        "description": (
                            "Full memo narrative. Must include [source: chunk_id] citations "
                            "and explicitly acknowledge contradictions and gaps."
                        ),
                    },
                    "overall_confidence": {
                        "type": "number",
                        "description": "Overall confidence in the analysis (0.0–1.0)",
                    },
                },
                "required": ["narrative", "overall_confidence"],
            },
            fn=self._finalize_memo,
        ))

    def _search_chunks(self, query: str, n_results: int = 5) -> list[dict]:
        embedding = self.embedder.embed([query])[0]
        return self.store.query(embedding, n_results=n_results)

    def _submit_finding(
        self,
        title: str,
        summary: str,
        supporting_claim_ids: list[str],
        confidence: float,
    ) -> dict:
        finding = Finding(
            title=title,
            summary=summary,
            supporting_claim_ids=supporting_claim_ids,
            confidence=confidence,
        )
        self._findings.append(finding)
        return {"finding_index": len(self._findings) - 1}

    def _finalize_memo(self, narrative: str, overall_confidence: float) -> dict:
        assert self._input is not None
        self._memo = InvestmentMemo(
            deal_id=self._input.deal_id,
            key_findings=self._findings,
            contradictions=self._input.contradictions,
            gaps=self._input.gaps,
            narrative=narrative,
            overall_confidence=overall_confidence,
            generated_at=datetime.now(timezone.utc),
        )
        return {"status": "memo_finalized"}

    def run(self, input: SynthesisInput) -> SynthesisOutput:
        self._findings = []
        self._memo = None
        self._input = input

        claims_text = "\n".join(
            f"[{c.id[:8]}] ({c.category.value}, conf={c.confidence:.1f}): {c.text}"
            + (f" [{c.value} {c.unit}]" if c.value else "")
            for c in input.claims
        )
        contradictions_text = "\n".join(
            f"CONTRADICTION severity={c.severity}: {c.description} "
            f"(claim_a={c.claim_a_id[:8]}, claim_b={c.claim_b_id[:8]})"
            for c in input.contradictions
        ) or "None detected."
        gaps_text = "\n".join(
            f"GAP [{g.field}] importance={g.importance}: {g.context}"
            for g in input.gaps
        ) or "None identified."

        evidence_text = "None pre-fetched."
        if input.evidence.by_topic:
            blocks = []
            for topic, items in input.evidence.by_topic.items():
                blocks.append(f"### {topic}")
                for it in items[:3]:
                    excerpt = it.text[:300].replace("\n", " ")
                    blocks.append(f"- [chunk:{it.chunk_id}] (rel={it.relevance:.2f}) {excerpt}")
            evidence_text = "\n".join(blocks)

        self._run_loop(
            f"Prepare an investment memo for deal: {input.deal_id}\n\n"
            f"EXTRACTED CLAIMS:\n{claims_text}\n\n"
            f"PRE-FETCHED EVIDENCE (by topic):\n{evidence_text}\n\n"
            f"CONTRADICTIONS:\n{contradictions_text}\n\n"
            f"INFORMATION GAPS:\n{gaps_text}"
        )

        # Fallback if agent did not call finalize_memo
        if self._memo is None:
            self._memo = InvestmentMemo(
                deal_id=input.deal_id,
                key_findings=self._findings,
                contradictions=input.contradictions,
                gaps=input.gaps,
                narrative="[Synthesis incomplete — agent did not call finalize_memo]",
                overall_confidence=0.0,
                generated_at=datetime.now(timezone.utc),
            )

        return SynthesisOutput(memo=self._memo)
