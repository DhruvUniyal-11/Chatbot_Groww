"""End-to-End integration test suite for the complete Mutual Fund FAQ RAG Assistant."""

import pytest
from fastapi.testclient import TestClient
from src.pipeline import answer_user_query
from src.ui.app import app


@pytest.fixture
def api_client():
    """FastAPI TestClient fixture."""
    return TestClient(app)


def test_e2e_factual_query_pipeline():
    """Test end-to-end flow for a legitimate factual query."""
    query = "What is the exit load for HDFC Small Cap Fund?"
    res = answer_user_query(query)

    assert "text" in res
    assert res["is_refusal"] is False
    assert res["is_valid"] is True
    assert "Last updated from sources:" in res["text"]
    assert "groww.in" in res["primary_url"] or "hdfcfund.com" in res["primary_url"]


def test_e2e_advisory_refusal_pipeline():
    """Test end-to-end flow for an advisory query resulting in instant refusal."""
    query = "Should I buy HDFC Mid-Cap Opportunities Fund today?"
    res = answer_user_query(query)

    assert res["is_refusal"] is True
    assert "Facts-only" in res["text"]
    assert "cannot provide investment advice" in res["text"]
    assert "amfiindia.com" in res["text"]


def test_e2e_pii_scrubbing_pipeline():
    """Test end-to-end flow with PII data in user input."""
    query = "My PAN card is ABCDE1234F. What is the minimum SIP for HDFC NIFTY 50?"
    res = answer_user_query(query)

    assert res["contains_pii"] is True
    assert "ABCDE1234F" not in res["clean_query"]
    assert "[REDACTED_PAN]" in res["clean_query"]


def test_web_ui_chat_api_endpoint(api_client):
    """Test POST /api/chat endpoint."""
    response = api_client.post("/api/chat", json={"query": "What is the minimum SIP for HDFC NIFTY 50?"})
    assert response.status_code == 200
    data = response.json()
    assert "text" in data
    assert "is_refusal" in data
    assert "Last updated from sources:" in data["text"]


def test_web_ui_homepage_endpoint(api_client):
    """Test GET / endpoint returning HTML interface."""
    response = api_client.get("/")
    assert response.status_code == 200
    assert "Groww | Mutual Fund FAQ Assistant" in response.text
    assert "Facts-Only" in response.text
