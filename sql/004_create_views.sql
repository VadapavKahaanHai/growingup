CREATE OR REPLACE VIEW analytics.theme_counts_monthly AS
SELECT
    DATE_TRUNC('month', published_at)  AS month,
    UNNEST(themes)                     AS theme,
    COUNT(*)                           AS article_count,
    AVG(growing_up_index_score)        AS avg_index
FROM raw.articles
WHERE enriched_at IS NOT NULL
GROUP BY 1, 2;

CREATE OR REPLACE VIEW analytics.sentiment_monthly AS
SELECT
    DATE_TRUNC('month', published_at)  AS month,
    sentiment_label,
    COUNT(*)                           AS count,
    AVG(sentiment_score)               AS avg_score
FROM raw.articles
WHERE enriched_at IS NOT NULL
GROUP BY 1, 2;

CREATE OR REPLACE VIEW analytics.author_profiles AS
SELECT
    article_counts.author,
    article_counts.publication_name,
    article_counts.total_articles,
    theme_counts.all_themes,
    article_counts.typical_sentiment,
    article_counts.avg_index
FROM (
    SELECT
        author,
        publication_name,
        COUNT(*)                                       AS total_articles,
        MODE() WITHIN GROUP (ORDER BY sentiment_label) AS typical_sentiment,
        AVG(growing_up_index_score)                    AS avg_index
    FROM raw.articles
    WHERE enriched_at IS NOT NULL AND author IS NOT NULL
    GROUP BY 1, 2
) AS article_counts
LEFT JOIN (
    SELECT
        author,
        publication_name,
        ARRAY_AGG(DISTINCT theme ORDER BY theme) AS all_themes
    FROM raw.articles
    CROSS JOIN LATERAL UNNEST(themes) AS theme
    WHERE enriched_at IS NOT NULL AND author IS NOT NULL
    GROUP BY 1, 2
) AS theme_counts
    ON article_counts.author = theme_counts.author
    AND article_counts.publication_name = theme_counts.publication_name;
