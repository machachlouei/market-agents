from pathlib import Path

from ..agents.contradiction import ContradictionAgent
from ..agents.extraction import ExtractionAgent
from ..agents.gap import GapAgent
from ..agents.ingestion import IngestionAgent
from ..agents.synthesis import SynthesisAgent
from ..models.analysis import InvestmentMemo
from ..models.messages import DealInput, SynthesisInput
from ..pipeline.trace import Tracer


class Orchestrator:
    """Deterministic sequencer of specialist agents.

    Runs agents in a fixed order and passes typed outputs between them.
    No LLM in the coordinator — keeps the pipeline debuggable and reproducible.
    """

    name = "Orchestrator"

    def __init__(
        self,
        ingestion: IngestionAgent,
        extraction: ExtractionAgent,
        contradiction: ContradictionAgent,
        gap: GapAgent,
        synthesis: SynthesisAgent,
        tracer: Tracer,
    ):
        self.ingestion = ingestion
        self.extraction = extraction
        self.contradiction = contradiction
        self.gap = gap
        self.synthesis = synthesis
        self.tracer = tracer

    def run(self, deal_id: str, document_paths: list[Path]) -> InvestmentMemo:
        input = DealInput(deal_id=deal_id, document_paths=document_paths)
        self.tracer.log(
            agent=self.name,
            step="start",
            deal_id=deal_id,
            doc_count=len(document_paths),
        )

        ingestion_out = self.ingestion.run(input)
        self.tracer.log(agent=self.name, step="ingestion_done", document_count=len(ingestion_out.documents))

        extraction_out = self.extraction.run(ingestion_out)
        self.tracer.log(agent=self.name, step="extraction_done", claim_count=len(extraction_out.claims))

        contradiction_out = self.contradiction.run(extraction_out)
        self.tracer.log(agent=self.name, step="contradiction_done", contradiction_count=len(contradiction_out.contradictions))

        gap_out = self.gap.run(extraction_out)
        self.tracer.log(agent=self.name, step="gap_done", gap_count=len(gap_out.gaps))

        synthesis_out = self.synthesis.run(SynthesisInput(
            deal_id=deal_id,
            claims=extraction_out.claims,
            contradictions=contradiction_out.contradictions,
            gaps=gap_out.gaps,
        ))
        self.tracer.log(agent=self.name, step="synthesis_done", finding_count=len(synthesis_out.memo.key_findings))

        return synthesis_out.memo
