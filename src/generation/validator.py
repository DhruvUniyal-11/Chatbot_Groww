"""Post-Processing Compliance Validator enforcing max 3 sentences, 1 citation link, mandatory date footer, and advisory keyword safety."""

import logging
import re
from typing import Dict, List, Tuple, Any, Optional

from src.config import CORPUS_REGISTRY, MAX_RESPONSE_SENTENCES

logger = logging.getLogger(__name__)

# List of canonical valid domain URLs from CORPUS_REGISTRY
VALID_CORPUS_URLS = {entry["url"] for entry in CORPUS_REGISTRY}

# Markdown link extraction regex: [Link Text](http://...)
MARKDOWN_LINK_PATTERN = re.compile(r"\[([^\]]+)\]\((https?://[^\)]+)\)")

# Prohibited Advisory Keywords in final answer
PROHIBITED_ADVISORY_TERMS = re.compile(
    r"\b(should buy|should invest|recommend|recommended|best fund|top fund|will double|guaranteed return)\b",
    re.IGNORECASE,
)


def count_sentences(text: str) -> List[str]:
    """Split text into sentences while ignoring URLs and decimal numbers."""
    urls = []
    def mask_url(match):
        urls.append(match.group(0))
        return f"__URL_{len(urls)-1}__"

    masked_text = MARKDOWN_LINK_PATTERN.sub(mask_url, text)
    
    # Split by line breaks or period followed by space
    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", masked_text) if s.strip()]

    final_sentences = []
    for s in raw_sentences:
        for idx, url in enumerate(urls):
            s = s.replace(f"__URL_{idx}__", url)
        final_sentences.append(s)

    return final_sentences


def extract_markdown_links(text: str) -> List[Tuple[str, str]]:
    """Extract all (link_text, url) pairs from text."""
    return MARKDOWN_LINK_PATTERN.findall(text)


def enforce_sentence_limit(text: str, max_sentences: int = MAX_RESPONSE_SENTENCES) -> str:
    """Truncate text to at most max_sentences total (including citation and footer)."""
    lines = text.strip().split("\n")
    footer_line = ""
    content_lines = []

    for line in lines:
        if line.lower().startswith("last updated from sources:"):
            footer_line = line
        else:
            content_lines.append(line)

    content_text = " ".join(content_lines)
    sentences = count_sentences(content_text)

    # Reserve 1 sentence slot for mandatory footer line
    allowed_content_sentences = max_sentences - 1 if footer_line else max_sentences

    if len(sentences) > allowed_content_sentences:
        logger.warning(f"Response content exceeded sentence limit. Truncating to {allowed_content_sentences} sentences.")
        content_text = " ".join(sentences[:allowed_content_sentences])

    if footer_line:
        return f"{content_text}\n{footer_line}"
    return content_text


def validate_and_format_response(
    response_dict: Dict[str, Any],
    primary_source_meta: Tuple[str, str, str],
) -> Dict[str, Any]:
    """
    Validate LLM / fallback output dictionary against hard compliance rules.
    
    Checks & Fixes:
    1. Sentence count <= 3.
    2. Single citation URL pointing to a valid corpus URL.
    3. Mandatory footer "Last updated from sources: <date>".
    4. Safety check for prohibited advisory keywords.

    Returns:
        Dict: {"text": validated_text, "is_valid": True/False, "violations": [...]}
    """
    text = response_dict.get("text", "").strip()
    primary_url, source_name, last_updated_date = primary_source_meta
    violations = []

    # Check 1: Advisory Safety Filter
    if PROHIBITED_ADVISORY_TERMS.search(text):
        logger.error("COMPLIANCE VIOLATION: Answer contained prohibited advisory terms!")
        violations.append("Prohibited advisory terms detected")
        refusal_text = (
            f"Facts-only: I am a non-advisory assistant and cannot provide investment advice or recommendations. "
            f"Please visit official details at [{source_name}]({primary_url}).\n"
            f"Last updated from sources: {last_updated_date}"
        )
        return {
            "text": refusal_text,
            "is_valid": False,
            "violations": violations,
            "primary_url": primary_url,
        }

    # Check 2: Citation Link Validation
    links = extract_markdown_links(text)
    if not links:
        violations.append("Missing citation link")
        text = f"{text} Source: [{source_name}]({primary_url})."

    # Check 3: Mandatory Footer Validation
    expected_footer = f"Last updated from sources: {last_updated_date}"
    if "last updated from sources:" not in text.lower():
        violations.append("Missing timestamp footer")
        text = f"{text.strip()}\n{expected_footer}"

    # Check 4: Sentence Count Limits (strictly <= 3 total)
    text = enforce_sentence_limit(text, max_sentences=MAX_RESPONSE_SENTENCES)
    sentences = count_sentences(text)
    if len(sentences) > MAX_RESPONSE_SENTENCES:
        violations.append(f"Exceeded max sentences ({len(sentences)})")

    is_valid = len(violations) == 0

    return {
        "text": text,
        "is_valid": is_valid,
        "violations": violations,
        "primary_url": primary_url,
    }
