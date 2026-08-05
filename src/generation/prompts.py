"""System Prompts module for strictly constrained Facts-Only RAG Generation."""

import logging
from typing import Dict, List, Any, Tuple

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an official Facts-Only Mutual Fund FAQ Assistant for HDFC Mutual Funds.
Your task is to answer the user's query strictly and exclusively using the factual context provided below.

HARD COMPLIANCE CONSTRAINTS:
1. MAX 3 SENTENCES: Your entire response MUST be complete in 3 sentences or fewer.
2. STRICT GROUNDING: State ONLY facts explicitly present in the context. Do NOT use parametric memory or external knowledge.
3. SINGLE SOURCE CITATION: Include EXACTLY ONE Markdown citation link to the primary source URL provided in the context (format: [Source Name](url)).
4. MANDATORY FOOTER: Append the mandatory footer on a new line at the end: "Last updated from sources: <date>" using the source date from context metadata.
5. ZERO ADVICE: Never recommend, rank, or advise on investments. Be purely factual.

Context Information:
{context_text}
"""


def extract_primary_source_metadata(context_chunks: List[Dict[str, Any]]) -> Tuple[str, str, str]:
    """
    Extract primary source URL, domain/scheme title, and last crawled date from context chunks.
    
    Returns:
        Tuple[str, str, str]: (primary_url, source_name, last_updated_date)
    """
    if not context_chunks:
        return ("https://groww.in/mutual-funds", "Groww Mutual Funds", "2026-08-05")

    first_metadata = context_chunks[0].get("metadata", {})
    primary_url = first_metadata.get("source_url", "https://groww.in/mutual-funds")
    scheme_name = first_metadata.get("scheme_name", "Official Scheme Page")
    raw_date = first_metadata.get("last_crawled_at", "2026-08-05")
    
    # Format ISO date to YYYY-MM-DD
    last_updated_date = raw_date.split("T")[0] if "T" in raw_date else raw_date

    return (primary_url, scheme_name, last_updated_date)


def build_context_string(context_chunks: List[Dict[str, Any]]) -> str:
    """Format candidate context chunks into structured prompt context."""
    if not context_chunks:
        return "No relevant scheme facts found in corpus."

    formatted_blocks = []
    for idx, chunk in enumerate(context_chunks, start=1):
        text = chunk.get("text", "").strip()
        metadata = chunk.get("metadata", {})
        url = metadata.get("source_url", "")
        scheme = metadata.get("scheme_name", "")
        section = metadata.get("section_header", "")
        date = metadata.get("last_crawled_at", "")

        block = f"--- Chunk {idx} ---\nSource: {scheme} ({section})\nURL: {url}\nDate: {date}\nContent:\n{text}"
        formatted_blocks.append(block)

    return "\n\n".join(formatted_blocks)


def build_rag_prompt(query: str, context_chunks: List[Dict[str, Any]]) -> Tuple[str, Tuple[str, str, str]]:
    """
    Construct the full RAG prompt and return metadata.
    
    Returns:
        Tuple[str, Tuple[str, str, str]]: (full_prompt_text, (primary_url, source_name, date))
    """
    context_text = build_context_string(context_chunks)
    source_meta = extract_primary_source_metadata(context_chunks)
    
    prompt = SYSTEM_PROMPT.format(context_text=context_text)
    user_prompt = f"\nUser Query: {query}\nAnswer:"
    
    full_prompt = f"{prompt}\n{user_prompt}"
    return full_prompt, source_meta
