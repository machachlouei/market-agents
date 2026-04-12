# CLAUDE.md

## Project Overview
We are building a multi-agent AI research analyst for private market investors.

The system ingests deal documents (PPMs, decks, filings, memos), combines them with market data and news, and produces structured, explainable investment insights.

This is a high-stakes system. Accuracy, traceability, and calibrated uncertainty are mandatory.

---

## Core Principles

### Reasoning over generation
Always retrieve, compare, and synthesize. Do not generate unsupported answers.

### Source grounding
Every claim must be backed by evidence. Include citations in outputs.

### Surface uncertainty
Explicitly state unknowns, risks, and conflicting data.

### Determinism
Prefer structured outputs and reproducible workflows.

---

## Architecture Overview

Multi-agent system — each agent has a focused role, typed I/O, and is independently testable:

- **Planner** — decomposes a deal analysis request into steps and routes to specialist agents
- **Retriever** — fetches relevant evidence from documents, market data, and news via RAG
- **Analyst** — synthesizes retrieved evidence into structured claims, findings, and metrics
- **Verifier** — checks source grounding, surfaces contradictions, and flags missing data

Orchestration:
- Sequential pipeline (v1)
- Stateless agents
- Typed Pydantic objects passed between agents (not raw JSON)

See docs/architecture.md for details.

---

## Coding Standards

- Python only
- Use type hints
- Use pydantic for schemas
- Keep business logic out of prompts

---

## Prompting Guidelines

- Keep prompts minimal and role-specific
- Prefer tools over reasoning when possible
- Do not encode business logic in prompts
- Use step-by-step reasoning only when necessary

---

## Agent Rules

- Each agent must have a single responsibility
- Inputs and outputs must be strictly typed
- Agents must be testable independently
- Log all intermediate steps

---

## Agent Implementation Pattern

### Structure
Each agent:
- accepts typed input (pydantic)
- returns typed output (pydantic)

### Testing
- Use pytest
- Mock retrieval layer
- Test agents in isolation

### Logging
Use structlog with:
- run_id
- agent_name
- input
- output

### Example
output = analyst_agent(input)

---

## Output Contract

All successful outputs MUST follow:

{
  "summary": string,
  "key_points": string[],
  "risks": string[],
  "uncertainty": string,
  "comparables": string[],
  "confidence": number,
  "sources": [
    {
      "document_id": string,
      "excerpt": string
    }
  ]
}

---

## Failure Contract

If verification fails, return:

{
  "error": string,
  "reason": string,
  "confidence": number,
  "sources": []
}

Do not return partial or unverified outputs.

---

## Verifier Rules

Verifier must reject output if:
- any claim lacks a source
- confidence < 0.6
- conflicting data is not acknowledged

---

## Key Architecture Decisions

- Multi-agent architecture (planner, retriever, analyst, verifier)
- RAG over fine-tuning
- Structured JSON outputs
- Strict source grounding required

See docs/adr/ for details.

---

## Common Commands

### Install
pip install -r requirements.txt

### Run tests
pytest

### Run single test
pytest tests/test_analyst.py::test_basic_analysis

### Lint
ruff check .

---

## Environment & Configuration

### Required services
- LLM API (OpenAI or Anthropic)
- Vector DB: FAISS (local)

### Environment variables (.env)
- LLM_API_KEY

### Setup
cp .env.example .env

---

## Ingestion Pipeline

Documents must be:
1. Uploaded
2. Parsed
3. Chunked
4. Embedded
5. Stored in vector DB

Agents must NEVER process raw documents directly.

---

## Data Layer

### Document Types
- PPMs
- Pitch decks
- Filings
- Internal memos

### Storage
- Raw documents: object storage
- Chunks: vector DB

### Chunking Strategy
- Semantic chunking (500–1000 tokens)
- Preserve document structure where possible

### Metadata
Each chunk must include:
- document_id
- source_type
- timestamp

### Retrieval
- top-k = 5
- optional reranking

### Retrieval Rules
- Ensure source diversity
- Prefer conflicting evidence when available
- Deduplicate similar chunks

---

## Definition of Done

- All claims in the output are traceable to a source chunk by ID
- Contradictions are surfaced, not resolved arbitrarily
- Missing key information is explicitly flagged
- Tests pass (unit + integration)
- Intermediate steps are traceable via JSONL logs

---

## Anti-Patterns

- Do not generate answers without retrieval
- Do not merge multiple responsibilities into one agent
- Do not return free-text outputs
- Do not bypass verifier
- Do not ignore missing or conflicting data

---

## Failure Handling

- If the system lacks sufficient information: say so explicitly, return partial results
- If sources conflict: surface the contradiction, do not resolve arbitrarily
- If confidence is low: annotate the output, do not collapse to false certainty
- Never guess. Never fabricate.

---

## Working Modes

### Planning mode
- Do not write code
- Focus on architecture, interfaces, risks, and sequencing

### Implementation mode
- Follow the agreed plan
- Keep changes minimal and testable
- Do not expand scope without justification

---