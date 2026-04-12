# Product Specification

## Goal
Enable accredited investors to evaluate private market deals using AI.

---

## Core Use Case
User provides a deal document set and asks:
"What should I know about this deal?"

System returns:
- structured summary of the deal
- key risks and uncertainties
- comparable deals and market context
- sourced evidence for each finding
- explicit gaps and contradictions

Note: The system produces analysis, not investment decisions. Automated investment recommendations are a non-goal for v1.

---

## Key Features
- Deal analysis
- Market comparison
- Risk identification
- Source-backed insights
- Explicit contradiction and gap surfacing

---

## Non-Goals (v1)
- Full automation of investment decisions
- Real-time or streaming data
- PDF/DOCX parsing (plain text only in v1)
- Fine-tuning models
- UI beyond structured text output

---

## Success Criteria
- Every claim in the output is traceable to a source document and chunk
- Contradictions between sources are surfaced, not hidden
- Missing required information is explicitly flagged
- Engineers can reproduce any output from its trace log
- Evaluation framework can detect regressions between versions

---

## Constraints
- No hallucinations
- Must show sources
- Must show uncertainty
