import re
import unicodedata

from ..config import Config
from ..models.document import NormalizedDocument
from ..models.messages import NormalizationInput, NormalizationOutput
from ..pipeline.trace import Tracer


def normalize_text(text: str) -> str:
    """Apply NFC unicode, dehyphenate line-broken words, collapse whitespace."""
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"-\n\s*", "", text)            # dehyphenate "long-\nword" → "longword"
    text = re.sub(r"[ \t]+", " ", text)            # collapse runs of horizontal whitespace
    text = "\n".join(line.strip() for line in text.split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", text)         # collapse 3+ blank lines to 2
    return text.strip()


class NormalizationAgent:
    """Cleans raw document text: NFC, whitespace, dehyphenation.

    Pure Python — no LLM required.
    """

    name = "NormalizationAgent"

    def __init__(self, config: Config, tracer: Tracer):
        self.config = config
        self.tracer = tracer

    def run(self, input: NormalizationInput) -> NormalizationOutput:
        documents = []
        for raw in input.raw_documents:
            normalized = normalize_text(raw.raw_text)
            documents.append(NormalizedDocument(
                id=raw.id,
                source_path=raw.source_path,
                doc_type=raw.doc_type,
                text=normalized,
            ))
            self.tracer.log(
                agent=self.name,
                step="normalized",
                document_id=raw.id,
                size_before=len(raw.raw_text),
                size_after=len(normalized),
            )
        return NormalizationOutput(documents=documents)
