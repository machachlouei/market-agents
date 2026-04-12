# ADR-001: Multi-agent architecture

## Status
Accepted

## Decision
Use planner, retriever, analyst, and verifier agents.

## Rationale
Improves modularity, debugging, and reliability. Each agent has a single responsibility, typed I/O, and can be tested independently. Failures are localized and traceable.

## Tradeoffs
Higher complexity and latency.

**Mitigated by:** deterministic orchestrator for v1 (no LLM coordination overhead), per-agent timeouts, JSONL trace logs for debugging failures.
