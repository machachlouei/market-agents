# Design: AI Deep Research Analyst for Private-Market Deals

## Goal
Ingest deal documents (PPMs, decks, filings, memos), market data, news, and comparables, and produce a well-sourced investment research brief for an accredited investor.

The system is a **staged workflow**, not a single prompt. Each stage has typed I/O, is independently testable, and emits trace artifacts. Source grounding, calibrated uncertainty, and abstention are first-class — not post-hoc filters.

---

## 1. Stages

```
                     ┌──────────────────────────────────────────────┐
                     │                Observability                 │
                     │  (run_id, trace log, metrics, eval harness)  │
                     └──────────────────────────────────────────────┘
                                          ▲
                                          │
   Ingestion ─► Normalization ─► Indexing ─► Retrieval ─► Extraction
                                                              │
                                                              ▼
                                  Reasoning ─► Synthesis ─► Verification ─► Presentation
```

Each arrow is a typed Pydantic boundary. Stages are stateless; state lives in the document store, the vector index, the structured-data store, and the trace log.

| Stage | Responsibility | Output |
|---|---|---|
| Ingestion | Accept raw files; preserve originals | `RawDocument` |
| Normalization | OCR, layout parsing, table extraction | `NormalizedDocument` |
| Indexing | Chunk, embed, store with metadata | `Chunk[]` in vector DB |
| Retrieval | Hybrid search across unstructured + structured | `EvidenceSet` |
| Extraction | Pull typed facts (financials, terms, dates) | `Claim[]` |
| Reasoning | Compare, contrast, detect contradictions and gaps | `Finding[]` |
| Synthesis | Draft the brief with claim-level citations | `DraftBrief` |
| Verification | Re-check every claim against its cited evidence | `VerifiedBrief` or `Abstention` |
| Presentation | Render to investor-readable format | `InvestmentMemo` |

---

## 2. Ingestion and Normalization

### 2.1 Input types
- **Native PDFs** (PPMs, filings) — text + tables + figures.
- **Scanned PDFs** (older filings, signed docs) — image-only.
- **Decks** (PPTX, Keynote-exported PDF) — heavy layout, charts, sparse text.
- **Spreadsheets** (XLSX, CSV) — financial models, cap tables.
- **Proprietary** (e.g., DocuSign envelopes, password-protected PDFs).
- **Web/news** (HTML).
- **Structured feeds** (market data, comparables) — handled in §4.

### 2.2 Pipeline
1. **Detect** — MIME sniff + magic bytes; never trust the extension.
2. **Decompose** — split into pages/slides/sheets so failures are localized.
3. **Extract per modality**:
   - Text-PDFs: layout-aware parser (e.g., reading-order reconstruction).
   - Scans: OCR with confidence scores per token; flag pages below threshold.
   - Decks: extract text, alt-text, and chart data; render slides to images for fallback VLM extraction.
   - Spreadsheets: preserve sheet/cell coordinates; tables are first-class objects, not flattened text.
4. **Tables**: detect, extract as structured objects (header + rows), keep both the table and a textual rendering. Tables embedded in scanned PDFs go through a dedicated table-structure model.
5. **Normalize** — Unicode NFC, collapse whitespace, dehyphenate line breaks, strip headers/footers, normalize date and currency formats.
6. **Provenance** — every extracted unit carries `(document_id, page, bbox, extractor, extractor_version, confidence)`.
7. **Quarantine** — anything that fails (encrypted, corrupt, OCR confidence < threshold) is routed to a quarantine queue, not silently dropped. Quarantined items appear in the brief as a "documents not analyzed" section.

### 2.3 Data quality gates
- Schema check on extracted tables (column counts, type plausibility).
- Per-document **coverage score**: fraction of pages that produced parseable text or structured content.
- **PII / confidentiality tagging** at ingest — used downstream to control redaction and routing.
- Hash-based dedup; near-dup detection (MinHash) for repeated boilerplate across PPMs.

---

## 3. Chunking, Embedding, Indexing, Retrieval

### 3.1 Chunking with financial context preserved
Naive token-window chunking destroys financial meaning (a number without its unit, period, or scope is dangerous). Rules:

- **Structure-aware splits**: respect document outlines (sections in PPMs, slide boundaries in decks, sheets in workbooks). Never split a table.
- **Semantic chunking** within a section, target 500–1000 tokens, with a 1–2 sentence overlap so totals carry their context (e.g., "as of FY2024", "net of fees").
- **Tables as their own chunk type**: stored as JSON + a Markdown rendering + a natural-language summary. Retrieval can hit any of the three.
- **Numeric span tagging**: at chunk time, run a lightweight tagger to mark `(value, unit, currency, period, scope)` tuples. These attach to the chunk as metadata and become structured filters.
- **Footnote linkage**: footnote text is attached to the chunk it modifies, not stored alone.

