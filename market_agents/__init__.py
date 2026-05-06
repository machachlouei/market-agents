# Top-level imports are lazy to avoid pulling in heavy dependencies (sentence-transformers,
# chromadb) unless the user actually calls analyze_deal.
__all__ = ["analyze_deal", "InvestmentMemo"]


def __getattr__(name: str):
    if name == "analyze_deal":
        from .pipeline.deal import analyze_deal
        return analyze_deal
    if name == "InvestmentMemo":
        from .models.analysis import InvestmentMemo
        return InvestmentMemo
    raise AttributeError(f"module 'market_agents' has no attribute {name!r}")
