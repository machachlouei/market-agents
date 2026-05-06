import uuid

from ..agents.base import BaseAgent, ToolDefinition
from ..config import Config
from ..models.claims import ClaimCategory, ExtractedClaim
from ..models.messages import ExtractionOutput, IngestionOutput
from ..pipeline.trace import Tracer

SYSTEM_PROMPT = """\
You are a financial document analyst. Extract factual claims from investment document text.

For each claim:
- State it concisely and precisely
- Identify its category: financial_metric, operational, market, team, risk, or strategy
- If numeric, extract the value and unit separately (e.g. value="18-22", unit="%")
- Assign confidence (0.0–1.0) based on how clearly the claim is stated in the text

Use the submit_claim tool for every significant claim. Only extract claims explicitly stated
in the text. Do not infer, extrapolate, or add information not present.\
"""


class ExtractionAgent(BaseAgent):
    """Extracts structured claims from document chunks using Claude tool use."""

    name = "ExtractionAgent"
    system_prompt = SYSTEM_PROMPT

    def __init__(self, config: Config, tracer: Tracer):
        super().__init__(config, tracer)
        self._claims: list[ExtractedClaim] = []
        self._current_chunk_id: str = ""
        self._current_doc_id: str = ""

        self._register_tool(ToolDefinition(
            name="submit_claim",
            description="Submit an extracted claim from the document text",
            input_schema={
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "The claim text"},
                    "category": {
                        "type": "string",
                        "enum": [c.value for c in ClaimCategory],
                        "description": "Claim category",
                    },
                    "value": {
                        "type": "string",
                        "description": "Numeric value if applicable (e.g. '18-22')",
                    },
                    "unit": {
                        "type": "string",
                        "description": "Unit of measurement (%, USD, x, years, etc.)",
                    },
                    "confidence": {
                        "type": "number",
                        "description": "Confidence score 0.0–1.0",
                    },
                },
                "required": ["text", "category", "confidence"],
            },
            fn=self._submit_claim,
        ))

    def _submit_claim(
        self,
        text: str,
        category: str,
        confidence: float,
        value: str | None = None,
        unit: str | None = None,
    ) -> dict:
        claim = ExtractedClaim(
            id=str(uuid.uuid4()),
            text=text,
            category=ClaimCategory(category),
            value=value,
            unit=unit,
            source_chunk_id=self._current_chunk_id,
            source_document_id=self._current_doc_id,
            confidence=confidence,
        )
        self._claims.append(claim)
        return {"claim_id": claim.id}

    def run(self, input: IngestionOutput) -> ExtractionOutput:
        self._claims = []
        for doc in input.documents:
            for chunk in doc.chunks:
                self._current_chunk_id = chunk.id
                self._current_doc_id = doc.id
                self._run_loop(
                    f"Extract all claims from this document chunk.\n\n"
                    f"Document: {doc.id} (type: {doc.doc_type})\n"
                    f"Chunk {chunk.index}:\n\n{chunk.text}"
                )
        self.tracer.log(
            agent=self.name,
            step="extraction_complete",
            total_claims=len(self._claims),
        )
        return ExtractionOutput(claims=self._claims)
