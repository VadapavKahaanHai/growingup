"""Topic explorer page for LDA topic distribution and keywords."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.charts import topic_bubble_chart
from dashboard.components.filters import render_sidebar_filters
from dashboard.components.queries import (
    get_topic_distribution,
    get_topic_keywords,
    get_topic_monthly,
)

st.set_page_config(page_title="Topic Explorer", layout="wide")
st.title("Topic Explorer")

filters = render_sidebar_filters()


def _safe_dataframe(loader, *args, **kwargs) -> pd.DataFrame:
    """Run a dataframe loader without crashing the page."""
    try:
        return loader(*args, **kwargs)
    except Exception as exc:
        st.error(f"Data query failed: {exc}")
        return pd.DataFrame()


topic_distribution = _safe_dataframe(
    get_topic_distribution,
    filters["date_from"],
    filters["date_to"],
)
topic_keywords = _safe_dataframe(
    get_topic_keywords,
    filters["date_from"],
    filters["date_to"],
)
topic_monthly = _safe_dataframe(
    get_topic_monthly,
    filters["date_from"],
    filters["date_to"],
)

st.plotly_chart(topic_bubble_chart(topic_distribution), use_container_width=True)

st.subheader("Top Keywords by Topic")
if topic_keywords.empty:
    st.info("No topic keyword data is available.")
else:
    topics = topic_keywords["topic_label"].dropna().unique().tolist()
    columns = st.columns(2)
    for index, topic in enumerate(topics):
        top_keywords = topic_keywords[topic_keywords["topic_label"] == topic].head(10)
        figure = px.bar(
            top_keywords.sort_values("count", ascending=True),
            x="count",
            y="keyword",
            orientation="h",
            title=topic,
            labels={"count": "Mentions", "keyword": "Keyword"},
        )
        figure.add_annotation(
            text="Shows the most frequent extracted keywords for this topic.",
            x=0,
            y=-0.24,
            xref="paper",
            yref="paper",
            showarrow=False,
            align="left",
        )
        figure.update_layout(margin={"b": 90})
        columns[index % 2].plotly_chart(figure, use_container_width=True)

st.subheader("Topic Trend")
if topic_monthly.empty:
    st.info("No topic trend data is available.")
else:
    trend = px.line(
        topic_monthly,
        x="month",
        y="count",
        color="topic_label",
        markers=True,
        title="Topic Trend Over Time",
        labels={"month": "Month", "count": "Articles", "topic_label": "Topic"},
    )
    trend.add_annotation(
        text="Shows monthly article counts assigned to each topic.",
        x=0,
        y=-0.22,
        xref="paper",
        yref="paper",
        showarrow=False,
        align="left",
    )
    trend.update_layout(margin={"b": 80})
    st.plotly_chart(trend, use_container_width=True)
