import uuid

import pytest

from market_agents.agents.contradiction import ContradictionAgent
from market_agents.models.claims import ClaimCategory, ExtractedClaim
from market_agents.models.messages import ExtractionOutput


def make_claim(
    category: ClaimCategory,
    text: str,
    doc_id: str,
    value: str | None = None,
    unit: str | None = None,
    confidence: float = 0.9,
) -> ExtractedClaim:
    chunk_id = f"{doc_id}:chunk:0"
    return ExtractedClaim(
        id=str(uuid.uuid4()),
        text=text,
        category=category,
        value=value,
        unit=unit,
        source_chunk_id=chunk_id,
        source_document_id=doc_id,
        confidence=confidence,
    )


class TestNumericContradictionPass:
    """Tests for the deterministic numeric contradiction detection."""

    def _run_numeric(self, claims: list[ExtractedClaim]) -> list:
        """Run only the numeric pass without instantiating a full agent."""
        agent = ContradictionAgent.__new__(ContradictionAgent)
        agent._contradictions = []
        return agent._numeric_pass(claims)

    def test_detects_irr_contradiction(self):
        claims = [
            make_claim(ClaimCategory.FINANCIAL_METRIC, "Target net IRR of 18-22%", "doc_a", value="18-22", unit="%"),
            make_claim(ClaimCategory.FINANCIAL_METRIC, "Target net IRR of 12-15%", "doc_b", value="12-15", unit="%"),
        ]
        flagged = self._run_numeric(claims)
        assert len(flagged) == 1

    def test_no_contradiction_same_value(self):
        claims = [
            make_claim(ClaimCategory.FINANCIAL_METRIC, "Management fee 2%", "doc_a", value="2", unit="%"),
            make_claim(ClaimCategory.FINANCIAL_METRIC, "Management fee 2%", "doc_b", value="2", unit="%"),
        ]
        flagged = self._run_numeric(claims)
        assert len(flagged) == 0

    def test_no_contradiction_same_document(self):
        claims = [
            make_claim(ClaimCategory.FINANCIAL_METRIC, "IRR 18-22%", "doc_a", value="18-22", unit="%"),
            make_claim(ClaimCategory.FINANCIAL_METRIC, "IRR 15-18%", "doc_a", value="15-18", unit="%"),
        ]
        flagged = self._run_numeric(claims)
        assert len(flagged) == 0

    def test_no_contradiction_different_units(self):
        claims = [
            make_claim(ClaimCategory.FINANCIAL_METRIC, "Fund size $100M", "doc_a", value="100", unit="USD"),
            make_claim(ClaimCategory.FINANCIAL_METRIC, "Target IRR 20%", "doc_b", value="20", unit="%"),
        ]
        flagged = self._run_numeric(claims)
        assert len(flagged) == 0

    def test_contradiction_stored_on_agent(self):
        agent = ContradictionAgent.__new__(ContradictionAgent)
        agent._contradictions = []
        claims = [
            make_claim(ClaimCategory.FINANCIAL_METRIC, "IRR 18-22%", "doc_a", value="18-22", unit="%"),
            make_claim(ClaimCategory.FINANCIAL_METRIC, "IRR 12-15%", "doc_b", value="12-15", unit="%"),
        ]
        agent._numeric_pass(claims)
        assert len(agent._contradictions) == 1
        assert agent._contradictions[0].severity == "high"
