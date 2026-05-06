from enum import Enum
from pydantic import BaseModel


class ClaimCategory(str, Enum):
    FINANCIAL_METRIC = "financial_metric"
    OPERATIONAL = "operational"
    MARKET = "market"
    TEAM = "team"
    RISK = "risk"
    STRATEGY = "strategy"


class ExtractedClaim(BaseModel):
    id: str
    text: str
    category: ClaimCategory
    value: str | None = None   # numeric value if applicable
    unit: str | None = None    # "%", "USD", "x", "years", etc.
    source_chunk_id: str
    source_document_id: str
    confidence: float          # 0.0–1.0
