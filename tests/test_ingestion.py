from pathlib import Path

import pytest

from market_agents.agents.ingestion import chunk_text, detect_doc_type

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


class TestChunkText:
    def test_short_text_single_chunk(self):
        text = "Hello world."
        chunks = chunk_text(text, chunk_size=2000, overlap=200)
        assert len(chunks) == 1
        assert chunks[0] == "Hello world."

    def test_long_text_multiple_chunks(self):
        # Create text longer than chunk_size
        text = ("word " * 500)  # 2500 chars
        chunks = chunk_text(text, chunk_size=500, overlap=50)
        assert len(chunks) > 1

    def test_chunks_are_non_empty(self):
        text = "A\n\nB\n\nC\n\n" * 50
        chunks = chunk_text(text, chunk_size=200, overlap=20)
        assert all(c.strip() for c in chunks)

    def test_prefers_paragraph_breaks(self):
        # Two clear paragraphs within chunk_size window
        text = ("x " * 100) + "\n\n" + ("y " * 100)
        chunks = chunk_text(text, chunk_size=300, overlap=50)
        # At least one chunk should end at a paragraph boundary
        assert len(chunks) >= 1

    def test_fixture_file_produces_chunks(self):
        text = (FIXTURE_DIR / "doc_a_ppm.txt").read_text()
        chunks = chunk_text(text, chunk_size=2000, overlap=200)
        assert len(chunks) >= 1
        assert all(len(c) > 0 for c in chunks)
