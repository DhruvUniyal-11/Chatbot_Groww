# Mutual Fund FAQ Assistant — RAG System Architecture

**Reference Context:** Groww, HDFC AMC, AMFI, SEBI  
**Corpus Scope:** 20 Designated Public Web URLs (No PDFs)  
**System Objective:** Facts-only, single-citation, maximum 3-sentence responses with zero advisory drift.

---

## 1. Executive Architecture Overview

The Mutual Fund FAQ Assistant uses a **Hybrid Retrieval-Augmented Generation (RAG) Architecture** optimized for strict financial compliance, zero hallucination, and sub-4-second response latency. 

Because mutual fund queries demand absolute precision for numerical metrics (Total Expense Ratio, Exit Load, Minimum SIP, Lock-in periods), the architecture combines **Dense Vector Search (Semantic)** with **Sparse Keyword Search (BM25)**, reinforced by a **Pre-Retrieval Intent Guardrail**, **Cross-Encoder Re-ranking**, and **Post-Generation Compliance Verification**.

```mermaid
flowchart TD
    subgraph Data Ingestion & Indexing Pipeline
        SCHED[Automated Daily Scheduler - 9:15 AM IST Cron 15 9 * * *] --> A
        A[20 Designated Public URLs] --> B[Web Extractor & DOM Sanitizer]
        B --> C[Structure-Aware Markdown Chunking]
        C --> D[Metadata Enrichment & Hash Check]
        D --> E1[Dense Embeddings bge-large-en-v1.5]
        D --> E2[Sparse BM25 Indexer]
        E1 --> F[(ChromaDB Local Store)]
        E2 --> F
    end

    subgraph Query & Processing Pipeline
        U[User Query] --> G[Input Sanitizer & PII Stripper]
        G --> H[Intent Classifier & Advisory Guardrail]
        H -- Advisory / Speculative --> I[Refusal Engine]
        I --> Resp1[Polite Refusal + AMFI/SEBI Educational Link]
        
        H -- Factual Query --> J[Query Rewriter & Term Normalizer]
        J --> K[Hybrid Retriever Vector + BM25]
        F <--> K
        K --> L[Cross-Encoder Re-Ranker]
        L --> M[Top-3 Context Chunks]
        M --> N[Constrained LLM Generator temp=0.0]
        N --> O[Post-Processing Compliance Validator]
        O --> Resp2[Output: ≤3 Sentences + 1 Source Link + Footer]
    end
```

---

## 2. Component Deep-Dive

### 2.1 Ingestion & Pre-Processing Module

#### **Automated Daily Ingestion Scheduler**
- **Schedule**: Triggers daily at **9:15 AM IST** (`15 9 * * *` cron schedule).
- **Engine**: `APScheduler` (BackgroundScheduler) or native system `cron`.
- **Workflow**:
  1. Executes scraper for all 20 designated public web URLs at 9:15 AM daily.
  2. Calculates MD5 `content_hash` per page to detect changes since the previous crawl.
  3. Re-chunks and re-embeds only updated web pages (incremental re-indexing).
  4. Updates the `last_crawled_at` ISO date metadata payload for active timestamp footers.
  5. Emits structured log metrics (URLs processed, chunks updated, errors encountered).

#### **Target Corpus Boundaries (20 Designated Public URLs)**
- **5 Groww HDFC Scheme Pages**: `hdfc-mid-cap-fund-direct-growth`, `hdfc-equity-fund-direct-growth`, `hdfc-small-cap-fund-direct-growth`, `hdfc-nifty-50-index-fund-direct-growth`, `hdfc-balanced-advantage-fund-direct-growth`.
- **4 HDFC AMC Document Hubs**: SID Repository, KIM Repository, Monthly Factsheets, Downloads Center.
- **2 HDFC AMC Fee & Statutory Pages**: Total Expense Ratio (TER) Reports, Statutory Disclosures & Portfolio Notes.
- **4 Groww & HDFC AMC Service Guides**: Investor Services Portal, Groww MF Help/Tax Guides, Tax Saver ELSS Page, Flexi Cap Scheme Page.
- **5 AMFI & SEBI Regulatory Pages**: AMFI Knowledge Center, AMFI TER Industry Data, AMFI Riskometer Guidelines, SEBI MF Regulations Master Circulars, SEBI Investor Education Portal.

