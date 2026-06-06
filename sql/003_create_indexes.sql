-- Speeds dashboard and pipeline queries that sort or filter articles by publication date.
CREATE INDEX IF NOT EXISTS idx_articles_published
    ON raw.articles (published_at DESC);

-- Speeds sentiment distribution queries and dashboard sentiment filters.
CREATE INDEX IF NOT EXISTS idx_articles_sentiment
    ON raw.articles (sentiment_label);

-- Speeds array containment queries for theme filtering and theme co-occurrence analysis.
CREATE INDEX IF NOT EXISTS idx_articles_themes
    ON raw.articles USING GIN (themes);

-- Speeds NLP batch selection for articles that still need enrichment.
CREATE INDEX IF NOT EXISTS idx_articles_enriched
    ON raw.articles (enriched_at)
    WHERE enriched_at IS NULL;

-- Speeds author-level aggregation and author profile dashboard queries.
CREATE INDEX IF NOT EXISTS idx_articles_author
    ON raw.articles (author);

-- Speeds topic distribution queries and topic explorer filters.
CREATE INDEX IF NOT EXISTS idx_articles_topic
    ON raw.articles (topic_id);
