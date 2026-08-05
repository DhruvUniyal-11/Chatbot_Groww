**Build a RAG Chatbot \- Problem statement**

### Problem Statement

Problem Statement: Mutual Fund FAQ Assistant (Facts-Only Q\&A)  
Overview

The objective of this project is to build a **facts-only FAQ assistant** for mutual fund schemes, using **Groww, HDFC AMC, AMFI, and SEBI** as the reference public sources. The assistant will answer **objective, verifiable queries** related to mutual funds by retrieving information exclusively from **20 designated public web pages** (covering scheme detail pages, factsheet centers, KIM/SID repositories, TER/fee disclosures, riskometer notes, and tax/statement guides).

The system must strictly **avoid providing investment advice, opinions, or recommendations**. Every response must include a **single, clear source link** and adhere to defined constraints around clarity, accuracy, and compliance.

---

Objective

Design and implement a lightweight **Retrieval-Augmented Generation (RAG)-based assistant** that:

* Answers **factual queries** about mutual fund schemes  
* Uses a **curated corpus of 20 specific public web URLs**  
* Provides **concise, source-backed responses**

---

Target Users

* Retail investors comparing mutual fund schemes  
* Customer support and content teams handling repetitive mutual fund queries

---

Scope of Work

1\. Corpus Definition

* The ingestion scope is strictly restricted to **20 designated public web URLs** across Groww, HDFC AMC, AMFI, and SEBI for HDFC Mutual Funds.  
* The 20 target URLs for ingestion are:  

  **A. Groww Scheme Web Pages (Original 5)**
  1. `https://groww.in/mutual-funds/hdfc-mid-cap-fund-direct-growth`
  2. `https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth`
  3. `https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth`
  4. `https://groww.in/mutual-funds/hdfc-nifty-50-index-fund-direct-growth`
  5. `https://groww.in/mutual-funds/hdfc-balanced-advantage-fund-direct-growth`

  **B. HDFC AMC Scheme Documents, SID/KIM & Factsheets**
  6. `https://www.hdfcfund.com/fund-documents/scheme-information-document` (HDFC AMC Scheme Information Document Repository)
  7. `https://www.hdfcfund.com/fund-documents/key-information-memorandum` (HDFC AMC Key Information Memorandum Repository)
  8. `https://www.hdfcfund.com/investor-services/factsheets` (HDFC AMC Monthly Factsheets & Portfolio Disclosures)
  9. `https://www.hdfcfund.com/fund-documents` (HDFC AMC Complete Fund Documents & Downloads Center)

  **C. HDFC AMC Fees, TER Disclosures & Statutory Disclosures**
  10. `https://www.hdfcfund.com/statutory-disclosure/total-expense-ratio-of-mutual-fund-schemes/reports` (HDFC AMC Total Expense Ratio Disclosures)
  11. `https://www.hdfcfund.com/about-us/statutory-disclosures` (HDFC AMC Statutory Disclosures & Valuation Policy Notes)

  **D. HDFC AMC & Groww Investor Services, FAQs & Statement Guides**
  12. `https://www.hdfcfund.com/investor-services` (HDFC AMC Investor Services & Statement Portal)
  13. `https://groww.in/help/mutual-funds` (Groww Mutual Fund Help Center & Statement/Tax-Doc Guides)
  14. `https://groww.in/mutual-funds/hdfc-taxsaver-direct-plan-growth` (Groww HDFC Tax Saver ELSS Scheme Page)
  15. `https://groww.in/mutual-funds/hdfc-flexi-cap-fund-direct-growth` (Groww HDFC Flexi Cap Fund Scheme Page)

  **E. AMFI & SEBI Industry Disclosures, Riskometer & Regulatory Guidelines**
  16. `https://www.amfiindia.com/investor-corner/knowledge-center/what-are-mutual-funds.html` (AMFI Mutual Fund Knowledge Center & FAQs)
  17. `https://www.amfiindia.com/research-information/other-data/total-expense-ratio` (AMFI Industry Total Expense Ratio Data)
  18. `https://www.amfiindia.com/investor-corner/knowledge-center/riskometer.html` (AMFI Risk-o-meter & Risk Disclosure Guidelines)
  19. `https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=1&smid=2` (SEBI Mutual Funds Master Circulars & Regulations)
  20. `https://www.sebi.gov.in/investor-education.html` (SEBI Investor Education & Rights Framework)

