DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'articles_post_url_unique'
    ) THEN
        ALTER TABLE raw.articles
            ADD CONSTRAINT articles_post_url_unique UNIQUE (post_url);
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'articles_sentiment_label_check'
    ) THEN
        ALTER TABLE raw.articles
            ADD CONSTRAINT articles_sentiment_label_check
            CHECK (
                sentiment_label IS NULL
                OR sentiment_label IN ('positive', 'negative', 'neutral', 'mixed')
            );
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'articles_growing_up_index_score_check'
    ) THEN
        ALTER TABLE raw.articles
            ADD CONSTRAINT articles_growing_up_index_score_check
            CHECK (
                growing_up_index_score IS NULL
                OR growing_up_index_score BETWEEN 1 AND 10
            );
    END IF;
END $$;
