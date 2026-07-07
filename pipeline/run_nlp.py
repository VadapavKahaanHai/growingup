"""Standalone NLP enrichment runner for raw article records."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypedDict

from sqlalchemy import Text, bindparam, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.engine import Connection

from ingestion.db import get_connection
from nlp.growing_up_index import compute_index
from nlp.keyword_extractor import extract_rake_keywords, extract_tfidf_keywords
from nlp.preprocessor import load_spacy_model, preprocess
from nlp.sentiment import analyze_sentiment, load_vader
from nlp.theme_classifier import classify_themes, detect_life_stage
from nlp.topic_model import infer_topic, load_topic_model
from pipeline.logging_config import configure_logging

ENRICHMENT_VERSION = "2.0"
DEFAULT_BATCH_SIZE = 500
UPDATE_BATCH_SIZE = 50
TOPIC_LABELS_PATH = Path(__file__).resolve().parents[1] / "nlp" / "topic_labels.json"

logger = logging.getLogger(__name__)


class ArticleRow(TypedDict):
    """Raw article fields required for NLP enrichment."""

    id: int
    title: str
    excerpt: str
    full_text: str


class EnrichmentRow(TypedDict):
    """Database update fields produced by the NLP enrichment workflow."""

    id: int
    sentiment_label: str
    sentiment_score: float
    top_keywords: list[str]
    themes: list[str]
    topic_id: int | None
    topic_label: str | None
    topic_confidence: float | None
    life_stage_signal: str
    growing_up_index_score: int
    enrichment_version: str


class TopicResult(TypedDict):
    """Topic fields returned by optional topic inference."""

    topic_id: int | None
    topic_label: str | None
    topic_confidence: float | None


@dataclass(frozen=True)
class EnrichmentResources:
    """Loaded NLP resources reused across one enrichment batch."""

    nlp_model: Any
    vader: Any
    topic_model: tuple[Any, Any] | None
    topic_labels: dict[str, str]


SELECT_UNENRICHED_SQL = text(
    """
    SELECT id, title, excerpt, full_text
    FROM raw.articles
    WHERE enriched_at IS NULL
    ORDER BY published_at NULLS LAST, id
    LIMIT :batch_size
    """
)

UPDATE_ENRICHMENT_SQL = text(
    """
    UPDATE raw.articles
    SET
        sentiment_label = :sentiment_label,
        sentiment_score = :sentiment_score,
        top_keywords = :top_keywords,
        themes = :themes,
        topic_id = :topic_id,
        topic_label = :topic_label,
        topic_confidence = :topic_confidence,
        life_stage_signal = :life_stage_signal,
        growing_up_index_score = :growing_up_index_score,
        enriched_at = NOW(),
        enrichment_version = :enrichment_version,
        updated_at = NOW()
    WHERE id = :id
    """
).bindparams(
    bindparam("top_keywords", type_=ARRAY(Text())),
    bindparam("themes", type_=ARRAY(Text())),
)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments for NLP enrichment.

    Returns:
        Parsed argparse namespace.
    """
    parser = argparse.ArgumentParser(description="Run NLP enrichment.")
    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help="Maximum number of unenriched rows to process.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run NLP analysis without writing enrichment results to the database.",
    )
    return parser.parse_args()


def load_topic_labels() -> dict[str, str]:
    """Load human-readable topic labels from JSON.

    Returns:
        Mapping from topic ID string to topic label.
    """
    with TOPIC_LABELS_PATH.open("r", encoding="utf-8") as labels_file:
        return json.load(labels_file)


def fetch_unenriched_articles(conn: Connection, batch_size: int) -> list[ArticleRow]:
    """Fetch a batch of raw articles that still need NLP enrichment.

    Args:
        conn: Active SQLAlchemy connection.
        batch_size: Maximum number of rows to fetch.

    Returns:
        Article rows with id, title, and excerpt.
    """
    result = conn.execute(SELECT_UNENRICHED_SQL, {"batch_size": batch_size})
    return [
        ArticleRow(
            id=int(row.id),
            title=row.title or "",
            excerpt=row.excerpt or "",
            full_text=row.full_text or "",
        )
        for row in result
    ]


def _batch_updates(rows: list[EnrichmentRow]) -> list[list[EnrichmentRow]]:
    """Split enrichment rows into database update batches.

    Args:
        rows: Enrichment rows to update.

    Returns:
        Fixed-size update batches.
    """
    return [
        rows[index : index + UPDATE_BATCH_SIZE]
        for index in range(0, len(rows), UPDATE_BATCH_SIZE)
    ]


def update_enrichments(conn: Connection, rows: list[EnrichmentRow]) -> int:
    """Batch update raw articles with NLP enrichment fields.

    Args:
        conn: Active SQLAlchemy connection.
        rows: Enrichment rows to persist.

    Returns:
        Number of rows updated according to the database cursor.
    """
    updated_count = 0
    for batch in _batch_updates(rows):
        result = conn.execute(UPDATE_ENRICHMENT_SQL, batch)
        batch_updated = (
            result.rowcount if result.rowcount and result.rowcount > 0 else 0
        )
        updated_count += batch_updated
        logger.info("Updated NLP enrichment batch: rows=%s.", batch_updated)
    return updated_count


