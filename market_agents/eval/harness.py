from pathlib import Path

from ..config import Config
from ..models.analysis import InvestmentMemo
from ..pipeline.deal import analyze_deal


def run_fixture(
    fixture_dir: Path,
    deal_id: str,
    config: Config | None = None,
) -> InvestmentMemo:
    """Run analyze_deal on a directory of .txt / .md fixture files."""
    doc_paths = sorted(fixture_dir.glob("*.txt")) + sorted(fixture_dir.glob("*.md"))
    if not doc_paths:
        raise ValueError(f"No .txt or .md files found in {fixture_dir}")
    return analyze_deal(deal_id=deal_id, document_paths=doc_paths, config=config)
