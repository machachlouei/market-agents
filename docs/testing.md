# Testing Strategy

## Rule
If it cannot be evaluated, it is not production-ready.

---

## Test Types

### Unit Tests
- Agent logic
- Retrieval functions

### Integration Tests
- Full pipeline execution

### Evaluation Tests
- Output correctness
- Faithfulness

---

## Definitions

### Faithfulness
A claim in the output is faithful if it can be traced to a specific source chunk by ID and the claim text is a direct quote or verifiable paraphrase of that chunk.

**Faithfulness score** = (# grounded claims) / (# total claims)

### Output Correctness
Evaluated against hand-labeled fixtures: a small set of deal inputs with known expected contradictions, gaps, and key findings.

**Correctness score** = % of expected items present in output, without false positives.

---

## Evaluation Criteria
- All claims are sourced
- Conflicts are surfaced
- Risks are identified

---

## Failure Types
- Hallucination (critical)
- Missing source (critical)
- Incorrect reasoning (high)
