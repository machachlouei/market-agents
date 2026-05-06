from ..models.analysis import InvestmentMemo
from ..models.claims import ExtractedClaim


def faithfulness_score(memo: InvestmentMemo, claims: list[ExtractedClaim]) -> float:
    """Fraction of finding support claims that exist in the extracted claims set.

    A score of 1.0 means every claim ID cited in findings was actually extracted.
    A score < 1.0 indicates the agent cited non-existent claim IDs (hallucination).
    """
    claim_ids = {c.id for c in claims}
    all_supporting = [
        cid
        for finding in memo.key_findings
        for cid in finding.supporting_claim_ids
    ]
    if not all_supporting:
        return 0.0
    grounded = sum(1 for cid in all_supporting if cid in claim_ids)
    return grounded / len(all_supporting)


def has_source_citations(memo: InvestmentMemo) -> bool:
    """Check that the narrative contains at least one [source: ...] citation."""
    return "[source:" in memo.narrative.lower()


def contradictions_acknowledged(memo: InvestmentMemo) -> bool:
    """Check that contradictions (if any) are reflected in the narrative."""
    if not memo.contradictions:
        return True
    narrative_lower = memo.narrative.lower()
    return "contradiction" in narrative_lower or "conflict" in narrative_lower or "discrepan" in narrative_lower


def required_gaps_flagged(memo: InvestmentMemo) -> list[str]:
    """Return required gaps that are present in the memo's gap list."""
    return [g.field for g in memo.gaps if g.importance == "required"]
