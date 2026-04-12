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

Multi-agent system:
- Planner
- Retriever
- Analyst
- Verifier

Execution Flow:

1. User query enters system
2. Planner decomposes task
3. Retriever fetches relevant documents
4. Analyst synthesizes insights
5. Verifier validates output
6. Final structured output returned

Orchestration:
- Sequential pipeline (v1)
- Stateless agents
- JSON passed between agents

Concurrency:
- Retrieval may be parallelized
- Agents run synchronously (initial version)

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

### Start system
python app/main.py

### Run single agent
python app/run_agent.py --agent analyst --input examples/input.json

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

- Output is correct, sourced, and reproducible
- Output follows contract
- Tests pass
- No hallucinated facts

---

## Anti-Patterns

- Do not generate answers without retrieval
- Do not merge multiple responsibilities into one agent
- Do not return free-text outputs
- Do not bypass verifier
- Do not ignore missing or conflicting data

---