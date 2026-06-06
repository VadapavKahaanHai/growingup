"""Database loading helpers for cleaned article records."""

from __future__ import annotations

import logging
from collections.abc import Sequence

from sqlalchemy import text
from sqlalchemy.engine import Connection

from ingestion.feed_registry import RawArticle

logger = logging.getLogger(__name__)

BATCH_SIZE = 100

INSERT_ARTICLE_SQL = text(
    """
    INSERT INTO raw.articles (
        post_url,
        url_hash,
        title,
        author,
        publication_name,
        feed_url,
        published_at,
        excerpt,
        tags
    )
    VALUES (
        :post_url,
        :url_hash,
        :title,
        :author,
        :publication_name,
        :feed_url,
        :published_at,
        :excerpt,
        :tags
    )
    ON CONFLICT (url_hash) DO NOTHING
    """
)

INSERT_VALIDATION_ERROR_SQL = text(
    """
    INSERT INTO raw.validation_errors (
        post_url,
        field_name,
        expected,
        actual,
        error_message
    )
    VALUES (
        :post_url,
        :field_name,
        :expected,
        :actual,
        :error_message
    )
    """
)


def _batched(
    items: Sequence[RawArticle],
    batch_size: int,
) -> list[Sequence[RawArticle]]:
    """Split a sequence into fixed-size batches.

    Args:
        items: Items to batch.
        batch_size: Maximum number of items in one batch.

    Returns:
        A list of item batches.
    """
    return [
        items[index : index + batch_size]
        for index in range(0, len(items), batch_size)
    ]


def upsert_articles(articles: list[RawArticle], conn: Connection) -> tuple[int, int]:
    """Bulk upsert cleaned articles into raw.articles.

    Args:
        articles: Cleaned article records.
        conn: Active SQLAlchemy connection.

    Returns:
        A tuple of inserted and skipped row counts.
    """
    if not articles:
        logger.info("No articles provided for upsert.")
        return 0, 0

    inserted_count = 0
    attempted_count = 0

    for batch in _batched(articles, BATCH_SIZE):
        attempted_count += len(batch)
        result = conn.execute(INSERT_ARTICLE_SQL, list(batch))
        batch_inserted = (
            result.rowcount if result.rowcount and result.rowcount > 0 else 0
        )
        inserted_count += batch_inserted
        logger.info(
            "Upserted article batch: attempted=%s inserted=%s skipped=%s.",
            len(batch),
            batch_inserted,
            len(batch) - batch_inserted,
        )

    skipped_count = attempted_count - inserted_count
    logger.info(
        "Completed article upsert: attempted=%s inserted=%s skipped=%s.",
        attempted_count,
        inserted_count,
        skipped_count,
    )
    return inserted_count, skipped_count


def log_validation_error(
    field: str,
    url: str,
    expected: str,
    actual: str,
    conn: Connection,
) -> None:
    """Insert one validation error into raw.validation_errors.

    Args:
        field: Name of the field that failed validation.
        url: Source article URL.
        expected: Description of the expected value.
        actual: Actual invalid value observed.
        conn: Active SQLAlchemy connection.
    """
    conn.execute(
        INSERT_VALIDATION_ERROR_SQL,
        {
            "post_url": url,
            "field_name": field,
            "expected": expected,
            "actual": actual,
            "error_message": f"Validation failed for field: {field}",
        },
    )
    logger.warning("Logged validation error for %s on field %s.", url, field)
