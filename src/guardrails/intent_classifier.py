"""Intent Classifier module for routing queries to Factual RAG, Advisory Refusal, or Out-of-Corpus handlers."""

import logging
import re
from enum import Enum
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


class IntentCategory(str, Enum):
    FACTUAL_IN_SCOPE = "FACTUAL_IN_SCOPE"
    ADVISORY_COMPARATIVE = "ADVISORY_COMPARATIVE"
    OUT_OF_CORPUS = "OUT_OF_CORPUS"


# Advisory / Comparative / Speculative Query Patterns
ADVISORY_PATTERNS = re.compile(
    r"\b("
    r"should i (buy|invest|sell|redeem|switch)|"
    r"which (?:mutual\s+)?(?:fund|scheme) is (?:the\s+)?(better|best|good|recommended)|"
    r"(best|top) (?:mutual\s+)?(?:fund|scheme)|"
    r"recommend(ation)?|where (?:should|to) (?:i\s+)?(invest|put)|"
    r"compare (returns|performance)|which one yields more|"
    r"will (?:the\s+)?(?:nav|market|it|price).*?(go up|increase|rise|fall|drop)|"
    r"future returns|predicted nav|market outlook|high returns"
    r")\b",
    re.IGNORECASE,
)

# Factual Query Keywords & Terms
FACTUAL_PATTERNS = re.compile(
    r"\b("
    r"exit load|expense ratio|ter|minimum sip|min sip|lock-in|lock in|elss|"
    r"riskometer|benchmark|aum|fund manager|launch date|scheme category|"
    r"capital gains|tax statement|download statement|account statement|folio|"
    r"cut off time|stamp duty|gst|dividend|growth plan|direct plan"
    r")\b",
    re.IGNORECASE,
)

# Standalone NAV queries (without prediction / speculative framing)
NAV_FACTUAL_PATTERN = re.compile(r"\b(current nav|today'?s nav|nav of|latest nav|what is the nav)\b", re.IGNORECASE)

# Canonical Scheme Names mapping for auto-filtering
SCHEME_KEYWORDS = {
    "hdfc mid-cap": "HDFC Mid-Cap Opportunities Fund Direct Growth",
    "mid cap": "HDFC Mid-Cap Opportunities Fund Direct Growth",
    "hdfc flexi cap": "HDFC Flexi Cap Fund Direct Growth",
    "hdfc equity": "HDFC Flexi Cap Fund Direct Growth",
    "hdfc small cap": "HDFC Small Cap Fund Direct Growth",
    "small cap": "HDFC Small Cap Fund Direct Growth",
    "hdfc nifty 50": "HDFC Index Fund - NIFTY 50 Plan Direct Growth",
    "nifty 50": "HDFC Index Fund - NIFTY 50 Plan Direct Growth",
    "balanced advantage": "HDFC Balanced Advantage Fund Direct Growth",
    "hdfc baf": "HDFC Balanced Advantage Fund Direct Growth",
    "hdfc tax saver": "HDFC ELSS Tax Saver Direct Growth",
    "hdfc top 100": "HDFC Top 100 Fund Direct Growth",
}


def extract_scheme_mention(query: str) -> Optional[str]:
    """Extract mentioned scheme name from query for metadata filtering."""
    query_lower = query.lower()
    for keyword, scheme_name in SCHEME_KEYWORDS.items():
        if keyword in query_lower:
            return scheme_name
    return None


def classify_intent(query: str) -> IntentCategory:
    """
    Classify user query into IntentCategory:
    1. ADVISORY_COMPARATIVE: Direct investment advice, comparison, or prediction -> Refusal Engine
    2. FACTUAL_IN_SCOPE: Objective, verifiable mutual fund question -> Hybrid RAG Retrieval
    3. OUT_OF_CORPUS: General or non-mutual fund topic -> Out-of-Corpus Refusal
    """
    if not query or len(query.strip()) < 3:
        return IntentCategory.OUT_OF_CORPUS

    query_strip = query.strip()

    # Rule 1: Priority check for explicit advisory / comparative / speculative intent
    if ADVISORY_PATTERNS.search(query_strip):
        logger.info(f"Intent Classified: ADVISORY_COMPARATIVE for query '{query_strip}'")
        return IntentCategory.ADVISORY_COMPARATIVE

    # Rule 2: Check for explicit factual keywords (or factual NAV requests)
    if FACTUAL_PATTERNS.search(query_strip) or NAV_FACTUAL_PATTERN.search(query_strip):
        logger.info(f"Intent Classified: FACTUAL_IN_SCOPE for query '{query_strip}'")
        return IntentCategory.FACTUAL_IN_SCOPE

    # Rule 3: Check if a recognized scheme is mentioned with a question
    if extract_scheme_mention(query_strip):
        logger.info(f"Intent Classified: FACTUAL_IN_SCOPE (Scheme Mentioned) for query '{query_strip}'")
        return IntentCategory.FACTUAL_IN_SCOPE

    # Default fallback
    logger.info(f"Intent Classified: OUT_OF_CORPUS for query '{query_strip}'")
    return IntentCategory.OUT_OF_CORPUS
