from ..config import Config
from ..models.analysis import Gap
from ..models.messages import ExtractionOutput, GapOutput
from ..pipeline.trace import Tracer

# Fields required for a complete private markets investment memo
REQUIRED_FIELDS: list[dict] = [
    {
        "field": "fund_strategy",
        "importance": "required",
        "context": "Core investment thesis and strategy",
        "keywords": ["strategy", "thesis", "focus", "invest", "sector", "approach"],
    },
    {
        "field": "target_irr",
        "importance": "required",
        "context": "Expected return (IRR or multiple)",
        "keywords": ["irr", "return", "multiple", "moic", "target return", "net return"],
    },
    {
        "field": "fund_size",
        "importance": "required",
        "context": "Total fund size and minimum investment",
        "keywords": ["fund size", "capital", "raise", "commitments", "aum", "million", "billion"],
    },
    {
        "field": "management_fee",
        "importance": "required",
        "context": "Annual management fee structure",
        "keywords": ["management fee", "annual fee", "mgmt fee", "2%", "1.5%"],
    },
    {
        "field": "carried_interest",
        "importance": "required",
        "context": "Carried interest / profit share",
        "keywords": ["carried interest", "carry", "profit share", "20%", "hurdle"],
    },
    {
        "field": "investment_team",
        "importance": "required",
        "context": "Key personnel and their backgrounds",
        "keywords": ["team", "partner", "principal", "managing director", "gp", "experience"],
    },
    {
        "field": "track_record",
        "importance": "important",
        "context": "Historical performance of the team or fund",
        "keywords": ["track record", "prior fund", "historical", "realized", "performance", "previous fund"],
    },
    {
        "field": "exit_strategy",
        "importance": "important",
        "context": "How and when investments will be exited",
        "keywords": ["exit", "ipo", "sale", "secondary", "liquidity", "hold period"],
    },
    {
        "field": "risk_factors",
        "importance": "required",
        "context": "Key risks disclosed to investors",
        "keywords": ["risk", "uncertainty", "challenge", "concern", "downside"],
    },
    {
        "field": "market_opportunity",
        "importance": "important",
        "context": "Target market size and opportunity",
        "keywords": ["market", "tam", "opportunity", "addressable", "sector size", "billion"],
    },
]


class GapAgent:
    """Checks extracted claims against required fields and returns missing information.

    Pure Python — no LLM required.
    """

    name = "GapAgent"

    def __init__(self, config: Config, tracer: Tracer):
        self.config = config
        self.tracer = tracer

    def run(self, input: ExtractionOutput) -> GapOutput:
        all_claim_text = " ".join(c.text.lower() for c in input.claims)

        gaps = []
        for field_def in REQUIRED_FIELDS:
            covered = any(kw in all_claim_text for kw in field_def["keywords"])
            if not covered:
                gaps.append(Gap(
                    field=field_def["field"],
                    importance=field_def["importance"],
                    context=field_def["context"],
                ))

        self.tracer.log(
            agent=self.name,
            step="gap_check",
            fields_checked=len(REQUIRED_FIELDS),
            gaps_found=len(gaps),
            gap_fields=[g.field for g in gaps],
        )
        return GapOutput(gaps=gaps)
