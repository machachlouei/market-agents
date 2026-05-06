import uuid

from market_agents.agents.gap import GapAgent
from market_agents.config import Config
from market_agents.models.claims import ClaimCategory, ExtractedClaim
from market_agents.models.messages import ExtractionOutput
from market_agents.pipeline.trace import Tracer


def _make_config() -> Config:
    return Config(anthropic_api_key="test-key")


def _make_tracer(tmp_path) -> Tracer:
    return Tracer(deal_id="test", traces_dir=str(tmp_path))


def make_claim(text: str, category: ClaimCategory = ClaimCategory.FINANCIAL_METRIC) -> ExtractedClaim:
    return ExtractedClaim(
        id=str(uuid.uuid4()),
        text=text,
        category=category,
        source_chunk_id="doc:chunk:0",
        source_document_id="doc",
        confidence=0.9,
    )


class TestGapAgent:
    def test_flags_missing_required_field(self, tmp_path):
        config = _make_config()
        tracer = _make_tracer(tmp_path)
        agent = GapAgent(config, tracer)

        # Claims have no mention of target_irr
        claims = [make_claim("The fund focuses on enterprise software companies.")]
        output = agent.run(ExtractionOutput(claims=claims))

        gap_fields = [g.field for g in output.gaps]
        assert "target_irr" in gap_fields

    def test_does_not_flag_covered_field(self, tmp_path):
        config = _make_config()
        tracer = _make_tracer(tmp_path)
        agent = GapAgent(config, tracer)

        claims = [
            make_claim("The fund targets a net IRR of 18-22%."),
            make_claim("Management fee is 2% per annum."),
            make_claim("The team has 20 years of experience."),
            make_claim("20% carried interest with 8% hurdle."),
            make_claim("Fund size is $100 million."),
            make_claim("Investment strategy focuses on enterprise SaaS."),
            make_claim("Risk factors include illiquidity and market risk."),
        ]
        output = agent.run(ExtractionOutput(claims=claims))

        gap_fields = [g.field for g in output.gaps]
        assert "target_irr" not in gap_fields
        assert "management_fee" not in gap_fields
        assert "fund_strategy" not in gap_fields

    def test_empty_claims_returns_all_required_gaps(self, tmp_path):
        config = _make_config()
        tracer = _make_tracer(tmp_path)
        agent = GapAgent(config, tracer)

        output = agent.run(ExtractionOutput(claims=[]))
        required_gaps = [g for g in output.gaps if g.importance == "required"]
        assert len(required_gaps) > 0

    def test_gap_importance_is_valid(self, tmp_path):
        config = _make_config()
        tracer = _make_tracer(tmp_path)
        agent = GapAgent(config, tracer)

        output = agent.run(ExtractionOutput(claims=[]))
        for gap in output.gaps:
            assert gap.importance in ("required", "important", "optional")
