from pathlib import Path
from pydantic import BaseModel

from .document import Document, NormalizedDocument, RawDocument
from .claims import ExtractedClaim
from .analysis import Contradiction, FindingVerdict, Gap, InvestmentMemo


class DealInput(BaseModel):
    deal_id: str
    document_paths: list[Path]


class IngestionOutput(BaseModel):
    raw_documents: list[RawDocument]


class NormalizationInput(BaseModel):
    raw_documents: list[RawDocument]


class NormalizationOutput(BaseModel):
    documents: list[NormalizedDocument]


class IndexingInput(BaseModel):
    documents: list[NormalizedDocument]


class IndexingOutput(BaseModel):
    documents: list[Document]


class ExtractionOutput(BaseModel):
    claims: list[ExtractedClaim]


class ContradictionOutput(BaseModel):
    contradictions: list[Contradiction]


class GapOutput(BaseModel):
    gaps: list[Gap]


class EvidenceItem(BaseModel):
    chunk_id: str
    document_id: str
    text: str
    relevance: float
    topic: str


class EvidenceSet(BaseModel):
    by_topic: dict[str, list[EvidenceItem]] = {}
    items: list[EvidenceItem] = []


class RetrievalInput(BaseModel):
    claims: list[ExtractedClaim]
    contradictions: list[Contradiction]
    gaps: list[Gap]


class RetrievalOutput(BaseModel):
    evidence: EvidenceSet


class SynthesisInput(BaseModel):
    deal_id: str
    claims: list[ExtractedClaim]
    contradictions: list[Contradiction]
    gaps: list[Gap]
    evidence: EvidenceSet = EvidenceSet()


class SynthesisOutput(BaseModel):
    memo: InvestmentMemo


class VerificationInput(BaseModel):
    memo: InvestmentMemo
    claims: list[ExtractedClaim]


class VerificationOutput(BaseModel):
    memo: InvestmentMemo
    verdicts: list[FindingVerdict]


class PresentationInput(BaseModel):
    memo: InvestmentMemo


class PresentationOutput(BaseModel):
    memo: InvestmentMemo
