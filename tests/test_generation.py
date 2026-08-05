"""Unit tests for Phase 4 Constrained LLM Generation Engine."""

import pytest
import re
from src.generation.prompts import (
    build_rag_prompt,
    build_context_string,
    extract_primary_source_metadata,
    SYSTEM_PROMPT,
)
from src.generation.llm_generator import generate_answer_fallback, generate_answer_with_llm


@pytest.fixture
def sample_context_chunks():
    """Fixture producing sample context chunks for generation tests."""
    return [
        {
            "text": "[HDFC Small Cap Fund Direct Growth > Expenses & Fees]\nExit load is 1.00% if redeemed within 1 year from allotment date. Nil after 1 year. Total Expense Ratio is 0.75%.",
            "metadata": {
                "chunk_id": "test_chunk_001",
                "source_url": "https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth",
                "source_domain": "groww.in",
                "scheme_name": "HDFC Small Cap Fund Direct Growth",
                "doc_category": "Scheme Page",
                "section_header": "Expenses & Fees",
                "last_crawled_at": "2026-08-05T21:00:00Z",
                "content_hash": "abc123hash",
            },
        }
    ]


def test_extract_primary_source_metadata(sample_context_chunks):
    """Test extracting URL, scheme title, and last updated date."""
    url, title, date = extract_primary_source_metadata(sample_context_chunks)
    assert url == "https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth"
    assert title == "HDFC Small Cap Fund Direct Growth"
    assert date == "2026-08-05"


def test_build_context_string(sample_context_chunks):
    """Test context string formatting for LLM prompt."""
    context_str = build_context_string(sample_context_chunks)
    assert "--- Chunk 1 ---" in context_str
    assert "HDFC Small Cap Fund Direct Growth" in context_str
    assert "Exit load is 1.00%" in context_str


def test_build_rag_prompt(sample_context_chunks):
    """Test system prompt construction with constraints."""
    query = "What is the exit load of HDFC Small Cap Fund?"
    full_prompt, meta = build_rag_prompt(query, sample_context_chunks)

    assert "HARD COMPLIANCE CONSTRAINTS" in full_prompt
    assert "MAX 3 SENTENCES" in full_prompt
    assert "User Query: What is the exit load of HDFC Small Cap Fund?" in full_prompt
    assert meta[0] == "https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth"


def test_generate_answer_fallback(sample_context_chunks):
    """Test deterministic fallback generator compliance."""
    query = "What is the exit load?"
    res = generate_answer_fallback(query, sample_context_chunks)

    assert "text" in res
    text = res["text"]
    assert "Last updated from sources: 2026-08-05" in text
    assert "[HDFC Small Cap Fund Direct Growth](https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth)" in text

    # Verify sentence count <= 3
    sentences = [s.strip() for s in re.split(r"\.\s+|\n", text) if s.strip()]
    assert len(sentences) <= 3
