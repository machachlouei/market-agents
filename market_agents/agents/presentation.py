from ..config import Config
from ..models.analysis import InvestmentMemo, MemoStatus
from ..models.messages import PresentationInput, PresentationOutput
from ..pipeline.trace import Tracer


class PresentationAgent:
    """Renders a verified InvestmentMemo to investor-readable markdown.

    Pure Python — no LLM required.
    """

    name = "PresentationAgent"

    def __init__(self, config: Config, tracer: Tracer):
        self.config = config
        self.tracer = tracer

    def run(self, input: PresentationInput) -> PresentationOutput:
        memo = input.memo
        if memo.status == MemoStatus.ABSTAINED:
            md = self._render_abstention(memo)
        else:
            md = self._render_memo(memo)

        rendered = memo.model_copy(update={"rendered_markdown": md})
        self.tracer.log(
            agent=self.name,
            step="rendered",
            status=memo.status.value,
            chars=len(md),
        )
        return PresentationOutput(memo=rendered)

    def _render_abstention(self, memo: InvestmentMemo) -> str:
        lines = [
            f"# Investment Brief — {memo.deal_id}",
            "",
            "**Status:** ABSTAINED",
            "",
            f"**Reason:** {memo.abstention_reason or 'unspecified'}",
            "",
            "No verified findings could be produced from the available sources.",
        ]
        if memo.gaps:
            lines.append("")
            lines.append("## Information Gaps Identified")
            for g in memo.gaps:
                lines.append(f"- **{g.field}** ({g.importance}): {g.context}")
        if memo.contradictions:
            lines.append("")
            lines.append("## Contradictions Surfaced")
            for c in memo.contradictions:
                lines.append(f"- ({c.severity}) {c.description}")
        return "\n".join(lines)

    def _render_memo(self, memo: InvestmentMemo) -> str:
        status_label = {
            MemoStatus.VERIFIED: "VERIFIED",
            MemoStatus.PARTIAL: "PARTIAL — some findings rejected by verification",
        }.get(memo.status, memo.status.value)

        lines = [
            f"# Investment Brief — {memo.deal_id}",
            "",
            f"**Status:** {status_label}",
            f"**Overall confidence:** {memo.overall_confidence:.2f}",
            "",
            "## Key Findings",
        ]
        for i, f in enumerate(memo.key_findings, 1):
            lines.append("")
            lines.append(f"### {i}. {f.title}")
            lines.append(f"_Confidence: {f.confidence:.2f}_")
            lines.append("")
            lines.append(f.summary)
            if f.supporting_claim_ids:
                cite_list = ", ".join(cid[:8] for cid in f.supporting_claim_ids)
                lines.append("")
                lines.append(f"**Supporting claims:** {cite_list}")

        if memo.rejected_findings:
            lines.append("")
            lines.append("## Rejected by Verifier")
            for f in memo.rejected_findings:
                lines.append(f"- ~~{f.title}~~")

        if memo.contradictions:
            lines.append("")
            lines.append("## Contradictions")
            for c in memo.contradictions:
                lines.append(f"- ({c.severity}) {c.description}")

        if memo.gaps:
            lines.append("")
            lines.append("## Information Gaps")
            for g in memo.gaps:
                lines.append(f"- **{g.field}** ({g.importance}): {g.context}")

        lines.append("")
        lines.append("## Narrative")
        lines.append(memo.narrative)

        return "\n".join(lines)
