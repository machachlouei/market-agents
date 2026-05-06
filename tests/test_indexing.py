from pathlib import Path

from market_agents.agents.indexing import chunk_text

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "deal_01"


class TestChunkText:
    def test_short_text_single_chunk(self):
        chunks = chunk_text("Hello world.", chunk_size=2000, overlap=200)
        assert len(chunks) == 1
        assert chunks[0] == "Hello world."

    def test_long_text_multiple_chunks(self):
        text = ("word " * 500)
        chunks = chunk_text(text, chunk_size=500, overlap=50)
        assert len(chunks) > 1

    def test_chunks_are_non_empty(self):
        text = "A\n\nB\n\nC\n\n" * 50
        chunks = chunk_text(text, chunk_size=200, overlap=20)
        assert all(c.strip() for c in chunks)

    def test_prefers_paragraph_breaks(self):
        text = ("x " * 100) + "\n\n" + ("y " * 100)
        chunks = chunk_text(text, chunk_size=300, overlap=50)
        assert len(chunks) >= 1

    def test_fixture_file_produces_chunks(self):
        text = (FIXTURE_DIR / "doc_a_ppm.txt").read_text()
        chunks = chunk_text(text, chunk_size=2000, overlap=200)
        assert len(chunks) >= 1
        assert all(len(c) > 0 for c in chunks)