#### **Web Extractor & DOM Sanitizer**
- **Extractor**: BeautifulSoup4 / Playwright static & dynamic DOM parser.
- **DOM Cleaning**: Strips navigation bars, footers, headers, ads, script tags, CSS boilerplate, and cookie popups. Preserves HTML tables and converts them into structured Markdown tables.

#### **Structure-Aware Chunking Strategy**
- **Chunking Method**: Header-aware Markdown chunking (`h1` -> `h2` -> `h3` -> table/paragraph).
- **Chunk Size**: 300 to 500 tokens with a 50-token overlap.
- **Rationale**: Keeps discrete financial facts (e.g., "1% exit load if redeemed within 365 days") intact within a single chunk without splitting numerical conditions across boundaries.

#### **Metadata Payload Schema per Chunk**
```json
{
  "chunk_id": "hdfc_small_cap_exit_load_002",
  "source_url": "https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth",
  "source_domain": "groww.in",
  "scheme_name": "HDFC Small Cap Fund Direct Growth",
  "doc_category": "Scheme Page",
  "section_header": "Expenses & Exit Load",
  "last_crawled_at": "2026-08-05T00:00:00Z",
  "content_hash": "a8f3b2e..."
}
```

---

### 2.2 Vector Database & Hybrid Indexing Layer

- **Hybrid Retrieval Strategy**: Reciprocal Rank Fusion (RRF) combining Dense Vectors ($w_{dense} = 0.6$) and Sparse Keyword BM25 ($w_{sparse} = 0.4$).
- **Dense Vector Embeddings**: HuggingFace `BAAI/bge-large-en-v1.5` (1024 dimensions, Cosine Distance).
- **Sparse BM25 Indexing**: Exact keyword matching for financial acronyms (SIP, NAV, TER, ELSS, AUM, KIM, SID, PAN, AMC) and exact percentage/number figures.
- **Vector DB Store**: ChromaDB Local Persistent Store (`chromadb.PersistentClient`) with HNSW payload indexing.

---

### 2.3 Pre-Retrieval Guardrail & Query Processing

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Sanitizer as PII Sanitizer
    participant Router as Intent Guardrail
    participant RAG as Hybrid Retriever
    participant LLM as Constrained LLM
    participant Val as Compliance Validator

    User->>Sanitizer: Enters query ("What is the exit load for HDFC Small Cap?")
    Sanitizer->>Sanitizer: Strip PAN, Aadhaar, Folio #, Phone, Email
    Sanitizer->>Router: Sanitized Query
    alt Query is Advisory / Speculative / Comparative
        Router-->>User: Refusal Response ("Facts-only. I cannot give advice...") + AMFI Link
    else Query is Factual
        Router->>RAG: Route to Hybrid Search (Vector + BM25)
        RAG->>RAG: Re-Rank Top-20 candidates -> Top-3 chunks
        RAG->>LLM: Send Context Chunks + Strict System Prompt
        LLM->>Val: Raw Answer Draft
        Val->>Val: Verify ≤3 Sentences, 1 Source Link, Footer
        Val-->>User: Final Sourced Response
    end
