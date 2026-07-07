CREATE INDEX IF NOT EXISTS idx_articles_published
    ON raw.articles (published_at DESC);

CREATE INDEX IF NOT EXISTS idx_articles_sentiment
    ON raw.articles (sentiment_label);

CREATE INDEX IF NOT EXISTS idx_articles_themes
    ON raw.articles USING GIN (themes);

CREATE INDEX IF NOT EXISTS idx_articles_enriched
    ON raw.articles (enriched_at)
    WHERE enriched_at IS NULL;

CREATE INDEX IF NOT EXISTS idx_articles_author
    ON raw.articles (author);

CREATE INDEX IF NOT EXISTS idx_articles_topic
    ON raw.articles (topic_id);
