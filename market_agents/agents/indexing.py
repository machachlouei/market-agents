from __future__ import annotations

from typing import TYPE_CHECKING

from ..config import Config
from ..models.document import Chunk, Document
from ..models.messages import IndexingInput, IndexingOutput
from ..pipeline.trace import Tracer

if TYPE_CHECKING:
    from ..retrieval.embeddings import EmbeddingModel
    from ..retrieval.store import ChromaStore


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


class IndexingAgent:
    """Chunks normalized text, embeds chunks, and upserts them to the vector store.

    Pure Python — no LLM required.
    """

    name = "IndexingAgent"

    def __init__(self, config: Config, tracer: Tracer, embedder: EmbeddingModel, store: ChromaStore):
        self.config = config
        self.tracer = tracer
        self.embedder = embedder
        self.store = store

    def run(self, input: IndexingInput) -> IndexingOutput:
        documents = []
        for nd in input.documents:
            raw_chunks = chunk_text(nd.text, self.config.chunk_size, self.config.chunk_overlap)
            chunks = [
                Chunk(id=f"{nd.id}:chunk:{i}", document_id=nd.id, text=c, index=i)
                for i, c in enumerate(raw_chunks)
            ]
            documents.append(Document(
                id=nd.id,
                source_path=nd.source_path,
                doc_type=nd.doc_type,
                chunks=chunks,
            ))

            if chunks:
                embeddings = self.embedder.embed([c.text for c in chunks])
                self.store.upsert_chunks(
                    chunk_ids=[c.id for c in chunks],
                    texts=[c.text for c in chunks],
                    embeddings=embeddings,
                    metadatas=[
                        {"document_id": nd.id, "doc_type": nd.doc_type, "index": c.index}
                        for c in chunks
                    ],
                )

            self.tracer.log(
                agent=self.name,
                step="indexed",
                document_id=nd.id,
                doc_type=nd.doc_type,
                chunk_count=len(chunks),
            )
        return IndexingOutput(documents=documents)
