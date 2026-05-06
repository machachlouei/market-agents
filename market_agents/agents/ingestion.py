from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from ..config import Config
from ..models.document import Chunk, Document
from ..models.messages import DealInput, IngestionOutput
from ..pipeline.trace import Tracer

if TYPE_CHECKING:
    from ..retrieval.embeddings import EmbeddingModel
    from ..retrieval.store import ChromaStore


def detect_doc_type(path: Path) -> str:
    name = path.stem.lower()
    if any(k in name for k in ("ppm", "private_placement", "offering", "memorandum")):
        return "ppm"
    if any(k in name for k in ("pitch", "deck", "presentation")):
        return "pitch_deck"
    if any(k in name for k in ("filing", "10k", "10q", "8k", "annual")):
        return "filing"
    if any(k in name for k in ("memo", "note", "brief", "summary")):
        return "memo"
    return "unknown"


def chunk_text(text: str, chunk_size: int = 2000, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks, preferring paragraph boundaries."""
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            para_break = text.rfind("\n\n", start, end)
            if para_break > start + overlap:
                end = para_break
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end - overlap
    return chunks


class IngestionAgent:
    """Loads plain-text documents, chunks them, embeds, and stores in ChromaDB.

    Pure Python — no LLM required.
    """

    name = "IngestionAgent"

    def __init__(self, config: Config, tracer: Tracer, embedder: EmbeddingModel, store: ChromaStore):
        self.config = config
        self.tracer = tracer
        self.embedder = embedder
        self.store = store

    def run(self, input: DealInput) -> IngestionOutput:
        documents = []
        for path in input.document_paths:
            doc_id = path.stem.replace(" ", "_").lower()
            text = path.read_text(encoding="utf-8")
            doc_type = detect_doc_type(path)
            raw_chunks = chunk_text(text, self.config.chunk_size, self.config.chunk_overlap)

            chunks = [
                Chunk(id=f"{doc_id}:chunk:{i}", document_id=doc_id, text=c, index=i)
                for i, c in enumerate(raw_chunks)
            ]
            documents.append(Document(
                id=doc_id,
                source_path=str(path),
                doc_type=doc_type,
                chunks=chunks,
            ))

            if chunks:
                embeddings = self.embedder.embed([c.text for c in chunks])
                self.store.upsert_chunks(
                    chunk_ids=[c.id for c in chunks],
                    texts=[c.text for c in chunks],
                    embeddings=embeddings,
                    metadatas=[
                        {"document_id": doc_id, "doc_type": doc_type, "index": c.index}
                        for c in chunks
                    ],
                )

            self.tracer.log(
                agent=self.name,
                step="ingested",
                document_id=doc_id,
                doc_type=doc_type,
                chunk_count=len(chunks),
            )

        return IngestionOutput(documents=documents)
