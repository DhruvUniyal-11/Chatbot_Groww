"""Indexer module for Dense (BAAI/bge-small-en-v1.5 + ChromaDB) and Sparse (BM25) Indexing."""

import logging
import pickle
import re
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple

import chromadb
from chromadb.config import Settings
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

from src.config import (
    CHROMA_PERSIST_DIR,
    CHROMA_COLLECTION_NAME,
    EMBEDDING_MODEL_NAME,
    PROCESSED_DATA_DIR,
)
from src.ingestion.chunker import DocumentChunk

logger = logging.getLogger(__name__)

# Global singletons for model caching
_EMBEDDING_MODEL: Optional[SentenceTransformer] = None
_CHROMA_CLIENT: Optional[chromadb.PersistentClient] = None


def get_embedding_model() -> SentenceTransformer:
    """Load and cache the BAAI/bge-small-en-v1.5 dense embedding model."""
    global _EMBEDDING_MODEL
    if _EMBEDDING_MODEL is None:
        logger.info(f"Loading Dense Embedding Model: {EMBEDDING_MODEL_NAME}")
        try:
            import torch
            torch.set_num_threads(1)
        except Exception:
            pass
        _EMBEDDING_MODEL = SentenceTransformer(EMBEDDING_MODEL_NAME, device="cpu")
    return _EMBEDDING_MODEL


def get_chroma_client() -> chromadb.PersistentClient:
    """Initialize or return persistent ChromaDB client."""
    global _CHROMA_CLIENT
    if _CHROMA_CLIENT is None:
        logger.info(f"Initializing ChromaDB Persistent Client at: {CHROMA_PERSIST_DIR}")
        _CHROMA_CLIENT = chromadb.PersistentClient(path=str(CHROMA_PERSIST_DIR))
    return _CHROMA_CLIENT


def get_chroma_collection():
    """Get or create the ChromaDB collection for mutual fund facts."""
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=CHROMA_COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )


def tokenize_for_bm25(text: str) -> List[str]:
    """Tokenize text into lowercase alphanumeric tokens for BM25 matching."""
    return re.findall(r"\w+", text.lower())


def save_bm25_index(bm25: BM25Okapi, chunks: List[DocumentChunk], file_path: Optional[Path] = None):
    """Serialize BM25 index and chunk mapping to disk."""
    path = file_path or (PROCESSED_DATA_DIR / "bm25_index.pkl")
    data = {
        "bm25": bm25,
        "chunks": [chunk.model_dump() for chunk in chunks],
    }
    with open(path, "wb") as f:
        pickle.dump(data, f)
    logger.info(f"Saved BM25 index and {len(chunks)} chunks to {path}")


def load_bm25_index(file_path: Optional[Path] = None) -> Tuple[Optional[BM25Okapi], List[Dict[str, Any]]]:
    """Load BM25 index and chunk list from disk."""
    path = file_path or (PROCESSED_DATA_DIR / "bm25_index.pkl")
    if not path.exists():
        logger.warning(f"BM25 index file not found at {path}")
        return None, []
    try:
        with open(path, "rb") as f:
            data = pickle.load(f)
        logger.info(f"Loaded BM25 index with {len(data.get('chunks', []))} chunks from {path}")
        return data.get("bm25"), data.get("chunks", [])
    except Exception as e:
        logger.error(f"Error loading BM25 index from {path}: {e}")
        return None, []


def index_chunks(chunks: List[DocumentChunk]) -> int:
    """
    Index a list of DocumentChunks into both ChromaDB (Dense) and BM25 (Sparse).
    Returns total count of indexed chunks.
    """
    if not chunks:
        logger.warning("No chunks provided for indexing.")
        return 0

    logger.info(f"Starting Dense & Sparse Indexing for {len(chunks)} chunks...")

    # Step 1: Compute Dense Embeddings using BAAI/bge-small-en-v1.5
    model = get_embedding_model()
    texts = [chunk.text for chunk in chunks]
    embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True).tolist()

    # Prepare ChromaDB inputs
    ids = [chunk.metadata.chunk_id for chunk in chunks]
    metadatas = [chunk.metadata.model_dump() for chunk in chunks]

    # Step 2: Add/Upsert into ChromaDB
    collection = get_chroma_collection()
    try:
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )
    except Exception as e:
        if "dimension" in str(e).lower():
            logger.warning(f"Embedding dimension mismatch detected ({e}). Resetting ChromaDB collection...")
            client = get_chroma_client()
            try:
                client.delete_collection(name=CHROMA_COLLECTION_NAME)
            except Exception:
                pass
            collection = get_chroma_collection()
            collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
            )
        else:
            raise e
    logger.info(f"Upserted {len(chunks)} embeddings into ChromaDB collection '{CHROMA_COLLECTION_NAME}'.")

    # Step 3: Build and persist BM25 Index
    tokenized_corpus = [tokenize_for_bm25(text) for text in texts]
    bm25 = BM25Okapi(tokenized_corpus)
    save_bm25_index(bm25, chunks)

    return len(chunks)
