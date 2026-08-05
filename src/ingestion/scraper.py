"""Scraper module for fetching web content from the 20 designated public URLs."""

import hashlib
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any

import httpx

from src.config import CORPUS_REGISTRY, RAW_DATA_DIR

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Default HTTP headers to simulate standard web browser request
HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Sec-Ch-Ua": '"Chromium";v="122", "Not(A:Brand";v="24"',
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": '"Windows"',
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
}


def compute_content_hash(content: str) -> str:
    """Compute MD5 hash of raw text or HTML content for change detection."""
    return hashlib.md5(content.encode("utf-8")).hexdigest()


def fetch_url_playwright(url: str) -> Optional[Dict[str, Any]]:
    """Fallback fetcher using Playwright headless browser for pages blocking static HTTP GET requests."""
    logger.info(f"Attempting Playwright fallback fetch for: {url}")
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(user_agent=HTTP_HEADERS["User-Agent"])
            page = context.new_page()
            response = page.goto(url, wait_until="networkidle", timeout=30000)
            status_code = response.status if response else 200
            raw_html = page.content()
            browser.close()

            if raw_html and len(raw_html.strip()) > 100:
                c_hash = compute_content_hash(raw_html)
                fetched_at = datetime.now(timezone.utc).isoformat()
                url_slug = hashlib.md5(url.encode()).hexdigest()[:12]
                raw_file_path = RAW_DATA_DIR / f"{url_slug}.html"
                with open(raw_file_path, "w", encoding="utf-8") as f:
                    f.write(raw_html)

                return {
                    "url": url,
                    "raw_html": raw_html,
                    "content_hash": c_hash,
                    "fetched_at": fetched_at,
                    "status_code": status_code,
                    "file_path": str(raw_file_path),
                }
    except Exception as e:
        logger.warning(f"Playwright fallback failed for {url}: {e}")
    return None


def fetch_url(url: str, timeout: float = 15.0) -> Optional[Dict[str, Any]]:
    """
    Fetch raw HTML from a given URL via HTTP GET with Playwright fallback.
    """
    logger.info(f"Fetching URL: {url}")
    try:
        with httpx.Client(headers=HTTP_HEADERS, follow_redirects=True, timeout=timeout) as client:
            response = client.get(url)
            if response.status_code == 200 and len(response.text.strip()) > 100:
                raw_html = response.text
                c_hash = compute_content_hash(raw_html)
                fetched_at = datetime.now(timezone.utc).isoformat()
                
                url_slug = hashlib.md5(url.encode()).hexdigest()[:12]
                raw_file_path = RAW_DATA_DIR / f"{url_slug}.html"
                with open(raw_file_path, "w", encoding="utf-8") as f:
                    f.write(raw_html)
                    
                return {
                    "url": url,
                    "raw_html": raw_html,
                    "content_hash": c_hash,
                    "fetched_at": fetched_at,
                    "status_code": response.status_code,
                    "file_path": str(raw_file_path),
                }
            else:
                logger.warning(f"httpx GET {url} returned status {response.status_code}. Trying Playwright...")
    except Exception as e:
        logger.warning(f"httpx fetch error for {url}: {e}. Trying Playwright...")

    # Fallback to Playwright
    return fetch_url_playwright(url)


def fetch_all_corpus(corpus_registry: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """
    Fetch all URLs defined in the corpus registry.
    Returns list of successfully fetched web document dictionaries.
    """
    registry = corpus_registry or CORPUS_REGISTRY
    results = []
    
    logger.info(f"Starting batch fetch for {len(registry)} designated public URLs.")
    for entry in registry:
        url = entry["url"]
        fetch_res = fetch_url(url)
        if fetch_res:
            merged_entry = {**entry, **fetch_res}
            results.append(merged_entry)
        else:
            logger.warning(f"Skipping un-fetched URL: {url}")
            
    logger.info(f"Batch fetch complete. Successfully fetched {len(results)}/{len(registry)} URLs.")
    return results
