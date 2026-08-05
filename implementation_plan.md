# Implementation Plan — Mutual Fund FAQ Assistant (6-Phase RAG Build)

Build a **facts-only Retrieval-Augmented Generation (RAG) assistant** for mutual fund schemes across 20 designated public web URLs (Groww, HDFC AMC, AMFI, SEBI). The assistant answers factual queries in under 3 sentences, cites exactly 1 source link, appends a mandatory source date footer, and strictly refuses advisory/comparative questions.

---

## User Review Required

> [!IMPORTANT]
> - **20 Public URLs Scope**: Ingestion is strictly restricted to the 20 designated web URLs across Groww, HDFC AMC, AMFI, and SEBI. No PDF parsing is included.
> - **Compliance & Refusals**: Advisory/comparative queries ("Should I buy?", "Which fund is best?") are routed directly to a refusal engine with zero LLM generation over scheme data.
> - **Hard Constraints**: Maximum 3 sentences, 1 clickable citation URL, and mandatory footer `"Last updated from sources: <date>"`.

---

## Open Questions

> [!NOTE]
> None at this stage. All requirements, corpus URLs, and architectural constraints are finalized in [Problem statement.md](file:///c:/project_cursor/RAG%202.0/Problem%20statement.md) and [RAG_Architecture.md](file:///c:/project_cursor/RAG%202.0/RAG_Architecture.md).

---

## Proposed Implementation Plan (6 Sequential Phases)

### Phase 1: Environment Setup & Data Ingestion Pipeline

Set up the core project layout, build the automated Web Extractor and DOM Sanitizer to crawl and process the 20 designated public URLs, and configure the automated daily 9:15 AM ingestion scheduler.

#### Proposed Changes

##### [NEW] [requirements.txt](file:///c:/project_cursor/RAG%202.0/requirements.txt)
- Define Python dependencies (`beautifulsoup4`, `playwright`, `httpx`, `apscheduler`, `pydantic`, `chromadb`, `rank-bm25`, `sentence-transformers`, `google-genai`, `pytest`, `fastapi`, `uvicorn`).

##### [NEW] [src/config.py](file:///c:/project_cursor/RAG%202.0/src/config.py)
- Configuration module storing model names, chunk size parameters (300-500 tokens, 50 token overlap), system prompts, daily cron schedule (`15 9 * * *` / 9:15 AM IST), and the canonical registry of 20 corpus URLs.

##### [NEW] [src/ingestion/scraper.py](file:///c:/project_cursor/RAG%202.0/src/ingestion/scraper.py)
- Fetch static/dynamic HTML from the 20 designated public URLs using `httpx` / `playwright`.

##### [NEW] [src/ingestion/sanitizer.py](file:///c:/project_cursor/RAG%202.0/src/ingestion/sanitizer.py)
- Strip DOM noise (navbars, footers, scripts, ads) and convert HTML tables into clean Markdown tables.

##### [NEW] [src/ingestion/chunker.py](file:///c:/project_cursor/RAG%202.0/src/ingestion/chunker.py)
- Structure-aware header chunker dividing text into 300–500 token blocks with 50-token overlap, building JSON metadata payload per chunk.

##### [NEW] [src/ingestion/scheduler.py](file:///c:/project_cursor/RAG%202.0/src/ingestion/scheduler.py)
- Automated `APScheduler` cron task runner configured for **daily execution at 9:15 AM IST** (`15 9 * * *`). Automatically triggers scraping of the 20 designated public URLs, verifies MD5 content hashes for changes, executes incremental vector/sparse re-indexing, updates `last_crawled_at` date payloads, and logs crawl status metrics.

---

### Phase 2: Indexing & Hybrid Retrieval Engine

Implement Dense Vector Indexing (ChromaDB / FAISS) and Sparse Keyword Indexing (BM25), joined via Reciprocal Rank Fusion (RRF) and Cross-Encoder Re-ranking.

#### Proposed Changes

##### [NEW] [src/retrieval/indexer.py](file:///c:/project_cursor/RAG%202.0/src/retrieval/indexer.py)
- Dense vector embedding using HuggingFace `BAAI/bge-large-en-v1.5` into ChromaDB Local Persistent Store (`chromadb.PersistentClient`) and sparse BM25 indexing over tokenized chunk texts.

##### [NEW] [src/retrieval/hybrid_retriever.py](file:///c:/project_cursor/RAG%202.0/src/retrieval/hybrid_retriever.py)
- Reciprocal Rank Fusion (RRF) search engine combining dense vector scores ($w=0.6$) and BM25 scores ($w=0.4$).

##### [NEW] [src/retrieval/reranker.py](file:///c:/project_cursor/RAG%202.0/src/retrieval/reranker.py)
- Cross-Encoder re-ranker (`bge-reranker-large`) to re-score Top-20 candidate chunks down to Top-3 context chunks.

---

### Phase 3: Pre-Retrieval Guardrails & Intent Classifier

Build input sanitization (PII scrubbing) and the zero-shot intent classifier that immediately deflects non-factual or advisory queries.

#### Proposed Changes

##### [NEW] [src/guardrails/pii_scrubber.py](file:///c:/project_cursor/RAG%202.0/src/guardrails/pii_scrubber.py)
- Regex scrubber stripping PAN, Aadhaar, account numbers, OTPs, phone numbers, and emails.

##### [NEW] [src/guardrails/intent_classifier.py](file:///c:/project_cursor/RAG%202.0/src/guardrails/intent_classifier.py)
- Zero-shot / prompt-based intent classifier categorizing queries into `FACTUAL_IN_SCOPE`, `ADVISORY_COMPARATIVE`, or `OUT_OF_CORPUS`.

##### [NEW] [src/guardrails/refusal_engine.py](file:///c:/project_cursor/RAG%202.0/src/guardrails/refusal_engine.py)
- Standardized refusal generator providing polite disclaimer copy and educational links (AMFI / SEBI).

---

### Phase 4: Constrained LLM Generation Engine

Implement the RAG generation pipeline enforcing strict factual grounding and system prompt constraints.

#### Proposed Changes

##### [NEW] [src/generation/prompts.py](file:///c:/project_cursor/RAG%202.0/src/generation/prompts.py)
- Strictly constrained system prompt template (≤ 3 sentences, 1 source URL, zero advice, mandatory footer).

##### [NEW] [src/generation/llm_generator.py](file:///c:/project_cursor/RAG%202.0/src/generation/llm_generator.py)
- LLM generation wrapper (`temperature=0.0`) passing retrieved Top-3 chunks and generating answer drafts.

---

### Phase 5: Post-Processing Compliance Validation

Build programmatic post-generation validators to ensure 100% compliance with answer constraints before returning responses to users.

#### Proposed Changes

##### [NEW] [src/generation/validator.py](file:///c:/project_cursor/RAG%202.0/src/generation/validator.py)
- Output compliance validator performing:
  1. Sentence count check ($\le 3$).
  2. Single source URL citation check against the 20 canonical corpus URLs.
  3. Mandatory footer presence check (`"Last updated from sources: <date>"`).
  4. Financial advisory keyword safety filter ("buy", "recommend", "best").

---

### Phase 6: User Interface (UI), Integration & Automated Test Suite

Build the web interface with persistent disclaimers and develop comprehensive unit and integration test suites.

#### Proposed Changes

##### [NEW] [src/ui/app.py](file:///c:/project_cursor/RAG%202.0/src/ui/app.py)
- Lightweight web UI (FastAPI + HTML/JS or Streamlit) featuring welcome banner, 3 sample questions, and persistent disclaimer *"Facts-only. No investment advice."*

##### [NEW] [tests/test_ingestion.py](file:///c:/project_cursor/RAG%202.0/tests/test_ingestion.py)
- Unit tests for web scraping, DOM cleaning, and chunking integrity.

##### [NEW] [tests/test_retrieval.py](file:///c:/project_cursor/RAG%202.0/tests/test_retrieval.py)
- Test cases for BM25, dense vector search, RRF scoring, and re-ranking accuracy.

##### [NEW] [tests/test_guardrails.py](file:///c:/project_cursor/RAG%202.0/tests/test_guardrails.py)
- Tests for PII redaction and advisory refusal precision/recall.

##### [NEW] [tests/test_compliance.py](file:///c:/project_cursor/RAG%202.0/tests/test_compliance.py)
- Automated verification of sentence count bounds ($\le 3$), single source citation, and mandatory footer presence.

---

## Verification Plan

### Automated Tests
- `pytest tests/test_ingestion.py`
- `pytest tests/test_retrieval.py`
- `pytest tests/test_guardrails.py`
- `pytest tests/test_compliance.py`

### Manual Verification
- Sample test queries across factual questions (expense ratio, exit load, lock-in, SIP minimum) to ensure $\le 3$ sentences, 1 valid citation, and correct timestamp footer.
- Test advisory queries ("Which fund should I buy?") to confirm 100% refusal rate without generating financial advice.
