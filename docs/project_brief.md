# Project Brief: AI-Native Private Markets Research Analyst

## Overview

We are building an AI-native system that helps investors research, evaluate, and make decisions on private market investment opportunities.

This system ingests fragmented, noisy, and sometimes contradictory data sources (e.g., PPMs, pitch decks, filings, internal memos, market data, news) and produces structured, explainable, and well-sourced insights.

This is not a chatbot. This is a reasoning system used for real financial decisions.

## Goals

- Produce high-quality, source-linked analysis of private investment opportunities
- Combine LLM reasoning with retrieval, structured data, and deterministic tools
- Surface contradictions, uncertainties, and missing information explicitly
- Enable trust through explainability, traceability, and evaluation
- Support iterative improvement through evaluation and observability

## Non-Goals (v1)

- Full automation of investment decisions
- Perfect coverage of all possible data sources
- Real-time streaming data integration
- UI/UX polish beyond basic output formatting
- Fine-tuning models (prefer prompt + system design first)

## Core User Workflow

1. User provides a deal (documents + context)
2. System ingests and normalizes documents
3. System retrieves relevant evidence
4. System extracts structured claims and metrics
5. System detects contradictions and missing evidence
6. System analyzes comparable deals and context
7. System synthesizes findings into an investment memo
8. System surfaces:
   - supporting evidence
   - contradictory signals
   - unknowns and gaps
   - calibrated confidence

## Key Requirements

### Trust
- Every important claim must be traceable to a source
- Contradictions must not be hidden
- Missing evidence must be explicitly stated
- The system must be able to abstain when uncertain

### Reasoning over generation
- The system should reason in structured steps
- Memo generation is the final step, not the primary logic
- Intermediate artifacts must be inspectable

### Data reality
- Data is messy, incomplete, and inconsistent
- Multiple sources may conflict
- There is no single source of truth

### Reliability
- Multi-step workflows must be debuggable
- Failures must be observable and classifiable
- Outputs must be reproducible

### Evaluation
- The system must support evaluation of:
  - reasoning quality
  - faithfulness to sources
  - latency and cost
- Regression testing must be possible

## First Vertical Slice (v1)

Input:
- One deal document set (parsed text)
- Small set of external context (optional)

Output:
- Structured extracted claims
- Identified contradictions (if any)
- Identified missing key information
- 3–5 key findings
- Source-linked investment memo
- Confidence and uncertainty annotations

Constraints:
- Must be end-to-end functional
- Must be traceable and debuggable
- Must handle at least one contradiction case

## Success Criteria

- Outputs are clearly grounded in source evidence
- Contradictions and uncertainties are surfaced, not hidden
- System behavior is explainable and reproducible
- Engineers can debug incorrect outputs using traces
- Evaluation framework can detect regressions

## Risks

- Hallucinated or unsupported claims
- Collapsing contradictory evidence into false certainty
- Over-reliance on LLM outputs without validation
- Poor retrieval leading to incomplete reasoning
- Lack of observability in multi-step workflows

## Principles

- Prefer explicit structure over implicit behavior
- Prefer deterministic logic where possible
- Prefer small, composable modules
- Prefer inspectability over abstraction
- Prefer correctness over fluency