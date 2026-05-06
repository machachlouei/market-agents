from pathlib import Path

from market_agents.agents.ingestion import detect_doc_type

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "deal_01"


class TestDetectDocType:
    def test_ppm(self):
        assert detect_doc_type(Path("acme_ppm.txt")) == "ppm"

    def test_pitch_deck(self):
        assert detect_doc_type(Path("fund_pitch_deck.txt")) == "pitch_deck"

    def test_memo(self):
        assert detect_doc_type(Path("investment_memo.txt")) == "memo"

    def test_unknown(self):
        assert detect_doc_type(Path("some_document.txt")) == "unknown"

    def test_fixture_doc_a(self):
        assert detect_doc_type(FIXTURE_DIR / "doc_a_ppm.txt") == "ppm"

    def test_fixture_doc_b(self):
        assert detect_doc_type(FIXTURE_DIR / "doc_b_pitch.txt") == "pitch_deck"
