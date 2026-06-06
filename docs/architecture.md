# Architecture

## System Overview

Growing Up Narratives is a layered data pipeline that collects public RSS article
metadata and excerpts, stores them in PostgreSQL, enriches them with local NLP
models, and exposes the resulting analytics in a read-only Streamlit dashboard.
The system is designed to be reproducible, append-only at the raw layer, and easy
to extend with additional sources or NLP modules.

## Data Flow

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

## Layers

### Ingestion

The ingestion layer reads a curated registry of Substack RSS feeds, checks
robots.txt, fetches feed XML with a descriptive user agent, extracts article
metadata, cleans excerpts, computes a stable URL hash, and writes valid records
to `raw.articles`.

### Storage

PostgreSQL stores raw article rows, validation errors, enrichment fields, and
dashboard-facing analytics views. The `raw` schema is the source of truth.
Rows are inserted with conflict handling and enriched in place by the NLP runner.

### NLP

The NLP layer is stateless and contains no database imports. It tokenizes text
with spaCy, scores sentiment with VADER, extracts keywords with TF-IDF or RAKE,
classifies rule-based themes, detects life-stage signals, infers LDA topics, and
computes the growing-up index.

### Analytics

The analytics schema contains views for monthly theme counts, monthly sentiment
distribution, and author profiles. Dashboard queries also derive co-occurrence,
keyword trends, topic summaries, and article tables from enriched raw rows.

### Dashboard

The Streamlit dashboard is read-only. Page files render UI only, while all
database queries live in `dashboard/components/queries.py` and all chart builders
live in `dashboard/components/charts.py`.

## Technology Decisions

- Python is used across ingestion, NLP, orchestration helpers, and dashboard code
  to keep the project cohesive.
- PostgreSQL stores structured pipeline data and supports array fields, indexes,
  views, and local analytics queries.
- Airflow schedules ingestion, NLP enrichment, and analytics validation tasks.
- spaCy provides deterministic tokenization and lemmatization without external
  APIs.
- VADER is used for fast local sentiment scoring on informal essay-style text.
- scikit-learn provides TF-IDF and LDA topic modeling with reproducible settings.
- Streamlit and Plotly provide a Python-native interactive dashboard.
- Docker Compose runs the database, Airflow, and Streamlit services locally.

## Adding a New Data Source

1. Review the source and confirm that RSS access is public and appropriate.
2. Add a new `FeedEntry` to `ingestion/feed_registry.py`.
3. Keep the feed URL in `https://<slug>.substack.com/feed` format when adding
   Substack publications.
4. Confirm the source writes about relevant themes and uses English language
   content unless a new language pipeline is added.
5. Run `python pipeline/run_ingestion.py` and inspect logs for robots.txt,
   HTTP, validation, and deduplication behavior.

## Adding a New NLP Module

1. Create a new file under `nlp/` with stateless functions.
2. Make the public function accept text or tokens and return a flat dictionary.
3. Add columns to `raw.articles` in a new numbered SQL migration.
4. Register the function in `pipeline/run_nlp.py`.
5. Add dashboard queries or charts only if the new fields are user-facing.
6. Add unit tests for normal, empty, and edge-case inputs.
7. Update `docs/data_dictionary.md` with the new columns.
