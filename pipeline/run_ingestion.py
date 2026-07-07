"""Standalone ingestion runner for fetching and loading RSS articles."""

from __future__ import annotations

import logging
import sys

from ingestion.db import get_connection
from ingestion.db_loader import log_validation_errors, upsert_articles
from ingestion.rss_fetcher import fetch_all_feeds_with_errors
from pipeline.logging_config import configure_logging

logger = logging.getLogger(__name__)


def run_ingestion() -> tuple[int, int, int, int]:
    """Run the full ingestion workflow once.

    Returns:
        A tuple containing fetched, inserted, skipped, and validation error counts.
    """
    logger.info("Starting ingestion pipeline.")
    articles, validation_errors = fetch_all_feeds_with_errors()

    with get_connection() as conn:
        inserted_count, skipped_count = upsert_articles(articles, conn)
        validation_error_count = log_validation_errors(validation_errors, conn)

    logger.info(
        "Ingestion completed: fetched=%s inserted=%s skipped=%s "
        "validation_errors=%s.",
        len(articles),
        inserted_count,
        skipped_count,
        validation_error_count,
    )
    return len(articles), inserted_count, skipped_count, validation_error_count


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
