"""Airflow DAG for validating analytics views after enrichment."""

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

VIEW_COUNT_QUERIES = {
    "analytics.theme_counts_monthly": (
        "SELECT COUNT(*) FROM analytics.theme_counts_monthly"
    ),
    "analytics.sentiment_monthly": "SELECT COUNT(*) FROM analytics.sentiment_monthly",
    "analytics.author_profiles": "SELECT COUNT(*) FROM analytics.author_profiles",
}


def refresh_analytics_views_callable(**context: object) -> dict[str, int]:
    """Query regular analytics views to verify they are readable."""
    from sqlalchemy import text

    from ingestion.db import get_connection

    row_counts: dict[str, int] = {}
    with get_connection() as conn:
        for view_name, query in VIEW_COUNT_QUERIES.items():
            count = conn.execute(text(query)).scalar_one()
            row_counts[view_name] = int(count)

    context["ti"].xcom_push(key="view_counts", value=row_counts)
    logger.info("Analytics views refreshed by re-querying row counts: %s.", row_counts)
    return row_counts


def validate_view_counts_callable(**context: object) -> dict[str, int]:
    """Assert that each analytics view contains rows."""
    view_counts = context["ti"].xcom_pull(
        task_ids="refresh_analytics_views",
        key="view_counts",
    ) or {}

    empty_views = [name for name, count in view_counts.items() if int(count) <= 0]
    if empty_views:
        raise ValueError(f"Analytics views have no rows: {', '.join(empty_views)}")

    logger.info("Analytics view count validation passed: %s.", view_counts)
    return view_counts


def log_refresh_summary_callable(**context: object) -> None:
    """Log analytics view row counts."""
    view_counts = context["ti"].xcom_pull(
        task_ids="validate_view_counts",
    ) or {}
    logger.info("Analytics refresh summary: %s.", view_counts)


with DAG(
    dag_id="growing_up_analytics_refresh",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule="0 3 * * *",
    catchup=False,
    tags=["analytics", "views"],
    doc_md="""
    ### Analytics Refresh DAG
    Re-queries regular analytics views, validates that dashboard-facing views
    contain rows, and logs row counts for monitoring.
    """,
) as dag:
    refresh_analytics_views = PythonOperator(
        task_id="refresh_analytics_views",
        python_callable=refresh_analytics_views_callable,
    )

    validate_view_counts = PythonOperator(
        task_id="validate_view_counts",
        python_callable=validate_view_counts_callable,
    )

    log_refresh_summary = PythonOperator(
        task_id="log_refresh_summary",
        python_callable=log_refresh_summary_callable,
    )

    refresh_analytics_views >> validate_view_counts >> log_refresh_summary
