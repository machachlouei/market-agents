"""Tests for VerificationAgent's deterministic logic.

These tests cover the pre-LLM checks (missing claim IDs, no citations) and the
abstention/partial/verified state transitions, without making any network calls.
"""
from datetime import datetime, timezone

import pytest

from market_agents.agents.verification import VerificationAgent
from market_agents.config import Config
from market_agents.models.analysis import Finding, InvestmentMemo, MemoStatus
from market_agents.models.claims import ClaimCategory, ExtractedClaim
from market_agents.models.messages import VerificationInput
from market_agents.pipeline.trace import Tracer


def _config() -> Config:
    return Config(anthropic_api_key="test-key")


def _tracer(tmp_path) -> Tracer:
    return Tracer(deal_id="test", traces_dir=str(tmp_path))


def _claim(id: str = "c1") -> ExtractedClaim:
    return ExtractedClaim(
        id=id,
        text="Sample claim",
        category=ClaimCategory.FINANCIAL_METRIC,
        source_chunk_id="doc:chunk:0",
        source_document_id="doc",
        confidence=0.9,
    )


def _memo(findings: list[Finding]) -> InvestmentMemo:
    return InvestmentMemo(
        deal_id="deal_test",
        key_findings=findings,
        contradictions=[],
        gaps=[],
        narrative="A narrative.",
        overall_confidence=0.8,
        generated_at=datetime.now(timezone.utc),
    )


class TestDeterministicVerification:
    def test_finding_with_no_claims_is_unsupported(self, tmp_path):
        agent = VerificationAgent(_config(), _tracer(tmp_path))
        finding = Finding(title="t", summary="s", supporting_claim_ids=[], confidence=0.5)
        verdict = agent._verify_finding(finding, 0, claims_by_id={})
        assert verdict.verdict == "unsupported"
        assert "No supporting claim IDs" in verdict.reason

    def test_finding_with_unknown_claim_id_is_unsupported(self, tmp_path):
        agent = VerificationAgent(_config(), _tracer(tmp_path))
        finding = Finding(
            title="t", summary="s", supporting_claim_ids=["does-not-exist"], confidence=0.5,
        )
        verdict = agent._verify_finding(finding, 0, claims_by_id={"c1": _claim("c1")})
        assert verdict.verdict == "unsupported"
        assert "not in extracted claims" in verdict.reason


class TestAbstention:
    def test_no_findings_abstains(self, tmp_path):
        agent = VerificationAgent(_config(), _tracer(tmp_path))
        out = agent.run(VerificationInput(memo=_memo([]), claims=[]))
        assert out.memo.status == MemoStatus.ABSTAINED
        assert out.memo.overall_confidence == 0.0
        assert "[ABSTAINED]" in out.memo.narrative

    def test_all_findings_rejected_abstains(self, tmp_path):
        agent = VerificationAgent(_config(), _tracer(tmp_path))
        finding = Finding(title="t", summary="s", supporting_claim_ids=["bad"], confidence=0.5)
        out = agent.run(VerificationInput(memo=_memo([finding]), claims=[_claim("c1")]))
        assert out.memo.status == MemoStatus.ABSTAINED
        assert len(out.memo.key_findings) == 0
        assert len(out.memo.rejected_findings) == 1
