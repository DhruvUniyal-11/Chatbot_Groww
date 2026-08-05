"""Structure-aware header chunker module with rich metadata payload generation."""

import hashlib
import logging
import re
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field

from src.config import CHUNK_SIZE_TOKENS, CHUNK_OVERLAP_TOKENS

logger = logging.getLogger(__name__)


class ChunkMetadata(BaseModel):
    """Metadata schema for each chunk stored in ChromaDB."""
    chunk_id: str
    source_url: str
    source_domain: str
    scheme_name: str
    doc_category: str
    section_header: str
    last_crawled_at: str
    content_hash: str


class DocumentChunk(BaseModel):
    """Complete Chunk object with text content and metadata payload."""
    text: str
    metadata: ChunkMetadata


def estimate_tokens(text: str) -> int:
    """Estimate token count for text (~4 characters per token average in English)."""
    return len(text.split())  # Word count is a close proxy for financial tokens


def split_text_with_overlap(text: str, max_tokens: int = CHUNK_SIZE_TOKENS, overlap: int = CHUNK_OVERLAP_TOKENS) -> List[str]:
    """
    Split text into token windows with overlap.
    Preserves lines and paragraphs where possible.
    """
    words = text.split()
    if len(words) <= max_tokens:
        return [text]

    chunks = []
    start = 0
    while start < len(words):
        end = start + max_tokens
        chunk_words = words[start:end]
        chunks.append(" ".join(chunk_words))
        start += (max_tokens - overlap)

    return chunks


def chunk_document(doc_entry: Dict[str, Any]) -> List[DocumentChunk]:
    """
    Structure-aware Markdown chunking.
    Splits document by headings (#, ##, ###) while maintaining context headers,
    enforcing chunk size constraints (300-500 tokens), and tagging metadata.
    """
    markdown = doc_entry.get("sanitized_markdown", "")
    source_url = doc_entry.get("url", "")
    source_domain = doc_entry.get("source_domain", "")
    scheme_name = doc_entry.get("scheme_name", "")
    doc_category = doc_entry.get("doc_category", "")
    last_crawled_at = doc_entry.get("fetched_at", "")

    if not markdown:
        logger.warning(f"No markdown content to chunk for URL: {source_url}")
        return []

    # Split document by markdown headings
    heading_pattern = re.compile(r"^(#{1,4}\s+.+)$", re.MULTILINE)
    sections = heading_pattern.split(markdown)

    raw_chunks: List[tuple[str, str]] = []  # List of (section_header, text)
    current_header = scheme_name

    if sections:
        i = 0
        while i < len(sections):
            section_part = sections[i].strip()
            if not section_part:
                i += 1
                continue

            if heading_pattern.match(section_part):
                current_header = section_part.lstrip("#").strip()
                # Next section_part is the content under this heading
                if i + 1 < len(sections):
                    content_part = sections[i + 1].strip()
                    raw_chunks.append((current_header, content_part))
                    i += 2
                else:
                    i += 1
            else:
                raw_chunks.append((current_header, section_part))
                i += 1
    else:
        raw_chunks.append((scheme_name, markdown))

    # Process raw_chunks with token size split
    final_chunks: List[DocumentChunk] = []
    chunk_counter = 1

    url_slug = hashlib.md5(source_url.encode()).hexdigest()[:8]

    for section_header, text in raw_chunks:
        if not text.strip():
            continue

        text_blocks = split_text_with_overlap(text, max_tokens=CHUNK_SIZE_TOKENS, overlap=CHUNK_OVERLAP_TOKENS)

        for block in text_blocks:
            chunk_id = f"{url_slug}_chunk_{chunk_counter:03d}"
            c_hash = hashlib.md5(block.encode("utf-8")).hexdigest()

            # Prepend context section header if not present
            formatted_text = f"[{scheme_name} > {section_header}]\n{block}" if section_header != scheme_name else f"[{scheme_name}]\n{block}"

            metadata = ChunkMetadata(
                chunk_id=chunk_id,
                source_url=source_url,
                source_domain=source_domain,
                scheme_name=scheme_name,
                doc_category=doc_category,
                section_header=section_header,
                last_crawled_at=last_crawled_at,
                content_hash=c_hash,
            )

            chunk_obj = DocumentChunk(text=formatted_text, metadata=metadata)
            final_chunks.append(chunk_obj)
            chunk_counter += 1

    logger.info(f"Generated {len(final_chunks)} chunks for URL: {source_url}")
    return final_chunks
