"""Standalone ingestion runner for fetching and loading RSS articles."""

from __future__ import annotations

import logging
import sys

from ingestion.db import get_connection
from ingestion.db_loader import upsert_articles
from ingestion.rss_fetcher import fetch_all_feeds
from pipeline.logging_config import configure_logging

logger = logging.getLogger(__name__)


def run_ingestion() -> tuple[int, int, int]:
    """Run the full ingestion workflow once.

    Returns:
        A tuple containing fetched, inserted, and skipped article counts.
    """
    logger.info("Starting ingestion pipeline.")
    articles = fetch_all_feeds()

    with get_connection() as conn:
        inserted_count, skipped_count = upsert_articles(articles, conn)

    logger.info(
        "Ingestion completed: fetched=%s inserted=%s skipped=%s.",
        len(articles),
        inserted_count,
        skipped_count,
    )
    return len(articles), inserted_count, skipped_count


def main() -> int:
    """Run ingestion from the command line.

    Returns:
        Process exit code: 0 on success, 1 on failure.
    """
    configure_logging()
    try:
        run_ingestion()
    except Exception:
        logger.exception("Ingestion pipeline failed.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
