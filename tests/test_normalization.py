from market_agents.agents.normalization import NormalizationAgent, normalize_text
from market_agents.config import Config
from market_agents.models.document import RawDocument
from market_agents.models.messages import NormalizationInput
from market_agents.pipeline.trace import Tracer


def _config() -> Config:
    return Config(anthropic_api_key="test-key")


def _tracer(tmp_path) -> Tracer:
    return Tracer(deal_id="test", traces_dir=str(tmp_path))


class TestNormalizeText:
    def test_collapses_horizontal_whitespace(self):
        assert normalize_text("hello    world") == "hello world"

    def test_dehyphenates_line_breaks(self):
        assert normalize_text("compre-\nhensive") == "comprehensive"

    def test_collapses_excess_blank_lines(self):
        assert normalize_text("a\n\n\n\nb") == "a\n\nb"

    def test_strips_leading_trailing(self):
        assert normalize_text("   text   ") == "text"

    def test_preserves_paragraph_boundaries(self):
        assert normalize_text("para1\n\npara2") == "para1\n\npara2"


class TestNormalizationAgent:
    def test_returns_normalized_documents(self, tmp_path):
        agent = NormalizationAgent(_config(), _tracer(tmp_path))
        raw = RawDocument(
            id="doc1",
            source_path="/tmp/doc1.txt",
            doc_type="ppm",
            raw_text="hello   world\n\n\nfoo-\nbar",
        )
        out = agent.run(NormalizationInput(raw_documents=[raw]))
        assert len(out.documents) == 1
        nd = out.documents[0]
        assert nd.id == "doc1"
        assert nd.doc_type == "ppm"
        assert "   " not in nd.text
        assert "foobar" in nd.text
