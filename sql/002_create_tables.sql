-- Stores source article metadata and excerpts exactly as ingested, then receives NLP enrichment fields.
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
    tags                    TEXT[],

    -- NLP enrichment fields (null until enriched)
    sentiment_label         TEXT,
    sentiment_score         NUMERIC(4,3),
    top_keywords            TEXT[],
    themes                  TEXT[],
    topic_id                INTEGER,
    topic_label             TEXT,
    topic_confidence        NUMERIC(4,3),
    life_stage_signal       TEXT,
    growing_up_index_score  SMALLINT,

    -- enrichment metadata
    enriched_at             TIMESTAMPTZ,
    enrichment_version      TEXT,

    -- housekeeping
    created_at              TIMESTAMPTZ DEFAULT NOW(),
    updated_at              TIMESTAMPTZ DEFAULT NOW()
);

-- Records validation failures with enough context to diagnose rejected article fields.
CREATE TABLE IF NOT EXISTS raw.validation_errors (
    id              BIGSERIAL PRIMARY KEY,
    post_url        TEXT,
    field_name      TEXT NOT NULL,
    expected        TEXT,
    actual          TEXT,
    error_message   TEXT,
    logged_at       TIMESTAMPTZ DEFAULT NOW()
);
