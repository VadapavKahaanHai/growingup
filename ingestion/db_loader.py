"""Database loading helpers for cleaned article records."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import TypeVar

from sqlalchemy import text
from sqlalchemy.engine import Connection

from ingestion.feed_registry import RawArticle, ValidationErrorRecord

logger = logging.getLogger(__name__)

BATCH_SIZE = 100
BatchItem = TypeVar("BatchItem")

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
        full_text,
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
        :full_text,
        :tags
    )
    ON CONFLICT (url_hash) DO UPDATE
    SET
        full_text = COALESCE(raw.articles.full_text, EXCLUDED.full_text),
        excerpt = CASE
            WHEN raw.articles.excerpt IS NULL OR LENGTH(raw.articles.excerpt) < 50
                THEN EXCLUDED.excerpt
            ELSE raw.articles.excerpt
        END,
        enriched_at = CASE
            WHEN raw.articles.full_text IS NULL AND EXCLUDED.full_text IS NOT NULL
                THEN NULL
            ELSE raw.articles.enriched_at
        END,
        updated_at = NOW()
    WHERE raw.articles.full_text IS NULL
       OR raw.articles.excerpt IS NULL
       OR LENGTH(raw.articles.excerpt) < 50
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
    items: Sequence[BatchItem],
    batch_size: int,
) -> list[Sequence[BatchItem]]:
    """Split a sequence into fixed-size batches.

    Args:
        items: Items to batch.
        batch_size: Maximum number of items in one batch.

    Returns:
        A list of item batches.
    """
    return [
        items[index : index + batch_size] for index in range(0, len(items), batch_size)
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


def log_validation_errors(
    validation_errors: list[ValidationErrorRecord],
    conn: Connection,
) -> int:
    """Insert validation errors into raw.validation_errors in batches.

    Args:
        validation_errors: Rejected record details from ingestion validation.
        conn: Active SQLAlchemy connection.

    Returns:
        Number of validation error rows inserted.
    """
    if not validation_errors:
        logger.info("No validation errors to log.")
        return 0

    inserted_count = 0
    for batch in _batched(validation_errors, BATCH_SIZE):
        rows = [
            {
                "post_url": error["post_url"],
                "field_name": error["field_name"],
                "expected": error["expected"],
                "actual": error["actual"],
                "error_message": (
                    f"Validation failed for field: {error['field_name']}"
                ),
            }
            for error in batch
        ]
        result = conn.execute(INSERT_VALIDATION_ERROR_SQL, rows)
        batch_inserted = (
            result.rowcount if result.rowcount and result.rowcount > 0 else 0
        )
        inserted_count += batch_inserted
        logger.info("Logged validation error batch: rows=%s.", batch_inserted)

    return inserted_count
