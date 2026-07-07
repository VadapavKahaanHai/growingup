# Growing Up Narratives

An NLP and data engineering project analyzing how public essays describe growing
up, adulthood, identity, and life transitions.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15.4-336791)
![Airflow](https://img.shields.io/badge/Apache%20Airflow-3.2.2-017CEE)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![Streamlit](https://img.shields.io/badge/Streamlit-1.58.0-FF4B4B)

## What This Project Does

Growing Up Narratives collects public RSS article metadata from curated
long-form writing sources, fetches public article bodies when allowed, and
stores the cleaned full text privately in PostgreSQL for local NLP analysis. It
also keeps a short excerpt for dashboard previews. The dashboard lets users
explore recurring themes, sentiment, topic clusters, keyword trends, and
article-level examples. The project is designed as a practical portfolio system
rather than a research paper.

## Architecture Overview

```text
+------------------+
| Apache Airflow   |
| daily schedules  |
+--------+---------+
         |
         v
+------------------+      +------------------+
| RSS feeds        | ---> | Ingestion Layer  |
| public sources   |      | feedparser +     |
|                  |      | article scraping |
+------------------+      +--------+---------+
                                   |
                                   v
                          +------------------+
                          | raw.articles     |
                          | PostgreSQL       |
                          +--------+---------+
                                   |
                                   v
                          +------------------+
                          | NLP Enrichment   |
                          | spaCy, VADER,    |
                          | TF-IDF, LDA      |
                          +--------+---------+
                                   |
                                   v
                          +------------------+
                          | analytics views  |
                          | PostgreSQL       |
                          +--------+---------+
                                   |
                                   v
                          +------------------+
                          | Streamlit        |
                          | Plotly dashboard |
                          +------------------+
```

## Getting Started

```bash
cp .env.example .env
docker-compose build
make airflow-init
docker-compose up -d
```

Run the standalone pipelines locally after installing dependencies:

```bash
python -m pip install -r requirements.txt
python pipeline/run_ingestion.py
python pipeline/run_nlp.py
streamlit run dashboard/app.py
```

The project uses one shared `requirements.txt`. Airflow 3.2.2 requires
`cachetools>=6`, so Streamlit is pinned to a compatible newer release. spaCy is
kept on the 3.8.x line so its Typer dependency is compatible with Airflow's
FastAPI tooling.

## Pipeline Execution

The Airflow DAGs are intentionally separated by time gaps so each stage has time
to finish before the next stage reads its output.

| DAG | Schedule | Purpose |
|---|---|---|
| `growing_up_ingestion_daily` | `@daily` | Fetch RSS entries, scrape article body text when allowed, clean records, and upsert rows into `raw.articles`. |
| `growing_up_nlp_enrichment` | `0 2 * * *` | Read unenriched rows from `raw.articles`, run local NLP enrichment, and write sentiment, themes, keywords, topics, life-stage signals, and index scores back to the table. |
| `growing_up_analytics_refresh` | `0 3 * * *` | Re-query analytics views, validate that dashboard-facing views contain rows, and log row counts. |

In the default Airflow configuration, these cron schedules are interpreted in
Airflow's configured timezone, normally UTC unless changed in Airflow settings.
That means the NLP DAG starts about two hours after the daily ingestion schedule,
and the analytics validation DAG starts about one hour after NLP.

The full process works like this:

1. Airflow starts the ingestion DAG on its daily schedule.
2. The ingestion task reads feed definitions from `ingestion/feed_registry.py`.
3. For each active feed, it checks `robots.txt`, fetches RSS XML, extracts article metadata, and fetches the article page when allowed.
4. `ingestion/article_scraper.py` removes page chrome and media elements, then extracts plain article body text only.
5. `ingestion/text_cleaner.py` normalizes text, validates required fields, computes the URL hash, keeps `full_text` for NLP, and keeps `excerpt` as a short dashboard preview.
6. `ingestion/db_loader.py` upserts cleaned records into `raw.articles` using `url_hash` for deduplication and writes rejected-record details to `raw.validation_errors`.
7. The NLP DAG later selects rows where `enriched_at IS NULL`.
8. `pipeline/run_nlp.py` combines the title with `full_text` first, falling back to `excerpt` only if full text is unavailable.
9. Local NLP modules compute sentiment, keywords, themes, topic labels, life-stage signals, and the growing-up index.
10. The NLP DAG writes enrichment fields back to `raw.articles` and sets `enriched_at`.
11. The analytics DAG validates the SQL views in `analytics.*`.
12. The Streamlit dashboard reads from `raw.articles` and analytics views, but it does not expose the private `full_text` column.

## Project Structure

```text
.
|-- dags/
|   |-- analytics_refresh_dag.py
|   |-- ingestion_dag.py
|   `-- nlp_dag.py
|-- dashboard/
|   |-- app.py
|   |-- components/
|   `-- pages/
|-- docs/
|   |-- architecture.md
|   |-- dashboard_guide.md
|   `-- data_dictionary.md
|-- ingestion/
|   |-- article_scraper.py
|   |-- db.py
|   |-- db_loader.py
|   |-- feed_registry.py
|   |-- rss_fetcher.py
|   `-- text_cleaner.py
|-- nlp/
|   |-- growing_up_index.py
|   |-- keyword_extractor.py
|   |-- preprocessor.py
|   |-- sentiment.py
|   |-- theme_classifier.py
|   `-- topic_model.py
|-- pipeline/
|   |-- run_ingestion.py
|   `-- run_nlp.py
|-- requirements.txt
|-- sql/
|   |-- 000_create_airflow_database.sql
|   |-- 001_create_schemas.sql
|   |-- 002_create_tables.sql
|   |-- 003_create_indexes.sql
|   |-- 004_create_views.sql
|   |-- 005_add_article_full_text.sql
|   `-- 006_add_article_quality_constraints.sql
`-- tests/
    |-- test_rss_fetcher.py
    |-- test_sentiment.py
    |-- test_text_cleaner.py
    `-- test_topic_model.py
```

## Data Sources and Ethics

The project uses public RSS feeds and public article pages. It stores cleaned
full article text privately for local NLP enrichment, while dashboard queries
expose only metadata, enrichment outputs, source links, and short excerpts. The
ingestion layer checks robots.txt, uses a descriptive user agent, and applies a
delay between requests to reduce source load. Records that fail validation are
written to `raw.validation_errors` with field-level diagnostics for auditability.

## NLP Methodology

VADER provides sentiment labels and compound scores for essay-style text. The
NLP runner prefers stored full article text and falls back to excerpts only when
article-body extraction is unavailable. TF-IDF extracts article-level keywords
from each batch, with RAKE as a fallback for short texts. Rule-based theme
classification provides interpretable tags, and scikit-learn LDA assigns
articles to eight human-labeled topic clusters.

## Dashboard Screenshots

Screenshots coming soon.

## Portfolio Note

This project demonstrates practical data engineering, SQL schema design,
containerized orchestration, local NLP analysis, testing, and interactive
analytics dashboard development in one end-to-end system.
