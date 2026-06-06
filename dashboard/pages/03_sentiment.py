"""Sentiment analysis page for mood distribution and examples."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.charts import sentiment_area_chart
from dashboard.components.filters import render_sidebar_filters
from dashboard.components.queries import (
    get_articles,
    get_sentiment_by_theme,
    get_sentiment_distribution,
    get_sentiment_monthly,
)

st.set_page_config(page_title="Sentiment", layout="wide")
st.title("Sentiment")

filters = render_sidebar_filters()


def _safe_dataframe(loader, *args, **kwargs) -> pd.DataFrame:
    """Run a dataframe loader without crashing the page."""
    try:
        return loader(*args, **kwargs)
    except Exception as exc:
        st.error(f"Data query failed: {exc}")
        return pd.DataFrame()


distribution = _safe_dataframe(
    get_sentiment_distribution,
    filters["date_from"],
    filters["date_to"],
)
monthly = _safe_dataframe(
    get_sentiment_monthly,
    filters["date_from"],
    filters["date_to"],
)
by_theme = _safe_dataframe(
    get_sentiment_by_theme,
    filters["date_from"],
    filters["date_to"],
)

left_column, right_column = st.columns([1, 2])
if distribution.empty:
    left_column.info("No sentiment distribution data is available.")
else:
    donut = px.pie(
        distribution,
        names="sentiment_label",
        values="count",
        hole=0.55,
        title="Sentiment Distribution",
    )
    donut.add_annotation(
        text="Shows the share of articles assigned to each sentiment label.",
        x=0,
        y=-0.18,
        xref="paper",
        yref="paper",
        showarrow=False,
        align="left",
    )
    donut.update_layout(margin={"b": 80})
    left_column.plotly_chart(donut, use_container_width=True)

right_column.plotly_chart(sentiment_area_chart(monthly), use_container_width=True)

st.subheader("Sentiment by Theme")
if by_theme.empty:
    st.info("No theme-level sentiment data is available.")
else:
    grouped = px.bar(
        by_theme,
        x="theme",
        y="count",
        color="sentiment_label",
        barmode="group",
        title="Sentiment by Theme",
        labels={"theme": "Theme", "count": "Articles", "sentiment_label": "Sentiment"},
    )
    grouped.add_annotation(
        text="Compares sentiment labels across detected themes.",
        x=0,
        y=-0.24,
        xref="paper",
        yref="paper",
        showarrow=False,
        align="left",
    )
    grouped.update_layout(margin={"b": 90})
    st.plotly_chart(grouped, use_container_width=True)

articles = _safe_dataframe(
    get_articles,
    filters["date_from"],
    filters["date_to"],
    filters["themes"],
    filters["sentiment"],
    filters["life_stage"],
    500,
)

st.subheader("Sample Excerpts")
if articles.empty:
    st.info("No sentiment examples are available.")
else:
    labels = filters["sentiment"] or ["positive", "negative", "neutral", "mixed"]
    for label in labels:
        samples = articles[articles["sentiment_label"] == label].head(5)
        if samples.empty:
            continue
        st.markdown(f"**{label.title()}**")
        st.dataframe(
            samples[["title", "publication_name", "excerpt", "post_url"]],
            use_container_width=True,
            column_config={"post_url": st.column_config.LinkColumn("URL")},
            hide_index=True,
        )