def _load_enrichment_resources() -> EnrichmentResources:
    """Load NLP models and labels needed for one enrichment batch."""
    model_name = os.environ.get("SPACY_MODEL", "en_core_web_sm")
    topic_model = load_topic_model()
    return EnrichmentResources(
        nlp_model=load_spacy_model(model_name),
        vader=load_vader(),
        topic_model=topic_model,
        topic_labels=load_topic_labels() if topic_model is not None else {},
    )


def _article_text(article: ArticleRow) -> str:
    """Combine article title and best available article text for NLP analysis."""
    body_text = article["full_text"] or article["excerpt"]
    return f"{article['title']} {body_text}".strip()


def _select_keywords(text: str, tfidf_keywords: list[str]) -> list[str]:
    """Use RAKE for very short text and TF-IDF for normal article text."""
    if len(text) < 100:
        return extract_rake_keywords(text)
    return tfidf_keywords


def _infer_topic_result(
    text: str,
    resources: EnrichmentResources,
) -> TopicResult:
    """Infer a topic when a persisted topic model is available."""
    if resources.topic_model is None:
        return {
            "topic_id": None,
            "topic_label": None,
            "topic_confidence": None,
        }

    vectorizer, lda = resources.topic_model
    return TopicResult(infer_topic(text, vectorizer, lda, resources.topic_labels))


def _build_enrichment_row(
    article: ArticleRow,
    text: str,
    tfidf_keywords: list[str],
    resources: EnrichmentResources,
) -> EnrichmentRow:
    """Build the database update row for one article."""
    tokens = preprocess(text, resources.nlp_model)
    sentiment = analyze_sentiment(text, resources.vader)
    themes = classify_themes(tokens)
    life_stage = detect_life_stage(text)
    top_keywords = _select_keywords(text, tfidf_keywords)
    topic_result = _infer_topic_result(text, resources)

    return EnrichmentRow(
        id=article["id"],
        sentiment_label=sentiment["sentiment_label"],
        sentiment_score=sentiment["sentiment_score"],
        top_keywords=top_keywords,
        themes=themes,
        topic_id=topic_result["topic_id"],
        topic_label=topic_result["topic_label"],
        topic_confidence=topic_result["topic_confidence"],
        life_stage_signal=life_stage,
        growing_up_index_score=compute_index(
            article["title"],
            tokens,
            themes,
            life_stage,
            top_keywords,
        ),
        enrichment_version=ENRICHMENT_VERSION,
    )


def enrich_articles(articles: list[ArticleRow]) -> tuple[list[EnrichmentRow], int]:
    """Run all NLP enrichment functions on article rows.

    Args:
        articles: Raw articles to enrich.

    Returns:
        A tuple containing enrichment rows and per-article error count.
    """
    if not articles:
        return [], 0

    resources = _load_enrichment_resources()
    texts = [_article_text(article) for article in articles]
    tfidf_keywords_by_doc = extract_tfidf_keywords(texts)

    enrichment_rows: list[EnrichmentRow] = []
    error_count = 0

    for index, article in enumerate(articles):
        try:
            enrichment_rows.append(
                _build_enrichment_row(
                    article,
                    texts[index],
                    tfidf_keywords_by_doc[index],
                    resources,
                )
            )
        except Exception:
            error_count += 1
            logger.exception("Failed NLP enrichment for article id=%s.", article["id"])

    return enrichment_rows, error_count


def run_nlp(
    batch_size: int = DEFAULT_BATCH_SIZE,
    dry_run: bool = False,
) -> dict[str, int]:
    """Run one NLP enrichment batch.

    Args:
        batch_size: Maximum number of unenriched rows to process.
        dry_run: If True, skip database updates.

    Returns:
        Summary counts for processed, updated, and errored rows.
    """
    logger.info("Starting NLP enrichment pipeline.")
    with get_connection() as conn:
        articles = fetch_unenriched_articles(conn, batch_size)

    enrichment_rows, error_count = enrich_articles(articles)

    updated_count = 0
    if dry_run:
        logger.info("Dry run enabled; skipping database update.")
    elif enrichment_rows:
        with get_connection() as conn:
            updated_count = update_enrichments(conn, enrichment_rows)

    summary = {
        "processed": len(articles),
        "updated": updated_count,
        "errors": error_count,
    }
    logger.info(
        "NLP enrichment completed: processed=%s updated=%s errors=%s.",
        summary["processed"],
        summary["updated"],
        summary["errors"],
    )
    return summary


def main() -> int:
    """Run NLP enrichment from the command line.

    Returns:
        Process exit code: 0 on success, 1 on failure.
    """
    configure_logging()
    args = parse_args()
    try:
        run_nlp(batch_size=args.batch_size, dry_run=args.dry_run)
    except Exception:
        logger.exception("NLP enrichment pipeline failed.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
