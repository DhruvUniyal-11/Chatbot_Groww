"""Unit tests for Phase 3 Pre-Retrieval Guardrails (PII Scrubber, Intent Classifier, Refusal Engine)."""

import pytest
import re
from src.guardrails.pii_scrubber import scrub_pii
from src.guardrails.intent_classifier import classify_intent, extract_scheme_mention, IntentCategory
from src.guardrails.refusal_engine import generate_refusal_response, AMFI_EDUCATIONAL_URL, SEBI_EDUCATIONAL_URL


def test_pii_scrubber_pan_and_aadhaar():
    """Test redaction of PAN and Aadhaar numbers."""
    text = "My PAN card is ABCDE1234F and Aadhaar is 1234 5678 9012."
    scrubbed, has_pii = scrub_pii(text)
    assert has_pii is True
    assert "ABCDE1234F" not in scrubbed
    assert "1234 5678 9012" not in scrubbed
    assert "[REDACTED_PAN]" in scrubbed
    assert "[REDACTED_AADHAAR]" in scrubbed


def test_pii_scrubber_folio_phone_email():
    """Test redaction of Folio #, Phone, and Email."""
    text = "Check Folio: 987654321, phone +919876543210, email investor@example.com."
    scrubbed, has_pii = scrub_pii(text)
    assert has_pii is True
    assert "987654321" not in scrubbed
    assert "investor@example.com" not in scrubbed
    assert "[REDACTED_FOLIO]" in scrubbed
    assert "[REDACTED_PHONE]" in scrubbed
    assert "[REDACTED_EMAIL]" in scrubbed


def test_intent_classifier_factual():
    """Test classification of factual in-scope queries."""
    factual_queries = [
        "What is the exit load for HDFC Small Cap Fund?",
        "What is the total expense ratio of HDFC Mid-Cap?",
        "How do I download my capital gains tax statement?",
        "What is the minimum SIP amount for HDFC NIFTY 50?",
        "What is the lock-in period for ELSS?",
    ]
    for q in factual_queries:
        intent = classify_intent(q)
        assert intent == IntentCategory.FACTUAL_IN_SCOPE, f"Failed for query: {q}"


def test_intent_classifier_advisory():
    """Test classification of advisory and comparative queries."""
    advisory_queries = [
        "Should I buy HDFC Small Cap Fund today?",
        "Which mutual fund is best for high returns?",
        "Where should I invest Rs 10000 per month?",
        "Compare returns of HDFC Mid-Cap and HDFC Equity Fund.",
        "Will the NAV of HDFC Flexi Cap go up next month?",
    ]
    for q in advisory_queries:
        intent = classify_intent(q)
        assert intent == IntentCategory.ADVISORY_COMPARATIVE, f"Failed for query: {q}"


def test_intent_classifier_out_of_corpus():
    """Test classification of out-of-corpus queries."""
    out_of_corpus_queries = [
        "What is the recipe for butter chicken?",
        "Who won the cricket match yesterday?",
    ]
    for q in out_of_corpus_queries:
        intent = classify_intent(q)
        assert intent == IntentCategory.OUT_OF_CORPUS, f"Failed for query: {q}"


def test_extract_scheme_mention():
    """Test extraction of canonical scheme names."""
    scheme = extract_scheme_mention("What is the exit load for HDFC Small Cap Fund?")
    assert scheme == "HDFC Small Cap Fund Direct Growth"

    scheme_baf = extract_scheme_mention("Tell me about balanced advantage fund")
    assert scheme_baf == "HDFC Balanced Advantage Fund Direct Growth"


def test_refusal_engine():
    """Test generation of compliant refusal responses."""
    resp_advisory = generate_refusal_response(IntentCategory.ADVISORY_COMPARATIVE)
    assert resp_advisory["is_refusal"] is True
    assert "Facts-only" in resp_advisory["text"]
    assert "cannot provide investment advice" in resp_advisory["text"]
    assert AMFI_EDUCATIONAL_URL in resp_advisory["text"]
    
    # Count sentences properly (splitting on . followed by space or end of string)
    sentences = [s.strip() for s in re.split(r"\.\s+", resp_advisory["text"]) if s.strip()]
    assert len(sentences) <= 3

    resp_ooc = generate_refusal_response(IntentCategory.OUT_OF_CORPUS)
    assert resp_ooc["is_refusal"] is True
    assert SEBI_EDUCATIONAL_URL in resp_ooc["text"]
