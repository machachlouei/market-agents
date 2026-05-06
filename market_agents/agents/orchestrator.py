from pathlib import Path

from ..agents.contradiction import ContradictionAgent
from ..agents.extraction import ExtractionAgent
from ..agents.gap import GapAgent
from ..agents.indexing import IndexingAgent
from ..agents.ingestion import IngestionAgent
from ..agents.normalization import NormalizationAgent
from ..agents.presentation import PresentationAgent
from ..agents.retrieval import RetrievalAgent
from ..agents.synthesis import SynthesisAgent
from ..agents.verification import VerificationAgent
from ..models.analysis import InvestmentMemo
from ..models.messages import (
    DealInput,
    IndexingInput,
    NormalizationInput,
    PresentationInput,
    RetrievalInput,
    SynthesisInput,
    VerificationInput,
)
from ..pipeline.trace import Tracer


class Orchestrator:
    """Sequencer for the 9-stage research pipeline:
    Ingestion -> Normalization -> Indexing -> Extraction
    -> Reasoning (contradictions + gaps) -> Retrieval
    -> Synthesis -> Verification -> Presentation.

    No LLM in the coordinator — keeps the pipeline debuggable and reproducible.
    """

    name = "Orchestrator"

    def __init__(
        self,
        ingestion: IngestionAgent,
        normalization: NormalizationAgent,
        indexing: IndexingAgent,
        extraction: ExtractionAgent,
        contradiction: ContradictionAgent,
        gap: GapAgent,
        retrieval: RetrievalAgent,
        synthesis: SynthesisAgent,
        verification: VerificationAgent,
        presentation: PresentationAgent,
        tracer: Tracer,
    ):
        self.ingestion = ingestion
        self.normalization = normalization
        self.indexing = indexing
        self.extraction = extraction
        self.contradiction = contradiction
        self.gap = gap
        self.retrieval = retrieval
        self.synthesis = synthesis
        self.verification = verification
        self.presentation = presentation
        self.tracer = tracer

    def run(self, deal_id: str, document_paths: list[Path]) -> InvestmentMemo:
        deal_input = DealInput(deal_id=deal_id, document_paths=document_paths)
        self.tracer.log(
            agent=self.name,
            step="start",
            deal_id=deal_id,
            doc_count=len(document_paths),
        )

        ingestion_out = self.ingestion.run(deal_input)
        self.tracer.log(agent=self.name, step="ingestion_done", document_count=len(ingestion_out.raw_documents))

        normalization_out = self.normalization.run(
            NormalizationInput(raw_documents=ingestion_out.raw_documents)
        )
        self.tracer.log(agent=self.name, step="normalization_done", document_count=len(normalization_out.documents))

        indexing_out = self.indexing.run(IndexingInput(documents=normalization_out.documents))
        self.tracer.log(agent=self.name, step="indexing_done", document_count=len(indexing_out.documents))

        extraction_out = self.extraction.run(indexing_out)
        self.tracer.log(agent=self.name, step="extraction_done", claim_count=len(extraction_out.claims))

        contradiction_out = self.contradiction.run(extraction_out)
        self.tracer.log(agent=self.name, step="contradiction_done", contradiction_count=len(contradiction_out.contradictions))

        gap_out = self.gap.run(extraction_out)
        self.tracer.log(agent=self.name, step="gap_done", gap_count=len(gap_out.gaps))

        retrieval_out = self.retrieval.run(RetrievalInput(
            claims=extraction_out.claims,
            contradictions=contradiction_out.contradictions,
            gaps=gap_out.gaps,
        ))
        self.tracer.log(agent=self.name, step="retrieval_done", evidence_count=len(retrieval_out.evidence.items))

        synthesis_out = self.synthesis.run(SynthesisInput(
            deal_id=deal_id,
            claims=extraction_out.claims,
            contradictions=contradiction_out.contradictions,
            gaps=gap_out.gaps,
            evidence=retrieval_out.evidence,
        ))
        self.tracer.log(agent=self.name, step="synthesis_done", finding_count=len(synthesis_out.memo.key_findings))

        verification_out = self.verification.run(VerificationInput(
            memo=synthesis_out.memo,
            claims=extraction_out.claims,
        ))
        self.tracer.log(
            agent=self.name,
            step="verification_done",
            status=verification_out.memo.status.value,
            kept=len(verification_out.memo.key_findings),
            rejected=len(verification_out.memo.rejected_findings),
        )

        presentation_out = self.presentation.run(PresentationInput(memo=verification_out.memo))
        self.tracer.log(
            agent=self.name,
            step="presentation_done",
            chars=len(presentation_out.memo.rendered_markdown or ""),
        )

        return presentation_out.memo
