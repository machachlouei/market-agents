from pathlib import Path

from ..config import Config
from ..models.document import RawDocument
from ..models.messages import DealInput, IngestionOutput
from ..pipeline.trace import Tracer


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


class IngestionAgent:
    """Loads raw text from document files. No normalization, chunking, or embedding.

    Pure Python — no LLM required.
    """

    name = "IngestionAgent"

    def __init__(self, config: Config, tracer: Tracer):
        self.config = config
        self.tracer = tracer

    def run(self, input: DealInput) -> IngestionOutput:
        raw_documents = []
        for path in input.document_paths:
            doc_id = path.stem.replace(" ", "_").lower()
            raw_text = path.read_text(encoding="utf-8")
            doc_type = detect_doc_type(path)
            raw_documents.append(RawDocument(
                id=doc_id,
                source_path=str(path),
                doc_type=doc_type,
                raw_text=raw_text,
            ))
            self.tracer.log(
                agent=self.name,
                step="loaded",
                document_id=doc_id,
                doc_type=doc_type,
                size_chars=len(raw_text),
            )
        return IngestionOutput(raw_documents=raw_documents)
