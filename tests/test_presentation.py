from datetime import datetime, timezone

from market_agents.agents.presentation import PresentationAgent
from market_agents.config import Config
from market_agents.models.analysis import (
    Contradiction,
    Finding,
    Gap,
    InvestmentMemo,
    MemoStatus,
)
from market_agents.models.messages import PresentationInput
from market_agents.pipeline.trace import Tracer


def _config() -> Config:
    return Config(anthropic_api_key="test-key")


def _tracer(tmp_path) -> Tracer:
    return Tracer(deal_id="test", traces_dir=str(tmp_path))


def _memo(**overrides) -> InvestmentMemo:
    base = dict(
        deal_id="deal_test",
        key_findings=[
            Finding(
                title="Strong team",
                summary="20-year track record.",
                supporting_claim_ids=["abc12345"],
                confidence=0.9,
            ),
        ],
        contradictions=[],
        gaps=[],
        narrative="Narrative text.",
        overall_confidence=0.8,
        status=MemoStatus.VERIFIED,
        generated_at=datetime.now(timezone.utc),
    )
    base.update(overrides)
    return InvestmentMemo(**base)


class TestPresentation:
    def test_renders_verified_memo(self, tmp_path):
        agent = PresentationAgent(_config(), _tracer(tmp_path))
        out = agent.run(PresentationInput(memo=_memo()))
        md = out.memo.rendered_markdown
        assert md is not None
        assert "Investment Brief" in md
        assert "VERIFIED" in md
        assert "Strong team" in md

    def test_renders_partial_status(self, tmp_path):
        agent = PresentationAgent(_config(), _tracer(tmp_path))
        memo = _memo(
            status=MemoStatus.PARTIAL,
            rejected_findings=[
                Finding(title="Unsupported claim", summary="x", supporting_claim_ids=[], confidence=0.0),
            ],
        )
        out = agent.run(PresentationInput(memo=memo))
        md = out.memo.rendered_markdown
        assert "PARTIAL" in md
        assert "Rejected by Verifier" in md
        assert "Unsupported claim" in md

    def test_renders_abstention(self, tmp_path):
        agent = PresentationAgent(_config(), _tracer(tmp_path))
        memo = _memo(
            status=MemoStatus.ABSTAINED,
            abstention_reason="No findings survived verification.",
            key_findings=[],
            gaps=[Gap(field="target_irr", importance="required", context="missing")],
        )
        out = agent.run(PresentationInput(memo=memo))
        md = out.memo.rendered_markdown
        assert "ABSTAINED" in md
        assert "No findings survived" in md
        assert "target_irr" in md

    def test_renders_contradictions_section(self, tmp_path):
        agent = PresentationAgent(_config(), _tracer(tmp_path))
        memo = _memo(contradictions=[Contradiction(
            id="x",
            claim_a_id="a",
            claim_b_id="b",
            description="IRR conflict",
            severity="high",
        )])
        out = agent.run(PresentationInput(memo=memo))
        assert "Contradictions" in out.memo.rendered_markdown
        assert "IRR conflict" in out.memo.rendered_markdown
