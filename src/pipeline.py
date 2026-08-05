"""End-to-End Pipeline Coordinator joining PII Scrubbing, Intent Classification, Hybrid Retrieval, Re-ranking, LLM Generation, and Compliance Validation."""

import logging
from typing import Dict, Any, Tuple

from src.guardrails.pii_scrubber import scrub_pii
from src.guardrails.intent_classifier import (
    classify_intent,
    extract_scheme_mention,
    IntentCategory,
)
from src.guardrails.refusal_engine import generate_refusal_response
from src.retrieval.hybrid_retriever import hybrid_search
from src.retrieval.reranker import rerank_chunks
from src.generation.prompts import extract_primary_source_metadata
from src.generation.llm_generator import generate_answer_with_llm
from src.generation.validator import validate_and_format_response

logger = logging.getLogger(__name__)


def answer_user_query(raw_query: str) -> Dict[str, Any]:
    """
    Complete End-to-End Mutual Fund FAQ Assistant RAG Pipeline.
    
    Flow:
    1. PII Scrubbing (PAN, Aadhaar, Folio #, Phone, Email, OTP)
    2. Intent Classification (Factual vs Advisory/Comparative vs Out-of-Corpus)
    3. Refusal Engine Routing (for non-factual queries)
    4. Hybrid Retrieval (bge-small-en-v1.5 + ChromaDB + BM25)
    5. Cross-Encoder Re-Ranking (Top-3 context selection)
    6. Constrained LLM Generation (temp=0.0)
    7. Post-Processing Compliance Validation (<=3 sentences, 1 citation, footer)
    """
    if not raw_query or not raw_query.strip():
        return {
            "query": raw_query,
            "text": "Facts-only: Please enter a valid query about mutual fund scheme facts.\nLast updated from sources: 2026-08-05",
            "is_refusal": True,
            "is_valid": True,
        }

    # Step 1: PII Scrubbing
    clean_query, contains_pii = scrub_pii(raw_query)
    logger.info(f"Query processed (PII Scrubbed: {contains_pii}): {clean_query}")

    # Step 2: Intent Classification
    intent = classify_intent(clean_query)
    logger.info(f"Intent Category: {intent}")

    # Step 3: Immediate Refusal Routing for Advisory/Comparative or Out-of-Corpus queries
    if intent in (IntentCategory.ADVISORY_COMPARATIVE, IntentCategory.OUT_OF_CORPUS):
        refusal_dict = generate_refusal_response(intent)
        return {
            "query": raw_query,
            "clean_query": clean_query,
            "text": refusal_dict["text"],
            "intent": intent.value,
            "is_refusal": True,
            "is_valid": True,
            "contains_pii": contains_pii,
        }

    # Step 4: Metadata Filter Extraction & Hybrid Retrieval (Vector + BM25)
    scheme_mention = extract_scheme_mention(clean_query)
    where_filter = {"scheme_name": scheme_mention} if scheme_mention else None

    candidate_chunks = hybrid_search(
        query=clean_query,
        top_n=20,
        where_filter=where_filter,
    )

    # Fallback to unfiltered hybrid search if scheme filter returned no chunks
    if not candidate_chunks and where_filter:
        logger.info("Filtered hybrid search yielded 0 results. Retrying unfiltered hybrid search...")
        candidate_chunks = hybrid_search(query=clean_query, top_n=20)

    # Step 5: Cross-Encoder Re-Ranking (Top-3)
    top_chunks = rerank_chunks(clean_query, candidate_chunks, top_k=3)
    source_meta = extract_primary_source_metadata(top_chunks)

    # Step 6: Constrained LLM Generation
    raw_answer = generate_answer_with_llm(clean_query, top_chunks)

    # Step 7: Compliance Validation
    validated_response = validate_and_format_response(raw_answer, source_meta)

    return {
        "query": raw_query,
        "clean_query": clean_query,
        "text": validated_response["text"],
        "intent": intent.value,
        "is_refusal": False,
        "is_valid": validated_response["is_valid"],
        "violations": validated_response.get("violations", []),
        "primary_url": validated_response.get("primary_url", source_meta[0]),
        "contains_pii": contains_pii,
        "retrieved_chunks_count": len(top_chunks),
    }
