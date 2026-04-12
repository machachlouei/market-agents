# Architecture

## Overview
The system is a multi-agent pipeline:

User Query
→ Planner
→ Retriever (RAG)
→ Analyst
→ Verifier
→ Output

---

## Components

### Planner
Breaks query into steps.

### Retriever
Fetches relevant documents.

### Analyst
Synthesizes insights.

### Verifier
Checks:
- source grounding
- contradictions
- missing data

---

## Data Sources
- PPMs
- Pitch decks
- Filings
- Internal memos
- News

---

## Key Challenges
- No single source of truth
- Conflicting data
- Sparse information

---

## System Properties
- Traceable
- Explainable
- Reliable