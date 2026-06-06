# Data Dictionary

## `raw.articles`

| Column | Type | Nullable | Description | Example | Populated by |
|---|---|---:|---|---|---|
| `id` | `BIGSERIAL` | No | Surrogate primary key. | `42` | Database |
| `url_hash` | `CHAR(16)` | No | Stable deduplication hash from normalized article URL. | `a1b2c3d4e5f67890` | Ingestion |
| `post_url` | `TEXT` | No | Canonical URL of the source article. | `https://example.substack.com/p/post` | Ingestion |
| `title` | `TEXT` | Yes | Cleaned article title. | `Growing Up at Work` | Ingestion |
| `author` | `TEXT` | Yes | Author name from the RSS feed when available. | `Jane Doe` | Ingestion |
| `publication_name` | `TEXT` | Yes | Source publication name from the feed registry. | `Culture Study` | Ingestion |
| `feed_url` | `TEXT` | Yes | RSS feed URL used to discover the article. | `https://example.substack.com/feed` | Ingestion |
| `published_at` | `TIMESTAMPTZ` | Yes | Parsed publication timestamp in UTC. | `2024-05-01 10:00:00+00` | Ingestion |
| `excerpt` | `TEXT` | Yes | Cleaned excerpt, capped at 800 characters. | `This essay reflects on...` | Ingestion |
| `tags` | `TEXT[]` | Yes | RSS categories or tags attached to the article. | `{career,essay}` | Ingestion |
| `sentiment_label` | `TEXT` | Yes | VADER sentiment category. | `positive` | NLP enrichment |
| `sentiment_score` | `NUMERIC(4,3)` | Yes | VADER compound sentiment score from -1 to 1. | `0.624` | NLP enrichment |
| `top_keywords` | `TEXT[]` | Yes | Top TF-IDF or RAKE keywords for the article. | `{adulting,career}` | NLP enrichment |
| `themes` | `TEXT[]` | Yes | Rule-based theme labels detected from tokens. | `{career,identity}` | NLP enrichment |
| `topic_id` | `INTEGER` | Yes | Numeric LDA topic assignment. | `3` | NLP enrichment |
| `topic_label` | `TEXT` | Yes | Human-readable topic label for `topic_id`. | `money_and_stress` | NLP enrichment |
| `topic_confidence` | `NUMERIC(4,3)` | Yes | LDA probability for the assigned topic. | `0.812` | NLP enrichment |
| `life_stage_signal` | `TEXT` | Yes | Detected life-stage language pattern. | `early_twenties` | NLP enrichment |
| `growing_up_index_score` | `SMALLINT` | Yes | Composite relevance score from 1 to 10. | `8` | NLP enrichment |
| `enriched_at` | `TIMESTAMPTZ` | Yes | Timestamp when NLP enrichment was written. | `2024-05-02 02:00:00+00` | NLP enrichment |
| `enrichment_version` | `TEXT` | Yes | Version label for the enrichment logic. | `1.0` | NLP enrichment |
| `created_at` | `TIMESTAMPTZ` | Yes | Row creation timestamp. | `2024-05-01 10:05:00+00` | Database |
| `updated_at` | `TIMESTAMPTZ` | Yes | Last update timestamp for enriched rows. | `2024-05-02 02:00:00+00` | Database / NLP enrichment |
