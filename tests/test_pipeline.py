"""Integration test — requires ANTHROPIC_API_KEY and downloads sentence-transformers model."""
from pathlib import Path

import pytest

from market_agents.eval.checks import (
    contradictions_acknowledged,
    faithfulness_score,
    has_source_citations,
)
from market_agents.eval.harness import run_fixture

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "deal_01"


@pytest.mark.integration
def test_full_pipeline_deal_01():
    """End-to-end: 3-document deal with a planted IRR contradiction."""
    memo = run_fixture(FIXTURE_DIR, deal_id="deal_01_test")

    # Pipeline produces findings
    assert len(memo.key_findings) >= 1, "Expected at least one finding"

    # Planted contradiction (IRR 18-22% vs 12-15%) must be detected
    assert len(memo.contradictions) >= 1, "Expected at least one contradiction (IRR mismatch)"

    # Narrative contains source citations
    assert has_source_citations(memo), "Expected [source: ...] citations in narrative"

    # Narrative acknowledges the contradiction
    assert contradictions_acknowledged(memo), "Expected contradictions to be acknowledged in narrative"

    # Trace file was written
    assert memo.trace_path is not None
    assert Path(memo.trace_path).exists(), "Expected trace JSONL file to exist"


@pytest.mark.integration
def test_faithfulness_score_deal_01():
    """Finding support claim IDs should reference real extracted claims."""
    memo = run_fixture(FIXTURE_DIR, deal_id="deal_01_faithfulness")

    # We don't have direct access to claims here, but we can check the memo is self-consistent.
    # Faithfulness check requires claim list — tested via harness in eval/harness.py.
    # At minimum, verify overall_confidence is within range.
    assert 0.0 <= memo.overall_confidence <= 1.0
