ALTER TABLE raw.articles
    ADD COLUMN IF NOT EXISTS full_text TEXT;
