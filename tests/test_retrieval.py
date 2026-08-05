"""Unit tests for Phase 2 Indexing, Hybrid Retrieval (RRF), and Re-ranking."""

import pytest
from src.ingestion.chunker import DocumentChunk, ChunkMetadata
from src.retrieval.indexer import index_chunks, get_chroma_collection, load_bm25_index
from src.retrieval.hybrid_retriever import hybrid_search, search_dense, search_sparse, reciprocal_rank_fusion
from src.retrieval.reranker import rerank_chunks


@pytest.fixture
def sample_chunks():
    """Fixture producing test DocumentChunks."""
    return [
        DocumentChunk(
            text="[HDFC Small Cap Fund > Expenses]\nExit load of HDFC Small Cap Fund is 1.00% if redeemed within 1 year from allotment.",
            metadata=ChunkMetadata(
                chunk_id="test_small_cap_001",
                source_url="https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth",
                source_domain="groww.in",
                scheme_name="HDFC Small Cap Fund Direct Growth",
                doc_category="Scheme Page",
                section_header="Expenses & Exit Load",
                last_crawled_at="2026-08-05T21:00:00Z",
                content_hash="hash001",
            )
        ),
        DocumentChunk(
            text="[HDFC Mid-Cap Opportunities Fund > Expenses]\nExit load of HDFC Mid-Cap Fund is 1.00% if redeemed within 1 year.",
            metadata=ChunkMetadata(
                chunk_id="test_mid_cap_002",
                source_url="https://groww.in/mutual-funds/hdfc-mid-cap-fund-direct-growth",
                source_domain="groww.in",
                scheme_name="HDFC Mid-Cap Opportunities Fund Direct Growth",
                doc_category="Scheme Page",
                section_header="Expenses & Exit Load",
                last_crawled_at="2026-08-05T21:00:00Z",
                content_hash="hash002",
            )
        ),
        DocumentChunk(
            text="[HDFC Index Fund NIFTY 50 > Investment Details]\nMinimum SIP amount for HDFC Index Fund NIFTY 50 is Rs 100 per month.",
            metadata=ChunkMetadata(
                chunk_id="test_nifty50_003",
                source_url="https://groww.in/mutual-funds/hdfc-nifty-50-index-fund-direct-growth",
                source_domain="groww.in",
                scheme_name="HDFC Index Fund - NIFTY 50 Plan Direct Growth",
                doc_category="Scheme Page",
                section_header="Investment Details",
                last_crawled_at="2026-08-05T21:00:00Z",
                content_hash="hash003",
            )
        ),
    ]


def test_chunk_indexing(sample_chunks):
    """Test indexing chunks into ChromaDB and BM25."""
    indexed_count = index_chunks(sample_chunks)
    assert indexed_count == len(sample_chunks)

    # Verify ChromaDB collection
    collection = get_chroma_collection()
    assert collection.count() >= len(sample_chunks)

    # Verify BM25 index
    bm25, chunks = load_bm25_index()
    assert bm25 is not None
    assert len(chunks) == len(sample_chunks)


def test_reciprocal_rank_fusion():
    """Test pure RRF fusion calculation."""
    dense_res = [
        {"text": "Chunk A", "metadata": {"chunk_id": "c_a"}},
        {"text": "Chunk B", "metadata": {"chunk_id": "c_b"}},
    ]
    sparse_res = [
        {"text": "Chunk B", "metadata": {"chunk_id": "c_b"}},
        {"text": "Chunk C", "metadata": {"chunk_id": "c_c"}},
    ]

    fused = reciprocal_rank_fusion(dense_res, sparse_res, top_k=3)
    assert len(fused) == 3
    # Chunk B is present in both dense and sparse, so its RRF score should be highest
    assert fused[0]["metadata"]["chunk_id"] == "c_b"


def test_hybrid_search(sample_chunks):
    """Test hybrid search over indexed test chunks."""
    index_chunks(sample_chunks)

    query = "What is the exit load for HDFC Small Cap Fund?"
    results = hybrid_search(query, top_n=5)
    assert len(results) > 0
    assert "exit load" in results[0]["text"].lower() or "hdfc" in results[0]["text"].lower()


test_where_filter = None  # global variable placeholder if needed

def test_metadata_filtering(sample_chunks):
    """Test hybrid search with metadata payload filtering."""
    index_chunks(sample_chunks)

    query = "exit load"
    filter_dict = {"scheme_name": "HDFC Small Cap Fund Direct Growth"}
    results = hybrid_search(query, top_n=5, where_filter=filter_dict)

    assert len(results) > 0
    for r in results:
        assert r["metadata"]["scheme_name"] == "HDFC Small Cap Fund Direct Growth"


def test_reranker(sample_chunks):
    """Test Cross-Encoder re-ranker reduces candidates to Top-K."""
    candidates = [
        {"text": c.text, "metadata": c.metadata.model_dump()} for c in sample_chunks
    ]
    query = "minimum SIP amount for NIFTY 50"

    reranked = rerank_chunks(query, candidates, top_k=1)
    assert len(reranked) == 1
    assert "nifty 50" in reranked[0]["text"].lower() or "sip" in reranked[0]["text"].lower()
