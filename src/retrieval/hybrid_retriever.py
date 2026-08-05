"""Hybrid Retriever module implementing Reciprocal Rank Fusion (RRF) over Dense (ChromaDB) + Sparse (BM25)."""

import logging
from typing import Dict, List, Optional, Any, Tuple

from src.retrieval.indexer import (
    get_embedding_model,
    get_chroma_collection,
    load_bm25_index,
    tokenize_for_bm25,
)

logger = logging.getLogger(__name__)

# BGE Instruction prefix for queries as recommended by BAAI
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


def reciprocal_rank_fusion(
    dense_results: List[Dict[str, Any]],
    sparse_results: List[Dict[str, Any]],
    weight_dense: float = 0.6,
    weight_sparse: float = 0.4,
    rrf_k: int = 60,
    top_k: int = 20,
) -> List[Dict[str, Any]]:
    """
    Combine Dense and Sparse search results using Reciprocal Rank Fusion (RRF).
    RRF Score = weight_dense / (rrf_k + rank_dense) + weight_sparse / (rrf_k + rank_sparse)
    """
    scores: Dict[str, float] = {}
    chunk_map: Dict[str, Dict[str, Any]] = {}

    # Process Dense Ranks
    for rank, item in enumerate(dense_results, start=1):
        cid = item["metadata"]["chunk_id"]
        chunk_map[cid] = item
        scores[cid] = scores.get(cid, 0.0) + (weight_dense / (rrf_k + rank))

    # Process Sparse Ranks
    for rank, item in enumerate(sparse_results, start=1):
        cid = item["metadata"]["chunk_id"]
        if cid not in chunk_map:
            chunk_map[cid] = item
        scores[cid] = scores.get(cid, 0.0) + (weight_sparse / (rrf_k + rank))

    # Sort chunks by fused RRF score descending
    sorted_cids = sorted(scores.keys(), key=lambda cid: scores[cid], reverse=True)

    fused_results = []
    for cid in sorted_cids[:top_k]:
        res = dict(chunk_map[cid])
        res["rrf_score"] = scores[cid]
        fused_results.append(res)

    return fused_results


def search_dense(
    query: str, top_n: int = 20, where_filter: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """Search ChromaDB using dense embeddings from BAAI/bge-small-en-v1.5."""
    model = get_embedding_model()
    # Format query with BGE instruction prefix
    formatted_query = f"{BGE_QUERY_PREFIX}{query}"
    query_vector = model.encode(formatted_query, normalize_embeddings=True).tolist()

    collection = get_chroma_collection()
    
    query_kwargs: Dict[str, Any] = {
        "query_embeddings": [query_vector],
        "n_results": top_n,
        "include": ["documents", "metadatas", "distances"],
    }
    if where_filter:
        query_kwargs["where"] = where_filter

    results = collection.query(**query_kwargs)

    dense_candidates = []
    if results and results["ids"] and results["ids"][0]:
        for i in range(len(results["ids"][0])):
            cid = results["ids"][0][i]
            text = results["documents"][0][i]
            metadata = results["metadatas"][0][i]
            distance = results["distances"][0][i] if results.get("distances") else 0.0

            dense_candidates.append({
                "text": text,
                "metadata": metadata,
                "dense_distance": distance,
            })

    return dense_candidates


def search_sparse(
    query: str, top_n: int = 20, where_filter: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """Search BM25 index using tokenized keyword search."""
    bm25, chunks = load_bm25_index()
    if not bm25 or not chunks:
        logger.warning("BM25 index not available for sparse search.")
        return []

    tokens = tokenize_for_bm25(query)
    if not tokens:
        return []

    bm25_scores = bm25.get_scores(tokens)

    # Pair chunks with scores
    scored_chunks = []
    for idx, score in enumerate(bm25_scores):
        if score > 0:
            chunk_data = chunks[idx]
            metadata = chunk_data.get("metadata", {})
            
            # Apply metadata filter if specified
            if where_filter:
                match = all(metadata.get(k) == v for k, v in where_filter.items())
                if not match:
                    continue

            scored_chunks.append({
                "text": chunk_data.get("text", ""),
                "metadata": metadata,
                "bm25_score": float(score),
            })

    # Sort by BM25 score descending
    scored_chunks.sort(key=lambda x: x["bm25_score"], reverse=True)
    return scored_chunks[:top_n]


def hybrid_search(
    query: str,
    top_n: int = 20,
    where_filter: Optional[Dict[str, Any]] = None,
    weight_dense: float = 0.6,
    weight_sparse: float = 0.4,
) -> List[Dict[str, Any]]:
    """
    Perform Hybrid Search combining Dense (bge-small-en-v1.5 + ChromaDB) and Sparse (BM25).
    Returns Top-N RRF fused candidate chunks.
    """
    logger.info(f"Executing Hybrid Search for query: '{query}'")
    dense_results = search_dense(query, top_n=top_n, where_filter=where_filter)
    sparse_results = search_sparse(query, top_n=top_n, where_filter=where_filter)

    fused_results = reciprocal_rank_fusion(
        dense_results,
        sparse_results,
        weight_dense=weight_dense,
        weight_sparse=weight_sparse,
        top_k=top_n,
    )
    logger.info(f"Hybrid Search returned {len(fused_results)} candidate chunks.")
    return fused_results
