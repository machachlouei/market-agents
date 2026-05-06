from __future__ import annotations

from typing import TYPE_CHECKING

from ..config import Config
from ..models.messages import EvidenceItem, EvidenceSet, RetrievalInput, RetrievalOutput
from ..pipeline.trace import Tracer

if TYPE_CHECKING:
    from ..retrieval.embeddings import EmbeddingModel
    from ..retrieval.store import ChromaStore


class RetrievalAgent:
    """Pre-fetches evidence from the vector store, organized by topic.

    Builds one query per claim category encountered, plus per-gap and per-contradiction
    queries, then runs them and dedupes results. The resulting EvidenceSet primes
    synthesis without removing its ability to make follow-up search calls.

    Pure Python — no LLM required.
    """

    name = "RetrievalAgent"

    def __init__(self, config: Config, tracer: Tracer, embedder: EmbeddingModel, store: ChromaStore):
        self.config = config
        self.tracer = tracer
        self.embedder = embedder
        self.store = store

    def _build_queries(self, input: RetrievalInput) -> dict[str, str]:
        queries: dict[str, str] = {}
        for cat in {c.category.value for c in input.claims}:
            queries[f"category:{cat}"] = cat.replace("_", " ")
        for gap in input.gaps:
            queries[f"gap:{gap.field}"] = f"{gap.field.replace('_', ' ')}: {gap.context}"
        for c in input.contradictions:
            queries[f"contradiction:{c.id}"] = c.description
        return queries

    def run(self, input: RetrievalInput) -> RetrievalOutput:
        queries = self._build_queries(input)
        if not queries:
            self.tracer.log(agent=self.name, step="retrieved", topic_count=0, unique_chunks=0)
            return RetrievalOutput(evidence=EvidenceSet())

        topic_keys = list(queries.keys())
        embeddings = self.embedder.embed([queries[k] for k in topic_keys])

        by_topic: dict[str, list[EvidenceItem]] = {}
        seen_chunk_ids: set[str] = set()
        all_items: list[EvidenceItem] = []

        for topic, embedding in zip(topic_keys, embeddings):
            results = self.store.query(embedding, n_results=self.config.top_k)
            items = []
            for r in results:
                relevance = max(0.0, 1.0 - float(r["distance"]))
                item = EvidenceItem(
                    chunk_id=r["id"],
                    document_id=r["metadata"].get("document_id", ""),
                    text=r["text"],
                    relevance=relevance,
                    topic=topic,
                )
                items.append(item)
                if r["id"] not in seen_chunk_ids:
                    all_items.append(item)
                    seen_chunk_ids.add(r["id"])
            by_topic[topic] = items

        self.tracer.log(
            agent=self.name,
            step="retrieved",
            topic_count=len(queries),
            unique_chunks=len(all_items),
        )
        return RetrievalOutput(evidence=EvidenceSet(by_topic=by_topic, items=all_items))
