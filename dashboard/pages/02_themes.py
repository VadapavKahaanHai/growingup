"""Theme analysis page for counts, co-occurrence, and trends."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.charts import cooccurrence_heatmap, theme_bar_chart
from dashboard.components.filters import render_sidebar_filters
from dashboard.components.queries import (
    get_articles,
    get_theme_cooccurrence,
    get_theme_counts,
    get_theme_trends,
)

st.set_page_config(page_title="Themes", layout="wide")
st.title("Themes")

filters = render_sidebar_filters()


def _safe_dataframe(loader, *args, **kwargs) -> pd.DataFrame:
    """Run a dataframe loader without crashing the page."""
    try:
        return loader(*args, **kwargs)
    except Exception as exc:
        st.error(f"Data query failed: {exc}")
        return pd.DataFrame()


theme_counts = _safe_dataframe(
    get_theme_counts,
    filters["date_from"],
    filters["date_to"],
)
cooccurrence = _safe_dataframe(get_theme_cooccurrence)
theme_trends = _safe_dataframe(
    get_theme_trends,
    filters["date_from"],
    filters["date_to"],
)

left_column, right_column = st.columns(2)
left_column.plotly_chart(theme_bar_chart(theme_counts), use_container_width=True)
right_column.plotly_chart(cooccurrence_heatmap(cooccurrence), use_container_width=True)

st.subheader("Theme Trend")
if theme_trends.empty:
    st.info("No theme trend data is available.")
else:
    figure = px.line(
        theme_trends,
        x="month",
        y="count",
        color="theme",
        markers=True,
        title="Theme Trend Over Time",
        labels={"month": "Month", "count": "Articles", "theme": "Theme"},
    )
    figure.add_annotation(
        text="Shows monthly article counts for each detected theme.",
        x=0,
        y=-0.22,
        xref="paper",
        yref="paper",
        showarrow=False,
        align="left",
    )
    figure.update_layout(margin={"b": 80})
    st.plotly_chart(figure, use_container_width=True)

fallback_themes: list[str] = []
if "theme" in theme_counts.columns:
    fallback_themes = theme_counts["theme"].head(3).tolist()
selected_themes = filters["themes"] or fallback_themes
articles = _safe_dataframe(
    get_articles,
    filters["date_from"],
    filters["date_to"],
    selected_themes,
    filters["sentiment"],
    filters["life_stage"],
    300,
)

st.subheader("Top Articles by Selected Theme")
if articles.empty or not selected_themes:
    st.info("No theme-matched articles are available.")
else:
    rows = []
    for theme in selected_themes:
        theme_articles = articles[
            articles["themes"].apply(
                lambda values, selected_theme=theme: selected_theme in (values or [])
            )
        ]
        top_articles = theme_articles.sort_values(
            "growing_up_index_score",
            ascending=False,
        ).head(3)
        rows.append(top_articles.assign(selected_theme=theme))

    if rows:
        table = pd.concat(rows, ignore_index=True)
        st.dataframe(
            table[
                [
                    "selected_theme",
                    "title",
                    "publication_name",
                    "sentiment_label",
                    "growing_up_index_score",
                    "post_url",
                ]
            ],
            use_container_width=True,
            column_config={"post_url": st.column_config.LinkColumn("URL")},
            hide_index=True,
        )
