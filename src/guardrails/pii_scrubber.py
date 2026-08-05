"""PII Scrubber module for redacting sensitive personal data from user queries."""

import logging
import re
from typing import Tuple, Dict

logger = logging.getLogger(__name__)

# Regular Expressions for Indian PII & Account Details
# Ordered by specificity so specific patterns (Phone, Folio) run before general digit sequences (Aadhaar)
PII_PATTERNS: Dict[str, Tuple[re.Pattern, str]] = {
    "PAN": (
        re.compile(r"\b[A-Za-z]{5}[0-9]{4}[A-Za-z]{1}\b"),
        "[REDACTED_PAN]",
    ),
    "FOLIO_ACCOUNT": (
        re.compile(
            r"\b(?:folio|account|acc|acct)\s*[:#\.\-]?\s*\d{6,16}\b",
            re.IGNORECASE,
        ),
        "[REDACTED_FOLIO]",
    ),
    "PHONE": (
        re.compile(r"\b(?:\+91|91)?[\s\-]?\d{10}\b"),
        "[REDACTED_PHONE]",
    ),
    "AADHAAR": (
        re.compile(r"\b\d{4}\s\d{4}\s\d{4}\b"),
        "[REDACTED_AADHAAR]",
    ),
    "EMAIL": (
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        "[REDACTED_EMAIL]",
    ),
    "OTP": (
        re.compile(
            r"\b(?:otp|one time password)\s*[:#\.\-]?\s*\d{4,8}\b",
            re.IGNORECASE,
        ),
        "[REDACTED_OTP]",
    ),
}


def scrub_pii(text: str) -> Tuple[str, bool]:
    """
    Sanitize text input by scrubbing PII (PAN, Aadhaar, Folio #, Phone, Email, OTP).
    
    Returns:
        Tuple[str, bool]: (scrubbed_text, contains_pii)
    """
    if not text:
        return "", False

    sanitized_text = text
    contains_pii = False

    for pii_type, (pattern, replacement) in PII_PATTERNS.items():
        if pattern.search(sanitized_text):
            contains_pii = True
            logger.info(f"PII Detected and Redacted: {pii_type}")
            sanitized_text = pattern.sub(replacement, sanitized_text)

    return sanitized_text, contains_pii
