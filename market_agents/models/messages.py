from pathlib import Path
from pydantic import BaseModel

from .document import Document
from .claims import ExtractedClaim
from .analysis import Contradiction, Gap, InvestmentMemo


class DealInput(BaseModel):
    deal_id: str
    document_paths: list[Path]


class IngestionOutput(BaseModel):
    documents: list[Document]


class ExtractionOutput(BaseModel):
    claims: list[ExtractedClaim]


class ContradictionOutput(BaseModel):
    contradictions: list[Contradiction]


class GapOutput(BaseModel):
    gaps: list[Gap]


class SynthesisInput(BaseModel):
    deal_id: str
    claims: list[ExtractedClaim]
    contradictions: list[Contradiction]
    gaps: list[Gap]


class SynthesisOutput(BaseModel):
    memo: InvestmentMemo
