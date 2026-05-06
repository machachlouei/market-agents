from datetime import datetime
from enum import Enum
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


class FindingVerdict(BaseModel):
    finding_index: int
    verdict: Literal["supported", "partially_supported", "unsupported"]
    reason: str


class MemoStatus(str, Enum):
    VERIFIED = "verified"      # all findings re-grounded against cited evidence
    PARTIAL = "partial"        # some findings dropped by verifier, memo still useful
    ABSTAINED = "abstained"    # too few findings survived — no investment-grade output


class InvestmentMemo(BaseModel):
    deal_id: str
    key_findings: list[Finding]
    rejected_findings: list[Finding] = []
    contradictions: list[Contradiction]
    gaps: list[Gap]
    narrative: str           # prose with inline [source: chunk_id] citations
    overall_confidence: float
    status: MemoStatus = MemoStatus.VERIFIED
    abstention_reason: str | None = None
    rendered_markdown: str | None = None
    generated_at: datetime
    trace_path: str | None = None
