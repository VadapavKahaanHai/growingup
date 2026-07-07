"""Airflow DAG for daily RSS ingestion into raw.articles."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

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


def ingest_articles_callable(**context: object) -> dict[str, int]:
    """Fetch article pages and load cleaned article records into raw.articles."""
    from pipeline.run_ingestion import run_ingestion

    (
        fetched_count,
        inserted_count,
        skipped_count,
        validation_error_count,
    ) = run_ingestion()
    summary = {
        "fetched": fetched_count,
        "inserted": inserted_count,
        "skipped": skipped_count,
        "validation_errors": validation_error_count,
    }
    context["ti"].xcom_push(key="ingestion_summary", value=summary)
    return summary


def log_ingestion_summary_callable(**context: object) -> None:
    """Log final ingestion task counts."""
    ti = context["ti"]
    summary = ti.xcom_pull(task_ids="ingest_articles", key="ingestion_summary") or {}

    logger.info(
        "Ingestion summary: fetched=%s stored=%s skipped=%s validation_errors=%s.",
        summary.get("fetched", 0),
        summary.get("inserted", 0),
        summary.get("skipped", 0),
        summary.get("validation_errors", 0),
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
    Fetches articles from registered RSS feeds, scrapes public article bodies
    when allowed, cleans and validates records, and loads deduplicated rows into
    raw.articles for local NLP enrichment.
    """,
) as dag:
    ingest_articles = PythonOperator(
        task_id="ingest_articles",
        python_callable=ingest_articles_callable,
    )

    log_ingestion_summary = PythonOperator(
        task_id="log_ingestion_summary",
        python_callable=log_ingestion_summary_callable,
    )

    ingest_articles >> log_ingestion_summary
