"""Daily Ingestion Scheduler module running daily at 9:15 AM IST."""

import json
import logging
import os
from datetime import datetime, timezone
from typing import Dict, List, Any

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from src.config import (
    SCHEDULER_CRON_HOUR,
    SCHEDULER_CRON_MINUTE,
    SCHEDULER_TIMEZONE,
    PROCESSED_DATA_DIR,
)
from src.ingestion.scraper import fetch_all_corpus
from src.ingestion.sanitizer import sanitize_document
from src.ingestion.chunker import chunk_document, DocumentChunk

logger = logging.getLogger(__name__)


def run_ingestion_pipeline() -> List[DocumentChunk]:
    """
    Execute end-to-end ingestion pipeline:
    1. Fetch raw HTML for 20 designated public URLs
    2. Sanitize HTML DOM to Markdown
    3. Perform structure-aware chunking & metadata tagging
    4. Save processed chunks to disk
    """
    logger.info("Starting Daily Ingestion Pipeline Execution...")
    start_time = datetime.now(timezone.utc)

    # Step 1: Fetch
    fetched_docs = fetch_all_corpus()
    logger.info(f"Step 1 Complete: Fetched {len(fetched_docs)} documents.")

    all_chunks: List[DocumentChunk] = []

    # Step 2 & 3: Sanitize & Chunk
    for doc in fetched_docs:
        sanitized_doc = sanitize_document(doc)
        chunks = chunk_document(sanitized_doc)
        all_chunks.extend(chunks)

    # Step 4: Persist processed chunks to JSON file
    output_payload = [
        {
            "text": chunk.text,
            "metadata": chunk.metadata.model_dump(),
        }
        for chunk in all_chunks
    ]

    processed_file = PROCESSED_DATA_DIR / "latest_chunks.json"
    with open(processed_file, "w", encoding="utf-8") as f:
        json.dump(output_payload, f, indent=2)

    end_time = datetime.now(timezone.utc)
    duration = (end_time - start_time).total_seconds()
    logger.info(
        f"Ingestion Pipeline Run Complete. "
        f"Processed {len(all_chunks)} total chunks across {len(fetched_docs)} URLs in {duration:.2f} seconds."
    )

    return all_chunks


def setup_daily_scheduler() -> BackgroundScheduler:
    """
    Configure and return an APScheduler BackgroundScheduler instance
    scheduled for daily execution at 9:15 AM IST (09:15).
    """
    scheduler = BackgroundScheduler(timezone=SCHEDULER_TIMEZONE)
    trigger = CronTrigger(
        hour=SCHEDULER_CRON_HOUR,
        minute=SCHEDULER_CRON_MINUTE,
        timezone=SCHEDULER_TIMEZONE,
    )

    scheduler.add_job(
        run_ingestion_pipeline,
        trigger=trigger,
        id="daily_915am_ingestion_job",
        name="Daily 9:15 AM Mutual Fund Corpus Ingestion Job",
        replace_existing=True,
    )

    logger.info(
        f"Daily Ingestion Scheduler configured to run daily at "
        f"{SCHEDULER_CRON_HOUR:02d}:{SCHEDULER_CRON_MINUTE:02d} ({SCHEDULER_TIMEZONE})."
    )
    return scheduler


if __name__ == "__main__":
    # Test manual run if executed directly
    logger.info("Executing manual test run of Ingestion Pipeline...")
    chunks = run_ingestion_pipeline()
    print(f"Manual Run Success: {len(chunks)} chunks created.")
