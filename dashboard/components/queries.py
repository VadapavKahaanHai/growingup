"""Cached database queries for the Streamlit dashboard."""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import streamlit as st
from sqlalchemy import Date, Integer, Text, bindparam, text
from sqlalchemy.dialects.postgresql import ARRAY

from ingestion.db import get_engine


def _read_dataframe(query: Any, params: dict[str, Any] | None = None) -> pd.DataFrame:
    """Execute a SQL query and return the result as a DataFrame.

    Args:
        query: SQLAlchemy text query.
        params: Bound query parameters.

    Returns:
        Query result as a Pandas DataFrame.
    """
    with get_engine().connect() as conn:
        return pd.read_sql_query(query, conn, params=params or {})


def _date_params(
    date_from: date | None,
    date_to: date | None,
) -> dict[str, date | None]:
    """Build standard date filter parameters.

    Args:
        date_from: Inclusive lower date bound.
        date_to: Inclusive upper date bound.

    Returns:
        Parameter mapping for date filters.
    """
    return {"date_from": date_from, "date_to": date_to}


@st.cache_data(ttl=3600)
def get_overview_stats() -> pd.DataFrame:
    """Return corpus-level dashboard KPI values."""
    query = text(
        """
        SELECT
            COUNT(*) AS total_articles,
            COUNT(*) FILTER (WHERE enriched_at IS NOT NULL) AS enriched_count,
            COUNT(DISTINCT publication_name) AS publication_count,
            MIN(published_at) AS first_published_at,
            MAX(published_at) AS latest_published_at,
            AVG(growing_up_index_score) AS avg_index
        FROM raw.articles
        """
    )
    return _read_dataframe(query)


@st.cache_data(ttl=3600)
def get_theme_counts(date_from: date | None, date_to: date | None) -> pd.DataFrame:
    """Return article counts and average index by theme."""
    query = text(
        """
        SELECT
            theme,
            SUM(article_count)::INTEGER AS count,
            AVG(avg_index) AS avg_index
        FROM analytics.theme_counts_monthly
        WHERE (:date_from IS NULL OR month::date >= :date_from)
          AND (:date_to IS NULL OR month::date <= :date_to)
        GROUP BY theme
        ORDER BY count DESC
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
    )
    return _read_dataframe(query, _date_params(date_from, date_to))


@st.cache_data(ttl=3600)
def get_meaning_dimensions(
    date_from: date | None,
    date_to: date | None,
) -> pd.DataFrame:
    """Return theme-level signals for interpreting growing up."""
    query = text(
        """
        SELECT
            theme,
            COUNT(*)::INTEGER AS article_count,
            AVG(growing_up_index_score) AS avg_index,
            AVG(sentiment_score) AS avg_sentiment
        FROM raw.articles
        CROSS JOIN LATERAL UNNEST(themes) AS theme
        WHERE enriched_at IS NOT NULL
          AND (:date_from IS NULL OR published_at::date >= :date_from)
          AND (:date_to IS NULL OR published_at::date <= :date_to)
        GROUP BY theme
        ORDER BY article_count DESC, avg_index DESC NULLS LAST
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
    )
    return _read_dataframe(query, _date_params(date_from, date_to))


@st.cache_data(ttl=3600)
def get_keyword_frequencies(
    date_from: date | None,
    date_to: date | None,
    limit: int = 120,
) -> pd.DataFrame:
    """Return aggregate keyword frequencies for the meaning word cloud."""
    query = text(
        """
        SELECT
            keyword,
            COUNT(*)::INTEGER AS count
        FROM raw.articles
        CROSS JOIN LATERAL UNNEST(top_keywords) AS keyword
        WHERE enriched_at IS NOT NULL
          AND keyword IS NOT NULL
          AND LENGTH(TRIM(keyword)) > 1
          AND (:date_from IS NULL OR published_at::date >= :date_from)
          AND (:date_to IS NULL OR published_at::date <= :date_to)
        GROUP BY keyword
        ORDER BY count DESC, keyword
        LIMIT :limit
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
        bindparam("limit", type_=Integer()),
    )
    return _read_dataframe(
        query,
        {
            **_date_params(date_from, date_to),
            "limit": limit,
        },
    )


@st.cache_data(ttl=3600)
def get_life_stage_counts(
    date_from: date | None,
    date_to: date | None,
) -> pd.DataFrame:
    """Return life-stage signal distribution."""
    query = text(
        """
        SELECT
            COALESCE(life_stage_signal, 'unspecified') AS life_stage_signal,
            COUNT(*)::INTEGER AS count,
            AVG(growing_up_index_score) AS avg_index
        FROM raw.articles
        WHERE enriched_at IS NOT NULL
          AND (:date_from IS NULL OR published_at::date >= :date_from)
          AND (:date_to IS NULL OR published_at::date <= :date_to)
        GROUP BY COALESCE(life_stage_signal, 'unspecified')
        ORDER BY count DESC
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
    )
    return _read_dataframe(query, _date_params(date_from, date_to))


