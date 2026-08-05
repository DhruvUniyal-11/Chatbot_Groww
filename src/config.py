"""Configuration module for Mutual Fund FAQ Assistant RAG pipeline."""

import os
from pathlib import Path
from typing import Dict, List, Any

# Base Directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Data Directories
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
CHROMA_PERSIST_DIR = DATA_DIR / "chroma_db"

for d in [DATA_DIR, RAW_DATA_DIR, PROCESSED_DATA_DIR, CHROMA_PERSIST_DIR]:
    os.makedirs(d, exist_ok=True)

# Vector Store & Embedding Configuration
EMBEDDING_MODEL_NAME = "BAAI/bge-large-en-v1.5"
EMBEDDING_DIMENSION = 1024
CHROMA_COLLECTION_NAME = "hdfc_mutual_fund_facts"

# Reranker Configuration
RERANKER_MODEL_NAME = "BAAI/bge-reranker-base"

# Chunking Configuration
CHUNK_SIZE_TOKENS = 400
CHUNK_OVERLAP_TOKENS = 50

# Scheduler Configuration (Daily at 9:15 AM IST)
SCHEDULER_CRON_HOUR = 9
SCHEDULER_CRON_MINUTE = 15
SCHEDULER_TIMEZONE = "Asia/Kolkata"

# The 20 Designated Public URLs
CORPUS_REGISTRY: List[Dict[str, Any]] = [
    # Category A: Groww Scheme Web Pages (Original 5)
    {
        "url": "https://groww.in/mutual-funds/hdfc-mid-cap-fund-direct-growth",
        "doc_category": "Scheme Page",
        "source_domain": "groww.in",
        "scheme_name": "HDFC Mid-Cap Opportunities Fund Direct Growth",
    },
    {
        "url": "https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth",
        "doc_category": "Scheme Page",
        "source_domain": "groww.in",
        "scheme_name": "HDFC Flexi Cap Fund Direct Growth",
    },
    {
        "url": "https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth",
        "doc_category": "Scheme Page",
        "source_domain": "groww.in",
        "scheme_name": "HDFC Small Cap Fund Direct Growth",
    },
    {
        "url": "https://groww.in/mutual-funds/hdfc-nifty-50-index-fund-direct-growth",
        "doc_category": "Scheme Page",
        "source_domain": "groww.in",
        "scheme_name": "HDFC Index Fund - NIFTY 50 Plan Direct Growth",
    },
    {
        "url": "https://groww.in/mutual-funds/hdfc-balanced-advantage-fund-direct-growth",
        "doc_category": "Scheme Page",
        "source_domain": "groww.in",
        "scheme_name": "HDFC Balanced Advantage Fund Direct Growth",
    },
    # Category B: HDFC AMC Scheme Documents, SID/KIM & Factsheets
    {
        "url": "https://www.hdfcfund.com/fund-documents/scheme-information-document",
        "doc_category": "SID Repository",
        "source_domain": "hdfcfund.com",
        "scheme_name": "HDFC Mutual Fund SID Center",
    },
    {
        "url": "https://www.hdfcfund.com/fund-documents/key-information-memorandum",
        "doc_category": "KIM Repository",
        "source_domain": "hdfcfund.com",
        "scheme_name": "HDFC Mutual Fund KIM Center",
    },
    {
        "url": "https://www.hdfcfund.com/investor-services/factsheets",
        "doc_category": "Factsheet Center",
        "source_domain": "hdfcfund.com",
        "scheme_name": "HDFC Mutual Fund Monthly Factsheets",
    },
    {
        "url": "https://www.hdfcfund.com/fund-documents",
        "doc_category": "Fund Documents Center",
        "source_domain": "hdfcfund.com",
        "scheme_name": "HDFC Mutual Fund Documents Repository",
    },
    # Category C: HDFC AMC Fees, TER & Statutory Disclosures
    {
        "url": "https://www.hdfcfund.com/statutory-disclosure/total-expense-ratio-of-mutual-fund-schemes/reports",
        "doc_category": "TER Disclosures",
        "source_domain": "hdfcfund.com",
        "scheme_name": "HDFC Mutual Fund TER Reports",
    },
    {
        "url": "https://www.hdfcfund.com/about-us/statutory-disclosures",
        "doc_category": "Statutory Disclosures",
        "source_domain": "hdfcfund.com",
        "scheme_name": "HDFC Mutual Fund Statutory Disclosures",
    },
    # Category D: HDFC AMC & Groww Investor Services, FAQs & Statement Guides
    {
        "url": "https://www.hdfcfund.com/investor-services",
        "doc_category": "Investor Services",
        "source_domain": "hdfcfund.com",
        "scheme_name": "HDFC AMC Investor Portal",
    },
    {
        "url": "https://groww.in/help/mutual-funds",
        "doc_category": "Help & Statement Guide",
        "source_domain": "groww.in",
        "scheme_name": "Groww Mutual Fund Help Center",
    },
    {
        "url": "https://groww.in/mutual-funds/hdfc-tax-saver-direct-growth",
        "doc_category": "Scheme Page",
        "source_domain": "groww.in",
        "scheme_name": "HDFC ELSS Tax Saver Direct Growth",
    },
    {
        "url": "https://groww.in/mutual-funds/hdfc-top-100-fund-direct-growth",
        "doc_category": "Scheme Page",
        "source_domain": "groww.in",
        "scheme_name": "HDFC Top 100 Fund Direct Growth",
    },
    # Category E: AMFI & SEBI Industry Disclosures, Riskometer & Regulatory Guidelines
    {
        "url": "https://www.amfiindia.com/investor-corner",
        "doc_category": "Industry Knowledge",
        "source_domain": "amfiindia.com",
        "scheme_name": "AMFI Mutual Fund Investor Corner",
    },
    {
        "url": "https://www.amfiindia.com/research-information/other-data",
        "doc_category": "TER Disclosures",
        "source_domain": "amfiindia.com",
        "scheme_name": "AMFI Industry Disclosures & Data",
    },
    {
        "url": "https://www.amfiindia.com/themes/user/site/images/riskometer.png",
        "doc_category": "Riskometer Guidelines",
        "source_domain": "amfiindia.com",
        "scheme_name": "AMFI Risk-o-meter Guidelines",
    },
    {
        "url": "https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=1&smid=2",
        "doc_category": "Regulatory Framework",
        "source_domain": "sebi.gov.in",
        "scheme_name": "SEBI Mutual Funds Master Circulars",
    },
    {
        "url": "https://www.sebi.gov.in",
        "doc_category": "Investor Rights",
        "source_domain": "sebi.gov.in",
        "scheme_name": "SEBI Investor Education Portal",
    },
]

# System Prompt Compliance Constants
MAX_RESPONSE_SENTENCES = 3
DISCLAIMER_TEXT = "Facts-only. No investment advice."
