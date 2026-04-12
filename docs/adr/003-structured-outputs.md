# ADR-003: Structured outputs

## Status
Accepted

## Decision
All outputs must be structured (typed Pydantic models, serialized as JSON).

## Rationale
Improves determinism and evaluation. Structured outputs can be validated, tested against fixtures, and compared across runs. Free-text outputs cannot be evaluated systematically.

## Tradeoffs
Less flexible than free text.

**Mitigated by:** allowing a `narrative` field for human-readable prose within the structured envelope, so outputs remain readable without sacrificing schema enforcement.

**See also:** ADR-005 — source grounding policy requires structured outputs to carry `source_chunk_id` fields on every claim.