@st.cache_data(ttl=3600)
def get_sentiment_monthly(date_from: date | None, date_to: date | None) -> pd.DataFrame:
    """Return monthly sentiment counts."""
    query = text(
        """
        SELECT
            month,
            sentiment_label,
            SUM(count)::INTEGER AS count,
            AVG(avg_score) AS avg_score
        FROM analytics.sentiment_monthly
        WHERE (:date_from IS NULL OR month::date >= :date_from)
          AND (:date_to IS NULL OR month::date <= :date_to)
        GROUP BY month, sentiment_label
        ORDER BY month, sentiment_label
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
    )
    return _read_dataframe(query, _date_params(date_from, date_to))


@st.cache_data(ttl=3600)
def get_topic_distribution(
    date_from: date | None,
    date_to: date | None,
) -> pd.DataFrame:
    """Return topic counts for enriched articles."""
    query = text(
        """
        SELECT
            COALESCE(topic_label, 'unassigned') AS topic_label,
            COUNT(*)::INTEGER AS count,
            AVG(topic_confidence) AS avg_confidence
        FROM raw.articles
        WHERE enriched_at IS NOT NULL
          AND (:date_from IS NULL OR published_at::date >= :date_from)
          AND (:date_to IS NULL OR published_at::date <= :date_to)
        GROUP BY COALESCE(topic_label, 'unassigned')
        ORDER BY count DESC
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
    )
    return _read_dataframe(query, _date_params(date_from, date_to))


@st.cache_data(ttl=3600)
def get_articles(
    date_from: date | None,
    date_to: date | None,
    themes: list[str] | None,
    sentiment: list[str] | None,
    life_stage: list[str] | None,
    limit: int = 200,
) -> pd.DataFrame:
    """Return article rows filtered for dashboard tables."""
    query = text(
        """
        SELECT
            id,
            title,
            author,
            publication_name,
            post_url,
            published_at,
            excerpt,
            tags,
            sentiment_label,
            sentiment_score,
            top_keywords,
            themes,
            topic_label,
            topic_confidence,
            life_stage_signal,
            growing_up_index_score
        FROM raw.articles
        WHERE (:date_from IS NULL OR published_at::date >= :date_from)
          AND (:date_to IS NULL OR published_at::date <= :date_to)
          AND (:has_themes = FALSE OR themes && :themes)
          AND (:has_sentiment = FALSE OR sentiment_label = ANY(:sentiment))
          AND (:has_life_stage = FALSE OR life_stage_signal = ANY(:life_stage))
        ORDER BY published_at DESC NULLS LAST, id DESC
        LIMIT :limit
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
        bindparam("themes", type_=ARRAY(Text())),
        bindparam("sentiment", type_=ARRAY(Text())),
        bindparam("life_stage", type_=ARRAY(Text())),
        bindparam("limit", type_=Integer()),
    )
    params = {
        **_date_params(date_from, date_to),
        "themes": themes or [],
        "sentiment": sentiment or [],
        "life_stage": life_stage or [],
        "has_themes": bool(themes),
        "has_sentiment": bool(sentiment),
        "has_life_stage": bool(life_stage),
        "limit": limit,
    }
    return _read_dataframe(query, params)


@st.cache_data(ttl=3600)
def get_author_profiles(min_articles: int = 2) -> pd.DataFrame:
    """Return author-level aggregate metrics."""
    query = text(
        """
        SELECT
            author,
            publication_name,
            total_articles,
            all_themes,
            typical_sentiment,
            avg_index
        FROM analytics.author_profiles
        WHERE total_articles >= :min_articles
        ORDER BY total_articles DESC, avg_index DESC NULLS LAST
        """
    ).bindparams(bindparam("min_articles", type_=Integer()))
    return _read_dataframe(query, {"min_articles": min_articles})


@st.cache_data(ttl=3600)
def get_theme_cooccurrence() -> pd.DataFrame:
    """Return co-occurring theme pairs and counts."""
    query = text(
        """
        SELECT
            left_theme,
            right_theme,
            COUNT(*)::INTEGER AS cooccurrence_count
        FROM (
            SELECT
                article.id,
                left_theme.theme AS left_theme,
                right_theme.theme AS right_theme
            FROM raw.articles AS article
            CROSS JOIN LATERAL UNNEST(article.themes) AS left_theme(theme)
            CROSS JOIN LATERAL UNNEST(article.themes) AS right_theme(theme)
            WHERE article.enriched_at IS NOT NULL
              AND left_theme.theme < right_theme.theme
        ) AS theme_pairs
        GROUP BY left_theme, right_theme
        ORDER BY cooccurrence_count DESC
        """
    )
    return _read_dataframe(query)


@st.cache_data(ttl=3600)
def get_keyword_trends(date_from: date | None, date_to: date | None) -> pd.DataFrame:
    """Return monthly keyword frequencies."""
    query = text(
        """
        SELECT
            DATE_TRUNC('month', published_at) AS month,
            keyword,
            COUNT(*)::INTEGER AS count
        FROM raw.articles
        CROSS JOIN LATERAL UNNEST(top_keywords) AS keyword
        WHERE enriched_at IS NOT NULL
          AND (:date_from IS NULL OR published_at::date >= :date_from)
          AND (:date_to IS NULL OR published_at::date <= :date_to)
        GROUP BY month, keyword
        ORDER BY month, count DESC
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
    )
    return _read_dataframe(query, _date_params(date_from, date_to))


