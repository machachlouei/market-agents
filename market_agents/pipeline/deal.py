from pathlib import Path

from ..agents.contradiction import ContradictionAgent
from ..agents.extraction import ExtractionAgent
from ..agents.gap import GapAgent
from ..agents.indexing import IndexingAgent
from ..agents.ingestion import IngestionAgent
from ..agents.normalization import NormalizationAgent
from ..agents.orchestrator import Orchestrator
from ..agents.presentation import PresentationAgent
from ..agents.retrieval import RetrievalAgent
from ..agents.synthesis import SynthesisAgent
from ..agents.verification import VerificationAgent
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

    Runs the full 9-stage pipeline (ingestion -> normalization -> indexing
    -> extraction -> reasoning -> retrieval -> synthesis -> verification
    -> presentation) and returns a verified InvestmentMemo with rendered
    markdown attached.

    Args:
        deal_id: Unique identifier for this deal.
        document_paths: Paths to .txt or .md document files.
        config: Configuration. If None, loads from environment / .env file.

    Returns:
        InvestmentMemo with status (VERIFIED/PARTIAL/ABSTAINED), findings,
        contradictions, gaps, narrative, and rendered_markdown.
    """
    if config is None:
        config = Config()

    embedder = EmbeddingModel(config.embedding_model)
    store = ChromaStore(path=config.chroma_path)

    with Tracer(deal_id=deal_id, traces_dir=config.traces_dir) as tracer:
        orchestrator = Orchestrator(
            ingestion=IngestionAgent(config, tracer),
            normalization=NormalizationAgent(config, tracer),
            indexing=IndexingAgent(config, tracer, embedder, store),
            extraction=ExtractionAgent(config, tracer),
            contradiction=ContradictionAgent(config, tracer),
            gap=GapAgent(config, tracer),
            retrieval=RetrievalAgent(config, tracer, embedder, store),
            synthesis=SynthesisAgent(config, tracer, store, embedder),
            verification=VerificationAgent(config, tracer),
            presentation=PresentationAgent(config, tracer),
            tracer=tracer,
        )
        memo = orchestrator.run(deal_id=deal_id, document_paths=document_paths)
        memo.trace_path = str(tracer.path)

    return memo
