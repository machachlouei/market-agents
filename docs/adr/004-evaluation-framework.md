# ADR-004: Evaluation framework

## Status
Accepted

## Decision
Build custom evaluation metrics for reasoning quality.

## Rationale
Standard ML metrics (accuracy, F1) are insufficient for a reasoning system operating on noisy, ambiguous financial data with no single ground truth.

## Tradeoffs
Requires ongoing tuning.

**Mitigated by:** starting with a small set of well-defined metrics and expanding over time.

## Initial Metrics
- **Faithfulness** — % of output claims traceable to a source chunk
- **Contradiction recall** — % of planted contradictions detected in test fixtures
- **Gap recall** — % of required fields correctly flagged as missing when absent
- **False positive rate** — % of output claims that are unsupported or fabricated