```

#### **PII Sanitizer**
Regex-based input scrubber blocking PAN (`[A-Z]{5}[0-9]{4}[A-Z]{1}`), Aadhaar (`\d{4}\s\d{4}\s\d{4}`), phone numbers, email addresses, and account numbers prior to logging or LLM transmission.

#### **Intent Classifier (Guardrail Layer)**
Classifies incoming queries into three routes using a fine-tuned zero-shot classifier / fast LLM:
1. `FACTUAL_IN_SCOPE`: Routes to Hybrid Retrieval.
2. `ADVISORY_COMPARATIVE`: Triggers Refusal Engine (No RAG lookup).
3. `OUT_OF_CORPUS`: Triggers standard out-of-scope template.

---

### 2.4 Retrieval & Re-ranking Layer

1. **Query Expansion & Normalization**: Standardizes query terms (e.g. "exit fee" -> "exit load", "expense ratio" -> "Total Expense Ratio TER").
2. **Metadata Filtering**: Applies payload filter on `scheme_name` or `doc_category` if identified in query parsing.
3. **Candidate Fetch**: Retrieves Top-20 candidate chunks via Hybrid RRF.
4. **Cross-Encoder Re-Ranking**: Uses `bge-reranker-large` / Cohere Rerank to evaluate query-chunk relevance, returning Top-3 highest scoring context chunks.

---

### 2.5 Constrained LLM Generation Layer

#### **System Prompt Architecture**
```text
You are a facts-only Mutual Fund FAQ Assistant for HDFC Mutual Funds.
Your job is to answer user queries strictly using the provided context chunks.

HARD CONSTRAINTS:
1. Max 3 Sentences: Answer must be concise and complete in 3 sentences or fewer.
2. Strict Grounding: Use ONLY facts directly stated in the context. Never infer or use parametric knowledge.
3. Single Source Citation: Include exactly one Markdown link citing the primary source URL from the context.
4. Mandatory Footer: End every response with: "Last updated from sources: <date>" where <date> is extracted from chunk metadata.
5. Zero Advice: Never recommend, compare performance, or advise action.
```

#### **LLM Parameters**
- **Model**: Gemini 1.5 Pro / GPT-4o
- **Temperature**: `0.0` (Deterministic output)
- **Top_P**: `1.0`

---

### 2.6 Post-Processing & Output Verification Module

Before rendering the response to the user, a lightweight Python validation pipeline enforces contract compliance:

| Check | Rule | Action on Failure |
|---|---|---|
| **Sentence Length** | `count_sentences(output) <= 3` | Truncate or regenerate with penalty |
| **Citation Count** | `count_markdown_links(output) == 1` | Re-insert primary chunk `source_url` |
| **Citation Validity** | `url in designated_20_urls` | Replace with canonical URL |
| **Footer Presence** | `output.endswith("Last updated from sources: ...")` | Append footer programmatically |
| **Advisory Guard** | Contains ("buy", "invest in", "best fund") | Block and trigger standard refusal |

---

## 3. End-to-End Latency & Performance SLA

| Pipeline Stage | Target Latency (p95) | Optimization Technique |
|---|---|---|
| PII & Intent Guardrail | < 150 ms | Regex + Small ONNX Classifier |
| Hybrid Retrieval & Filter | < 250 ms | HNSW Payload Indexing + In-memory BM25 |
| Cross-Encoder Re-ranking | < 300 ms | Quantized ONNX Re-ranker |
| LLM Generation | < 2500 ms | Streaming tokens with early stop on sentence 3 |
| Post-Validation | < 50 ms | Native Python Regex |
| **Total End-to-End** | **< 3500 ms** | Meets product SLA (< 4.0 seconds) |

---

## 4. Disaster Recovery & Fallback Matrix

- **Vector Database Offline**: Fallback to in-memory JSON BM25 search over the 20 pre-indexed Markdown files.
- **LLM Timeout (> 5s)**: Return fallback message: *"Unable to retrieve scheme details right now. Please view the scheme page directly at [Groww HDFC Mutual Funds](https://groww.in/mutual-funds/hdfc-mid-cap-fund-direct-growth)."*
- **Low Retrieval Confidence Score (< 0.4)**: Trigger out-of-corpus refusal: *"I do not have verified information on this specific query in my corpus. Please visit [HDFC AMC Official Documents](https://www.hdfcfund.com/fund-documents) for official details."*
