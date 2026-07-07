CREATE TABLE IF NOT EXISTS raw.articles (
    id                      BIGSERIAL PRIMARY KEY,
    url_hash                CHAR(16) UNIQUE NOT NULL,
    post_url                TEXT NOT NULL,
    title                   TEXT,
    author                  TEXT,
    publication_name        TEXT,
    feed_url                TEXT,
    published_at            TIMESTAMPTZ,
    excerpt                 TEXT,
    full_text               TEXT,
    tags                    TEXT[],

    sentiment_label         TEXT,
    sentiment_score         NUMERIC(4,3),
    top_keywords            TEXT[],
    themes                  TEXT[],
    topic_id                INTEGER,
    topic_label             TEXT,
    topic_confidence        NUMERIC(4,3),
    life_stage_signal       TEXT,
    growing_up_index_score  SMALLINT,

    enriched_at             TIMESTAMPTZ,
    enrichment_version      TEXT,

    created_at              TIMESTAMPTZ DEFAULT NOW(),
    updated_at              TIMESTAMPTZ DEFAULT NOW(),

    CONSTRAINT articles_post_url_unique UNIQUE (post_url),
    CONSTRAINT articles_sentiment_label_check
        CHECK (
            sentiment_label IS NULL
            OR sentiment_label IN ('positive', 'negative', 'neutral', 'mixed')
        ),
    CONSTRAINT articles_growing_up_index_score_check
        CHECK (
            growing_up_index_score IS NULL
            OR growing_up_index_score BETWEEN 1 AND 10
        )
);

CREATE TABLE IF NOT EXISTS raw.validation_errors (
    id              BIGSERIAL PRIMARY KEY,
    post_url        TEXT,
    field_name      TEXT NOT NULL,
    expected        TEXT,
    actual          TEXT,
    error_message   TEXT,
    logged_at       TIMESTAMPTZ DEFAULT NOW()
);