### 3.2 Embeddings and index
- **Hybrid retrieval**: dense embeddings (semantic) + BM25 (lexical, critical for tickers, ISINs, fund names, defined terms).
- **Multi-vector per chunk** when useful: one for prose, one for the table summary, one for figure captions.
- **Index per scope**: a deal-level index (uploaded docs) plus a corpus-level index (market data, news, prior memos, comparables). The retriever queries both and labels evidence by scope.
- **Metadata filters**: `document_type`, `as_of_date`, `entity`, `currency`, `confidentiality`, `source_trust_tier`.

### 3.3 Retrieval strategy
1. **Query planning**: the planner decomposes the user request into sub-queries (valuation, terms, market, team, risks). Each sub-query has its own retrieval call.
2. **Hybrid search** with metadata filters; union and dedupe.
3. **Reranker** (cross-encoder) over top-N to pick top-K (default K=5, with diversity).
4. **Diversity constraint**: prefer chunks from distinct documents and, where available, **conflicting** evidence over agreeing evidence.
5. **Recency/as-of awareness**: when a sub-query is time-sensitive (e.g., "current revenue"), boost chunks whose `as_of_date` is closest to the query's reference date and demote stale ones.
6. **Failure mode**: if retrieval returns < `min_evidence` chunks above a relevance threshold, the sub-query is marked **insufficient evidence** and propagates to abstention downstream.

---

## 4. Combining Unstructured Retrieval with Structured Data

Unstructured RAG alone cannot answer "is this 12× revenue multiple consistent with comparables?". Structured data is treated as a peer source, not a side channel.

- **Structured store**: a relational/columnar store for market data, comparable transactions, sector benchmarks, and the **extracted facts** from §5 (claims promoted from documents into typed rows).
- **Tool-based access**: the reasoning agent calls typed tools (`get_comparables(sector, stage, geo, as_of)`, `get_benchmark(metric, sector)`), not free-form SQL inside a prompt. Tools return rows with provenance, which become evidence with the same citation shape as document chunks.
- **Joining unstructured and structured**: each extracted claim is keyed by `(entity, metric, period, unit)`. The reasoning stage joins claims to benchmarks on this key. Mismatches in unit/period are caught as a typed error, not a silent coercion.
- **Source-trust tiers**: structured feeds (audited filings, paid market data) outrank scraped news; the reranker uses tier as a tiebreaker, and contradictions across tiers are always surfaced.

---

## 5. Preventing Unsupported Claims

Hallucination is treated as the dominant failure mode. Defense is layered.

1. **Generate from evidence, not from memory**: synthesis prompts receive only the retrieved evidence and a schema. The prompt has no "fill in plausible details" affordance.
2. **Claim-level structure**: the synthesizer emits `Claim` objects, not prose. Each `Claim` carries `text`, `evidence_ids[]`, `confidence`, and `claim_type` (quantitative, qualitative, comparative, temporal). Prose is rendered from claims at the presentation stage.
3. **Closed-book ban**: the synthesizer is forbidden from emitting numeric values, dates, or proper nouns that do not appear in the cited evidence. A regex/NER post-check enforces this on numerics and named entities.
4. **Verifier agent**: an independent pass re-reads each claim against its cited chunks and answers `supported | partially_supported | unsupported | contradicted`. Anything not `supported` is either rewritten with a weaker quantifier, demoted, or removed.
5. **Numeric verification**: for quantitative claims, the verifier extracts the number and unit from the cited evidence and checks equality (with explicit unit conversion). Off-by-unit errors (e.g., $M vs $K) are common and caught here.
6. **Abstention**: when verification fails and no rewrite is supported, the system returns the **failure contract** for that section, not a watered-down sentence. Empty is better than wrong.

---

## 6. Surfacing Uncertainty, Contradictions, Missing Information

### 6.1 Uncertainty (calibrated)
- Each claim has a `confidence` score in [0, 1] derived from: evidence count, source-trust tier, reranker score, verifier judgment, and inter-source agreement.
- Confidence is **calibrated** against a labeled set (§7) and recalibrated per release. Uncalibrated probabilities are not shown to users.
- Presentation maps confidence bands to qualifiers (*highly supported*, *suggested by sources*, *single-source*, *unverified*). No claim ships without a band.

### 6.2 Contradictions
- A dedicated **ContradictionAgent** clusters claims by `(entity, metric, period)` and flags inconsistent values, even when both are individually supported.
- Contradictions are reported as a first-class section of the brief: both values, both citations, the document types, and the as-of dates. The system **does not pick a winner**.

