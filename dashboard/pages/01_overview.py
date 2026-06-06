"""Overview page for corpus-level metrics and recent articles."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.components.charts import index_line_chart, theme_bar_chart
from dashboard.components.filters import render_sidebar_filters
from dashboard.components.queries import (
    get_articles,
    get_index_monthly,
    get_overview_stats,
    get_theme_counts,
)

st.set_page_config(page_title="Overview", layout="wide")
st.title("Overview")

filters = render_sidebar_filters()


def _safe_dataframe(loader, *args, **kwargs) -> pd.DataFrame:
    """Run a dataframe loader without crashing the page."""
    try:
        return loader(*args, **kwargs)
    except Exception as exc:
        st.error(f"Data query failed: {exc}")
        return pd.DataFrame()


stats = _safe_dataframe(get_overview_stats)
if not stats.empty:
    row = stats.iloc[0]
    total_articles = int(row.get("total_articles") or 0)
    enriched_count = int(row.get("enriched_count") or 0)
    publication_count = int(row.get("publication_count") or 0)
    avg_index = row.get("avg_index")

    metric_columns = st.columns(4)
    metric_columns[0].metric("Articles", f"{total_articles:,}")
    metric_columns[1].metric("Enriched", f"{enriched_count:,}")
    metric_columns[2].metric("Publications", f"{publication_count:,}")
    metric_columns[3].metric(
        "Avg index",
        f"{float(avg_index):.1f}" if avg_index is not None else "n/a",
    )
else:
    st.info("No overview metrics are available yet.")

left_column, right_column = st.columns([3, 2])

index_df = _safe_dataframe(
    get_index_monthly,
    filters["date_from"],
    filters["date_to"],
)
left_column.plotly_chart(index_line_chart(index_df), use_container_width=True)

themes_df = _safe_dataframe(
    get_theme_counts,
    filters["date_from"],
    filters["date_to"],
).head(5)
right_column.plotly_chart(theme_bar_chart(themes_df), use_container_width=True)

recent_articles = _safe_dataframe(
    get_articles,
    filters["date_from"],
    filters["date_to"],
    filters["themes"],
    filters["sentiment"],
    filters["life_stage"],
    25,
)

st.subheader("Recent Articles")
if recent_articles.empty:
    st.info("No articles match the current filters.")
else:
    display_columns = [
        "title",
        "publication_name",
        "author",
        "published_at",
        "sentiment_label",
        "themes",
        "growing_up_index_score",
        "post_url",
    ]
    st.dataframe(
        recent_articles[display_columns],
        use_container_width=True,
        column_config={"post_url": st.column_config.LinkColumn("URL")},
        hide_index=True,
    )
