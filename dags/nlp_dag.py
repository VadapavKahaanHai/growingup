"""Airflow DAG for daily NLP enrichment of raw articles."""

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


def check_unenriched_count_callable(**context: object) -> int:
    """Count unenriched raw article rows."""
    from sqlalchemy import text

    from ingestion.db import get_connection

    with get_connection() as conn:
        count = conn.execute(
            text("SELECT COUNT(*) FROM raw.articles WHERE enriched_at IS NULL")
        ).scalar_one()

    context["ti"].xcom_push(key="unenriched_count", value=int(count))
    logger.info("Found %s unenriched articles.", count)
    return int(count)


def run_preprocessing_callable(**context: object) -> dict[str, int | str]:
    """Run the standalone NLP enrichment workflow for one batch."""
    from pipeline.run_nlp import ENRICHMENT_VERSION, run_nlp

    summary = run_nlp(batch_size=500, dry_run=False)
    summary["model_version"] = ENRICHMENT_VERSION
    context["ti"].xcom_push(key="nlp_summary", value=summary)
    return summary


def validate_enrichment_callable(**context: object) -> dict[str, int]:
    """Validate that recently enriched rows have required NLP fields."""
    from sqlalchemy import text

    from ingestion.db import get_connection

    nlp_summary = (
        context["ti"].xcom_pull(
            task_ids="run_preprocessing",
            key="nlp_summary",
        )
        or {}
    )
    updated_count = int(nlp_summary.get("updated", 0))

    with get_connection() as conn:
        invalid_count = conn.execute(
            text(
                """
                SELECT COUNT(*)
                FROM raw.articles
                WHERE enriched_at IS NOT NULL
                  AND enrichment_version = :version
                  AND (
                    sentiment_label IS NULL
                    OR themes IS NULL
                    OR array_length(themes, 1) IS NULL
                  )
                """
            ),
            {"version": nlp_summary.get("model_version", "1.0")},
        ).scalar_one()

    if updated_count > 0 and int(invalid_count) > 0:
        raise ValueError(f"Found {invalid_count} enriched rows missing NLP fields.")

    result = {"invalid_count": int(invalid_count)}
    context["ti"].xcom_push(key="validation_summary", value=result)
    logger.info("NLP validation completed: invalid_count=%s.", invalid_count)
    return result


def log_nlp_summary_callable(**context: object) -> None:
    """Log final NLP enrichment summary."""
    ti = context["ti"]
    unenriched_count = (
        ti.xcom_pull(
            task_ids="check_unenriched_count",
            key="unenriched_count",
        )
        or 0
    )
    nlp_summary = ti.xcom_pull(task_ids="run_preprocessing", key="nlp_summary") or {}
    validation_summary = (
        ti.xcom_pull(
            task_ids="validate_enrichment",
            key="validation_summary",
        )
        or {}
    )

    logger.info(
        "NLP summary: initial_unenriched=%s enriched=%s errors=%s "
        "invalid=%s model_version=%s.",
        unenriched_count,
        nlp_summary.get("updated", 0),
        nlp_summary.get("errors", 0),
        validation_summary.get("invalid_count", 0),
        nlp_summary.get("model_version", "unknown"),
    )


with DAG(
    dag_id="growing_up_nlp_enrichment",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule="0 2 * * *",
    catchup=False,
    tags=["nlp", "enrichment"],
    doc_md="""
    ### NLP Enrichment DAG
    Counts unenriched article rows, enriches a batch with local NLP models,
    validates required enrichment fields, and logs batch health.
    """,
) as dag:
    check_unenriched_count = PythonOperator(
        task_id="check_unenriched_count",
        python_callable=check_unenriched_count_callable,
    )

    run_preprocessing = PythonOperator(
        task_id="run_preprocessing",
        python_callable=run_preprocessing_callable,
    )

    validate_enrichment = PythonOperator(
        task_id="validate_enrichment",
        python_callable=validate_enrichment_callable,
    )

    log_nlp_summary = PythonOperator(
        task_id="log_nlp_summary",
        python_callable=log_nlp_summary_callable,
    )

    (
        check_unenriched_count
        >> run_preprocessing
        >> validate_enrichment
        >> log_nlp_summary
    )
