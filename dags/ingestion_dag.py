"""Airflow DAG for daily RSS ingestion into raw.articles."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging

from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import DAG

logger = logging.getLogger(__name__)

default_args = {
    "owner": "growing-up-pipeline",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
    "email_on_retry": False,
}


def _serialize_article(article: dict) -> dict:
    """Convert article fields into XCom-friendly values."""
    serialized = dict(article)
    published_at = serialized.get("published_at")
    if hasattr(published_at, "isoformat"):
        serialized["published_at"] = published_at.isoformat()
    return serialized


def fetch_all_feeds_callable(**context: object) -> list[dict]:
    """Fetch all registered feeds and push raw results to XCom."""
    from ingestion.rss_fetcher import fetch_all_feeds

    articles = [_serialize_article(article) for article in fetch_all_feeds()]
    context["ti"].xcom_push(key="fetched_count", value=len(articles))
    logger.info("Fetched %s articles from registered RSS feeds.", len(articles))
    return articles


def clean_and_validate_callable(**context: object) -> list[dict]:
    """Clean and validate fetched article records."""
    from ingestion.text_cleaner import clean_article

    ti = context["ti"]
    fetched_articles = ti.xcom_pull(task_ids="fetch_all_feeds") or []
    cleaned_articles = []

    for article in fetched_articles:
        cleaned = clean_article(article)
        if cleaned is not None:
            cleaned_articles.append(_serialize_article(cleaned))

    ti.xcom_push(key="cleaned_count", value=len(cleaned_articles))
    logger.info(
        "Cleaned and validated %s of %s fetched articles.",
        len(cleaned_articles),
        len(fetched_articles),
    )
    return cleaned_articles


def upsert_raw_articles_callable(**context: object) -> dict[str, int]:
    """Load cleaned article records into raw.articles."""
    from dateutil import parser

    from ingestion.db import get_connection
    from ingestion.db_loader import upsert_articles

    ti = context["ti"]
    cleaned_articles = ti.xcom_pull(task_ids="clean_and_validate") or []
    for article in cleaned_articles:
        published_at = article.get("published_at")
        if isinstance(published_at, str):
            article["published_at"] = parser.parse(published_at)

    with get_connection() as conn:
        inserted_count, skipped_count = upsert_articles(cleaned_articles, conn)

    summary = {"inserted": inserted_count, "skipped": skipped_count}
    ti.xcom_push(key="load_summary", value=summary)
    return summary


def log_ingestion_summary_callable(**context: object) -> None:
    """Log final ingestion task counts."""
    ti = context["ti"]
    fetched_count = ti.xcom_pull(task_ids="fetch_all_feeds", key="fetched_count") or 0
    cleaned_count = (
        ti.xcom_pull(task_ids="clean_and_validate", key="cleaned_count") or 0
    )
    load_summary = ti.xcom_pull(task_ids="upsert_raw_articles") or {}

    logger.info(
        "Ingestion summary: fetched=%s cleaned=%s inserted=%s skipped=%s.",
        fetched_count,
        cleaned_count,
        load_summary.get("inserted", 0),
        load_summary.get("skipped", 0),
    )


with DAG(
    dag_id="growing_up_ingestion_daily",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule="@daily",
    catchup=False,
    tags=["ingestion", "rss"],
    doc_md="""
    ### RSS Ingestion DAG
    Fetches articles from registered RSS feeds, cleans and validates records,
    and loads deduplicated excerpts into raw.articles.
    """,
) as dag:
    fetch_all_feeds = PythonOperator(
        task_id="fetch_all_feeds",
        python_callable=fetch_all_feeds_callable,
    )

    clean_and_validate = PythonOperator(
        task_id="clean_and_validate",
        python_callable=clean_and_validate_callable,
    )

    upsert_raw_articles = PythonOperator(
        task_id="upsert_raw_articles",
        python_callable=upsert_raw_articles_callable,
    )

    log_ingestion_summary = PythonOperator(
        task_id="log_ingestion_summary",
        python_callable=log_ingestion_summary_callable,
    )

    (
        fetch_all_feeds
        >> clean_and_validate
        >> upsert_raw_articles
        >> log_ingestion_summary
    )