### 6.3 Missing information
- A **GapAgent** runs a checklist against the deal type (e.g., for a PPM: sponsor track record, fee structure, distribution waterfall, conflicts of interest, redemption terms). Each missing item is reported with the question it answers and what was searched.
- Quarantined documents from §2 also surface here.

---

## 7. Citations and Evidence Trails

- **Claim-level citations**, not paragraph-level. Every sentence in the rendered brief that asserts a fact resolves to one or more `evidence_ids`.
- **Citation object**:
  ```
  {
    "evidence_id": "ev_…",
    "document_id": "doc_…",
    "source_type": "PPM" | "filing" | "deck" | "news" | "market_data" | "comparable",
    "locator": { "page": 12, "bbox": [...], "sheet": "Cap Table", "cell": "B14" },
    "excerpt": "verbatim span",
    "as_of_date": "2025-09-30",
    "trust_tier": 1
  }
  ```
- Every locator deep-links into the original artifact (page+bbox for PDFs, sheet+cell for spreadsheets).
- The full **trace log** for a run includes: query plan, every retrieval call and result, every claim with its verifier verdict, all rejected/rewritten claims, and tool calls with arguments and responses. The brief carries a `trace_path`; engineers can reconstruct any sentence end-to-end.
- Citations are **immutable** once emitted: re-running the pipeline produces a new run with new IDs; old briefs remain reproducible.

---

## 8. Evaluation: Faithfulness and Usefulness

Two axes, evaluated separately.

### 8.1 Faithfulness (does the brief lie?)
- **Claim-grounding rate** = supported claims / total claims, measured by an LLM-judge prompted with claim + cited chunks, validated against a hand-labeled gold set.
- **Numeric exactness** = fraction of quantitative claims whose value+unit match the cited source.
- **Citation precision/recall** against gold annotations on a fixture set of deals with known facts.
- **Adversarial set**: documents with planted contradictions, near-duplicates with subtle numeric drift, and red-herring chunks. The system must surface, not absorb, them.
- **Calibration**: reliability diagram of stated confidence vs. observed correctness; Brier score tracked per release.

### 8.2 Usefulness (is the brief good?)
- **Coverage**: fraction of checklist items answered (per deal type).
- **Contradiction recall**: fraction of planted contradictions surfaced.
- **Gap recall**: fraction of intentionally missing items flagged.
- **Analyst rubric**: human review on a Likert scale across clarity, prioritization, risk identification, and actionability. Run on each release on a stratified sample.
- **Time-to-insight**: end-to-end latency, p50/p95.

### 8.3 Eval harness
- Fixtures are versioned alongside code. Every PR runs the fast eval set; releases run the full set.
- **Regression gates**: faithfulness, citation precision, and contradiction recall are blocking. Usefulness rubric is reported but non-blocking unless it drops > X.

### 8.4 Observability
- `run_id` propagated through every stage; structured logs (JSONL) and metrics (per-stage latency, retrieval hit rate, verifier rejection rate, abstention rate).
- Per-document **ingest health** dashboard: coverage score, OCR confidence distribution, parse failures.
- Drift monitors: embedding-space drift, source-mix drift, per-stage error rates.

---

## 9. Failure Modes (designed for, not discovered)

| Failure | Detection | Response |
|---|---|---|
| OCR garbles numbers | confidence threshold, numeric tagger sanity checks | quarantine page; flag in brief |
| Table mis-segmented | schema check on extracted table | drop table, retain text; flag |
| Retrieval returns nothing relevant | min-evidence threshold | abstain on that sub-query |
| Synthesizer invents a number | verifier numeric check | rewrite or remove |
| Synthesizer cites the wrong chunk | verifier re-grounding | reject claim |
| Two sources disagree | ContradictionAgent | surface both, do not resolve |
| Required item not found | GapAgent checklist | report as gap |
| Stale data used for current claim | as-of check vs. query reference date | demote or flag |
| Prompt injection in a document | input sanitization, instruction-isolation prompts, tool-call review | quarantine; alert |
| Confidentiality leak across deals | per-deal index isolation; ACL on retrieval | architectural prevention |

---

## 10. Non-Goals (v1)
- Investment recommendations or buy/sell calls.
- Real-time streaming ingestion.
- Fine-tuned domain models (use RAG + tools).
- Auto-resolution of contradictions.

---

## 11. Open Questions
- Long-horizon memory across deals from the same sponsor (useful, but raises confidentiality and leakage risks).
- Confidence calibration when evidence is sparse but high-trust (single audited filing) vs. dense but low-trust (many news articles).
- How aggressively to abstain — investor preference likely varies; expose as a setting.
