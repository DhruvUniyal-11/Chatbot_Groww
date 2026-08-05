"""Unit tests for Phase 1 Ingestion Pipeline."""

import pytest
from src.config import CORPUS_REGISTRY, SCHEDULER_CRON_HOUR, SCHEDULER_CRON_MINUTE, SCHEDULER_TIMEZONE
from src.ingestion.sanitizer import sanitize_html_to_markdown, html_table_to_markdown
from src.ingestion.chunker import chunk_document, estimate_tokens, split_text_with_overlap
from src.ingestion.scheduler import setup_daily_scheduler
from bs4 import BeautifulSoup


def test_corpus_registry_contains_20_urls():
    """Verify that the corpus registry contains exactly 20 designated public URLs."""
    assert len(CORPUS_REGISTRY) == 20
    for entry in CORPUS_REGISTRY:
        assert "url" in entry
        assert entry["url"].startswith("http")
        assert "doc_category" in entry
        assert "source_domain" in entry
        assert "scheme_name" in entry


def test_html_sanitizer_removes_noise_and_scripts():
    """Verify HTML sanitizer removes script, style, header, nav, and footers."""
    sample_html = """
    <html>
      <head><title>Test</title><script>alert('xss');</script></head>
      <body>
        <header><nav>Home | Contact</nav></header>
        <div class="main-content">
          <h1>HDFC Small Cap Fund</h1>
          <p>The exit load is 1% if redeemed within 365 days.</p>
        </div>
        <footer>Copyright 2026</footer>
      </body>
    </html>
    """
    markdown = sanitize_html_to_markdown(sample_html)
    assert "alert('xss')" not in markdown
    assert "Home | Contact" not in markdown
    assert "HDFC Small Cap Fund" in markdown
    assert "The exit load is 1% if redeemed within 365 days." in markdown


def test_html_table_to_markdown_conversion():
    """Verify HTML table is converted into Markdown table format."""
    html_table = """
    <table>
      <tr><th>Parameter</th><th>Value</th></tr>
      <tr><td>Exit Load</td><td>1% within 1 year</td></tr>
      <tr><td>Expense Ratio</td><td>0.75%</td></tr>
    </table>
    """
    soup = BeautifulSoup(html_table, "html.parser")
    table_elem = soup.find("table")
    md_table = html_table_to_markdown(table_elem)
    
    assert "| Parameter | Value |" in md_table
    assert "| --- | --- |" in md_table
    assert "| Exit Load | 1% within 1 year |" in md_table
    assert "| Expense Ratio | 0.75% |" in md_table


def test_structure_aware_chunker():
    """Verify chunker builds chunks with required metadata payloads."""
    doc_entry = {
        "url": "https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth",
        "source_domain": "groww.in",
        "scheme_name": "HDFC Small Cap Fund Direct Growth",
        "doc_category": "Scheme Page",
        "fetched_at": "2026-08-05T21:00:00Z",
        "sanitized_markdown": """
# HDFC Small Cap Fund Direct Growth

## Overview
This is a small cap equity fund managed by HDFC AMC.

## Exit Load & Fees
Exit load of 1.00% if redeemed or switched out within 1 year from allotment date. Nil after 1 year.
Total Expense Ratio is 0.75% as of latest disclosures.
        """.strip(),
    }

    chunks = chunk_document(doc_entry)
    assert len(chunks) >= 2

    first_chunk = chunks[0]
    assert first_chunk.metadata.source_url == doc_entry["url"]
    assert first_chunk.metadata.source_domain == "groww.in"
    assert first_chunk.metadata.scheme_name == "HDFC Small Cap Fund Direct Growth"
    assert first_chunk.metadata.doc_category == "Scheme Page"
    assert first_chunk.metadata.last_crawled_at == "2026-08-05T21:00:00Z"
    assert first_chunk.metadata.chunk_id.startswith("805") or len(first_chunk.metadata.chunk_id) > 5


def test_daily_scheduler_configuration():
    """Verify daily scheduler is configured for 9:15 AM IST."""
    assert SCHEDULER_CRON_HOUR == 9
    assert SCHEDULER_CRON_MINUTE == 15
    assert SCHEDULER_TIMEZONE == "Asia/Kolkata"

    scheduler = setup_daily_scheduler()
    job = scheduler.get_job("daily_915am_ingestion_job")
    assert job is not None
    assert job.name == "Daily 9:15 AM Mutual Fund Corpus Ingestion Job"
