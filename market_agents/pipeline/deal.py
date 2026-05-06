from pathlib import Path

from ..agents.contradiction import ContradictionAgent
from ..agents.extraction import ExtractionAgent
from ..agents.gap import GapAgent
from ..agents.ingestion import IngestionAgent
from ..agents.orchestrator import Orchestrator
from ..agents.synthesis import SynthesisAgent
from ..config import Config
from ..models.analysis import InvestmentMemo
from ..pipeline.trace import Tracer
from ..retrieval.embeddings import EmbeddingModel
from ..retrieval.store import ChromaStore


def analyze_deal(
    deal_id: str,
    document_paths: list[Path],
    config: Config | None = None,
) -> InvestmentMemo:
    """Analyze a private market deal from a set of plain-text documents.

    Args:
        deal_id: Unique identifier for this deal.
        document_paths: Paths to .txt or .md document files.
        config: Configuration. If None, loads from environment / .env file.

    Returns:
        InvestmentMemo with findings, contradictions, gaps, and narrative.
    """
    if config is None:
        config = Config()

    embedder = EmbeddingModel(config.embedding_model)
    store = ChromaStore(path=config.chroma_path)

    with Tracer(deal_id=deal_id, traces_dir=config.traces_dir) as tracer:
        orchestrator = Orchestrator(
            ingestion=IngestionAgent(config, tracer, embedder, store),
            extraction=ExtractionAgent(config, tracer),
            contradiction=ContradictionAgent(config, tracer),
            gap=GapAgent(config, tracer),
            synthesis=SynthesisAgent(config, tracer, store, embedder),
            tracer=tracer,
        )
        memo = orchestrator.run(deal_id=deal_id, document_paths=document_paths)
        memo.trace_path = str(tracer.path)

    return memo