---

2\. FAQ Assistant Requirements

The assistant must:

* Answer **facts-only queries**, such as:  
  * Expense ratio of a scheme  
  * Exit load details  
  * Minimum SIP amount  
  * ELSS lock-in period  
  * Riskometer classification  
  * Benchmark index  
  * Process to download statements or capital gains reports  
* Ensure:  
  * Each response is **limited to a maximum of 3 sentences**  
  * Each response includes **exactly one citation link**  
  * Each response includes a footer:  
     **“Last updated from sources: \<date\>”**

---

3\. Refusal Handling

The assistant must **refuse non-factual or advisory queries**, such as:

* “Should I invest in this fund?”  
* “Which fund is better?”

Refusal responses should:

* Be **polite and clearly worded**  
* Reinforce the **facts-only limitation**  
* Provide a **relevant educational link** (e.g., AMFI or SEBI resource)

---

4\. User Interface (Minimal)

The solution should include a simple interface with:

* A welcome message  
* Three example questions  
* A visible disclaimer:  
   **“Facts-only. No investment advice.”**

---

Constraints

Data and Sources

* Ingest content **strictly from the 20 designated public URLs** across Groww, HDFC AMC, AMFI, and SEBI
* Do **not** use unverified third-party blogs or external aggregator websites

Privacy and Security

* Do **not** collect, store, or process:  
  * PAN or Aadhaar numbers  
  * Account numbers  
  * OTPs  
  * Email addresses or phone numbers

Content Restrictions

* No investment advice or recommendations  
* No performance comparisons or return calculations  
* For performance-related queries, provide a **link to the designated factsheet / scheme web page URL only**

Transparency

* Responses must be **short, factual, and verifiable**  
* Every answer must include a **source link and last updated date**

---

Expected Deliverables

1. **README Document**  
   * Setup instructions  
   * Selected corpus (20 public web URLs across Groww, HDFC AMC, AMFI, and SEBI)  
   * Architecture overview (Hybrid RAG approach)  
   * Known limitations  
2. **Detailed Architecture Specification**  
   * Full RAG System Architecture Document: [RAG_Architecture.md](file:///c:/project_cursor/RAG%202.0/RAG_Architecture.md)  
3. **Disclaimer Snippet**  
   * “Facts-only. No investment advice.”

---

RAG System Architecture Overview

The system architecture follows a 6-tier Hybrid RAG pipeline designed for sub-4-second latency and zero financial hallucination:

1. **Ingestion & Sanitization**: HTML DOM parsing, boilerplate removal, structure-aware header chunking (300–500 tokens), and metadata payload tagging (`source_url`, `doc_category`, `last_crawled_at`).
2. **Hybrid Indexing**: Combines Dense Embeddings (`BAAI/bge-small-en-v1.5` / Cosine similarity) with Sparse BM25 Keyword Search into ChromaDB Local Store for financial terms and exact numbers.
3. **Pre-Retrieval Guardrails**: PII scrubber (PAN, Aadhaar, Folio redaction) and Zero-Shot Intent Classifier routing advisory queries to the Refusal Engine.
4. **Retrieval & Re-ranking**: Reciprocal Rank Fusion (RRF) candidate search + Cross-Encoder (`bge-reranker-large`) re-scoring to return Top-3 context chunks.
5. **Constrained Generation**: LLM generation (`temperature=0.0`) enforcing ≤3 sentences, 1 primary citation link, and mandatory source timestamp footer.
6. **Post-Processing Validation**: Programmatic sentence counter, citation validator, and advisory word checker.

Detailed specification: [RAG_Architecture.md](file:///c:/project_cursor/RAG%202.0/RAG_Architecture.md)

---

Success Criteria

* Accurate retrieval of factual mutual fund information  
* Strict adherence to **facts-only responses**  
* Consistent inclusion of **valid source citations**  
* Proper refusal of advisory queries  
* Clean, minimal, and user-friendly interface

---

Summary

The goal is to build a **trustworthy, transparent, and compliant mutual fund FAQ assistant** that prioritizes **accuracy over intelligence**. The system should ensure that users receive only **verified, source-backed financial information**, without any advisory bias or speculative content.