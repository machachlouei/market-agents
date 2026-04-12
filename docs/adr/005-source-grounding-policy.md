# ADR-005: Source grounding policy

## Status
Accepted

## Decision
Every claim must be backed by a source. Each claim in structured output must carry a `source_chunk_id` referencing the chunk it was extracted from.

## Rationale
System operates in a high-stakes financial domain. Unsourced claims cannot be trusted, audited, or debugged. Trust is a system property, not a UX afterthought.

## Tradeoffs
Increased latency and complexity.

**Mitigated by:** extraction happening per-chunk (source reference is inherent), not as a post-hoc attribution step.

## When No Source Is Found
- The system must abstain or return a partial result with an explicit `Gap` annotation
- It must not generate unsourced claims to fill missing information
- Low-confidence outputs must be annotated with `confidence` < threshold, not suppressed
- The verifier must reject any output where a claim lacks a `source_chunk_id`

**See also:** ADR-003 — structured outputs are required to carry source citation fields.
