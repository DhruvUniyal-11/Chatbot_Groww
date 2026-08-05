"""Unit tests for Phase 5 Post-Processing Compliance Validator."""

import pytest
from src.generation.validator import (
    count_sentences,
    enforce_sentence_limit,
    validate_and_format_response,
    extract_markdown_links,
)


def test_count_sentences():
    """Test counting sentences in text with markdown links."""
    text = "Exit load is 1.00% within 1 year. For details, see [HDFC Small Cap](https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth).\nLast updated from sources: 2026-08-05"
    sentences = count_sentences(text)
    assert len(sentences) == 3


def test_enforce_sentence_limit():
    """Test sentence limit truncation to max 3 sentences."""
    over_limit_text = (
        "Exit load is 1.00% within 1 year. Expense ratio is 0.75%. Minimum SIP is Rs 100 per month. "
        "Fund manager is Chirag Setalvad. Check details at [HDFC Small Cap](https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth).\n"
        "Last updated from sources: 2026-08-05"
    )

    truncated = enforce_sentence_limit(over_limit_text, max_sentences=3)
    sentences = count_sentences(truncated)
    assert len(sentences) <= 3
    assert "Last updated from sources: 2026-08-05" in truncated


def test_validate_missing_citation_and_footer():
    """Test auto-correcting missing citation link and missing footer."""
    raw_response = {
        "text": "Exit load is 1.00% if redeemed within 365 days."
    }
    source_meta = (
        "https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth",
        "HDFC Small Cap Fund Direct Growth",
        "2026-08-05",
    )

    validated = validate_and_format_response(raw_response, source_meta)
    text = validated["text"]

    assert "[HDFC Small Cap Fund Direct Growth](https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth)" in text
    assert "Last updated from sources: 2026-08-05" in text


def test_prohibited_advisory_term_blocking():
    """Test blocking responses that contain prohibited financial advisory words."""
    advisory_response = {
        "text": "You should buy this fund as it is the best fund for 5 years. [Source](https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth).\nLast updated from sources: 2026-08-05"
    }
    source_meta = (
        "https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth",
        "HDFC Small Cap Fund Direct Growth",
        "2026-08-05",
    )

    validated = validate_and_format_response(advisory_response, source_meta)
    assert validated["is_valid"] is False
    assert "Prohibited advisory terms detected" in validated["violations"]
    assert "cannot provide investment advice" in validated["text"]
