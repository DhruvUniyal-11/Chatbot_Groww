"""Refusal Engine module for generating polite, compliant refusal responses for non-factual queries."""

import logging
from typing import Dict, Any
from src.guardrails.intent_classifier import IntentCategory

logger = logging.getLogger(__name__)

AMFI_EDUCATIONAL_URL = "https://www.amfiindia.com/investor-corner"
SEBI_EDUCATIONAL_URL = "https://www.sebi.gov.in"

REFUSAL_TEMPLATES = {
    IntentCategory.ADVISORY_COMPARATIVE: (
        "Facts-only: I am a non-advisory assistant and cannot provide investment advice, scheme recommendations, or performance comparisons. "
        "For general investor education and guidance, please visit [AMFI Investor Corner](https://www.amfiindia.com/investor-corner). "
        "Last updated from sources: 2026-08-05"
    ),
    IntentCategory.OUT_OF_CORPUS: (
        "Facts-only: I do not have verified information on this specific topic in my designated mutual fund corpus. "
        "Please visit the official investor portal at [SEBI Investor Portal](https://www.sebi.gov.in) for regulatory guidelines. "
        "Last updated from sources: 2026-08-05"
    ),
}


def generate_refusal_response(intent: IntentCategory) -> Dict[str, Any]:
    """
    Generate a polite, compliant refusal response dictionary (strictly <= 3 sentences).
    
    Returns:
        Dict containing text, intent, is_refusal=True, and educational_url.
    """
    text = REFUSAL_TEMPLATES.get(
        intent,
        REFUSAL_TEMPLATES[IntentCategory.ADVISORY_COMPARATIVE]
    )

    educational_url = AMFI_EDUCATIONAL_URL if intent == IntentCategory.ADVISORY_COMPARATIVE else SEBI_EDUCATIONAL_URL

    logger.info(f"Generated Refusal Response for Intent: {intent}")
    return {
        "text": text,
        "intent": intent,
        "is_refusal": True,
        "educational_url": educational_url,
    }
