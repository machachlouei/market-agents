from datetime import datetime
from typing import Literal
from pydantic import BaseModel


class Contradiction(BaseModel):
    id: str
    claim_a_id: str
    claim_b_id: str
    description: str
    severity: Literal["high", "medium", "low"]


class Gap(BaseModel):
    field: str
    importance: Literal["required", "important", "optional"]
    context: str


class Finding(BaseModel):
    title: str
    summary: str
    supporting_claim_ids: list[str]
    confidence: float


class InvestmentMemo(BaseModel):
    deal_id: str
    key_findings: list[Finding]
    contradictions: list[Contradiction]
    gaps: list[Gap]
    narrative: str           # prose with inline [source: chunk_id] citations
    overall_confidence: float
    generated_at: datetime
    trace_path: str | None = None
