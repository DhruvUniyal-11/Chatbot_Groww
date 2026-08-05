"""Re-ranker module using Cross-Encoder (BAAI/bge-reranker-large) for context selection."""

import logging
from typing import Dict, List, Optional, Any
from sentence_transformers import CrossEncoder

from src.config import RERANKER_MODEL_NAME

logger = logging.getLogger(__name__)

# Global singleton for CrossEncoder model caching
_RERANKER_MODEL: Optional[CrossEncoder] = None


def get_reranker_model() -> Optional[CrossEncoder]:
    """Load and cache the CrossEncoder re-ranker model."""
    global _RERANKER_MODEL
    if _RERANKER_MODEL is None:
        logger.info(f"Loading Cross-Encoder Re-ranker Model: {RERANKER_MODEL_NAME}")
        try:
            import torch
            torch.set_num_threads(1)
            _RERANKER_MODEL = CrossEncoder(RERANKER_MODEL_NAME, max_length=512, device="cpu")
        except Exception as e:
            logger.error(f"Failed to load Cross-Encoder model {RERANKER_MODEL_NAME}: {e}")
            _RERANKER_MODEL = None
    return _RERANKER_MODEL


def rerank_chunks(
    query: str,
    candidate_chunks: List[Dict[str, Any]],
    top_k: int = 3
) -> List[Dict[str, Any]]:
    """
    Re-rank Top-20 candidate chunks using Cross-Encoder scoring.
    Returns Top-K (default Top-3) highest relevance context chunks.
    """
    if not candidate_chunks:
        return []

    if len(candidate_chunks) <= top_k:
        return candidate_chunks

    reranker = get_reranker_model()
    if reranker is None:
        logger.warning("Cross-Encoder unavailable. Returning Top-K candidates based on RRF scores.")
        return candidate_chunks[:top_k]

    logger.info(f"Re-ranking {len(candidate_chunks)} candidate chunks for query: '{query}'")

    # Build query-passage pairs
    pairs = [(query, chunk["text"]) for chunk in candidate_chunks]

    try:
        scores = reranker.predict(pairs)

        for idx, score in enumerate(scores):
            candidate_chunks[idx]["rerank_score"] = float(score)

        # Sort candidate chunks by Cross-Encoder score descending
        reranked_chunks = sorted(candidate_chunks, key=lambda x: x.get("rerank_score", 0.0), reverse=True)
        
        logger.info(f"Re-ranking complete. Top chunk rerank score: {reranked_chunks[0].get('rerank_score', 0.0):.4f}")
        return reranked_chunks[:top_k]
    except Exception as e:
        logger.error(f"Error during Cross-Encoder re-ranking: {e}")
        return candidate_chunks[:top_k]