@st.cache_data(ttl=3600)
def get_index_monthly(date_from: date | None, date_to: date | None) -> pd.DataFrame:
    """Return monthly average growing-up index scores."""
    query = text(
        """
        SELECT
            DATE_TRUNC('month', published_at) AS month,
            AVG(growing_up_index_score) AS avg_index,
            COUNT(*)::INTEGER AS article_count
        FROM raw.articles
        WHERE enriched_at IS NOT NULL
          AND (:date_from IS NULL OR published_at::date >= :date_from)
          AND (:date_to IS NULL OR published_at::date <= :date_to)
        GROUP BY month
        ORDER BY month
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
    )
    return _read_dataframe(query, _date_params(date_from, date_to))


@st.cache_data(ttl=3600)
def get_theme_trends(date_from: date | None, date_to: date | None) -> pd.DataFrame:
    """Return monthly theme counts."""
    query = text(
        """
        SELECT
            month,
            theme,
            SUM(article_count)::INTEGER AS count,
            AVG(avg_index) AS avg_index
        FROM analytics.theme_counts_monthly
        WHERE (:date_from IS NULL OR month::date >= :date_from)
          AND (:date_to IS NULL OR month::date <= :date_to)
        GROUP BY month, theme
        ORDER BY month, theme
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
    )
    return _read_dataframe(query, _date_params(date_from, date_to))


@st.cache_data(ttl=3600)
def get_sentiment_distribution(
    date_from: date | None,
    date_to: date | None,
) -> pd.DataFrame:
    """Return sentiment label counts."""
    query = text(
        """
        SELECT
            sentiment_label,
            COUNT(*)::INTEGER AS count
        FROM raw.articles
        WHERE enriched_at IS NOT NULL
          AND sentiment_label IS NOT NULL
          AND (:date_from IS NULL OR published_at::date >= :date_from)
          AND (:date_to IS NULL OR published_at::date <= :date_to)
        GROUP BY sentiment_label
        ORDER BY count DESC
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
    )
    return _read_dataframe(query, _date_params(date_from, date_to))


@st.cache_data(ttl=3600)
def get_sentiment_by_theme(
    date_from: date | None,
    date_to: date | None,
) -> pd.DataFrame:
    """Return sentiment counts grouped by theme."""
    query = text(
        """
        SELECT
            theme,
            sentiment_label,
            COUNT(*)::INTEGER AS count
        FROM raw.articles
        CROSS JOIN LATERAL UNNEST(themes) AS theme
        WHERE enriched_at IS NOT NULL
          AND sentiment_label IS NOT NULL
          AND (:date_from IS NULL OR published_at::date >= :date_from)
          AND (:date_to IS NULL OR published_at::date <= :date_to)
        GROUP BY theme, sentiment_label
        ORDER BY theme, sentiment_label
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
    )
    return _read_dataframe(query, _date_params(date_from, date_to))


@st.cache_data(ttl=3600)
def get_topic_keywords(date_from: date | None, date_to: date | None) -> pd.DataFrame:
    """Return keyword frequencies grouped by topic."""
    query = text(
        """
        SELECT
            COALESCE(topic_label, 'unassigned') AS topic_label,
            keyword,
            COUNT(*)::INTEGER AS count
        FROM raw.articles
        CROSS JOIN LATERAL UNNEST(top_keywords) AS keyword
        WHERE enriched_at IS NOT NULL
          AND (:date_from IS NULL OR published_at::date >= :date_from)
          AND (:date_to IS NULL OR published_at::date <= :date_to)
        GROUP BY COALESCE(topic_label, 'unassigned'), keyword
        ORDER BY topic_label, count DESC
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
    )
    return _read_dataframe(query, _date_params(date_from, date_to))


@st.cache_data(ttl=3600)
def get_topic_monthly(date_from: date | None, date_to: date | None) -> pd.DataFrame:
    """Return monthly topic counts."""
    query = text(
        """
        SELECT
            DATE_TRUNC('month', published_at) AS month,
            COALESCE(topic_label, 'unassigned') AS topic_label,
            COUNT(*)::INTEGER AS count
        FROM raw.articles
        WHERE enriched_at IS NOT NULL
          AND (:date_from IS NULL OR published_at::date >= :date_from)
          AND (:date_to IS NULL OR published_at::date <= :date_to)
        GROUP BY month, COALESCE(topic_label, 'unassigned')
        ORDER BY month, topic_label
        """
    ).bindparams(
        bindparam("date_from", type_=Date()),
        bindparam("date_to", type_=Date()),
    )
    return _read_dataframe(query, _date_params(date_from, date_to))
