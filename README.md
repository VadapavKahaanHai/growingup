# Growing Up Narratives

An NLP and data engineering project analyzing how public essays describe growing
up, adulthood, identity, and life transitions.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15.4-336791)
![Airflow](https://img.shields.io/badge/Apache%20Airflow-3.2.2-017CEE)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![Streamlit](https://img.shields.io/badge/Streamlit-1.58.0-FF4B4B)

## What This Project Does

Growing Up Narratives collects public RSS article metadata and excerpts from
curated long-form writing sources. It cleans and deduplicates those records,
stores them in PostgreSQL, and enriches them with local NLP analysis. The
dashboard lets users explore recurring themes, sentiment, topic clusters, keyword
trends, and article-level examples. The project is designed as a practical
portfolio system rather than a research paper.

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
| public sources   |      | feedparser       |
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
|   `-- 004_create_views.sql
`-- tests/
    |-- test_rss_fetcher.py
    |-- test_sentiment.py
    |-- test_text_cleaner.py
    `-- test_topic_model.py
```

## Data Sources and Ethics

The project uses public RSS feeds only. It stores article metadata and short
excerpts capped at 800 characters, not full article text. The ingestion layer
checks robots.txt, uses a descriptive user agent, and applies a delay between
requests to reduce source load.

## NLP Methodology

VADER provides sentiment labels and compound scores for essay-style text.
TF-IDF extracts article-level keywords from each batch, with RAKE as a fallback
for short texts. Rule-based theme classification provides interpretable tags,
and scikit-learn LDA assigns articles to eight human-labeled topic clusters.

## Dashboard Screenshots

Screenshots coming soon.

## Portfolio Note

This project demonstrates practical data engineering, SQL schema design,
containerized orchestration, local NLP analysis, testing, and interactive
analytics dashboard development in one end-to-end system.
