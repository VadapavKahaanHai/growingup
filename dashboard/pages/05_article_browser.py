"""Article browser page with filters and CSV export."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.components.filters import render_sidebar_filters
from dashboard.components.queries import get_articles

st.set_page_config(page_title="Article Browser", layout="wide")
st.title("Article Browser")

filters = render_sidebar_filters()


def _safe_dataframe(loader, *args, **kwargs) -> pd.DataFrame:
    """Run a dataframe loader without crashing the page."""
    try:
        return loader(*args, **kwargs)
    except Exception as exc:
        st.error(f"Data query failed: {exc}")
        return pd.DataFrame()


articles = _safe_dataframe(
    get_articles,
    filters["date_from"],
    filters["date_to"],
    filters["themes"],
    filters["sentiment"],
    filters["life_stage"],
    1000,
)

st.metric("Matching articles", f"{len(articles):,}")

if articles.empty:
    st.info("No articles match the current filters.")
else:
    st.download_button(
        label="Download CSV",
        data=articles.to_csv(index=False).encode("utf-8"),
        file_name="growing_up_articles.csv",
        mime="text/csv",
    )
    st.dataframe(
        articles,
        use_container_width=True,
        column_config={"post_url": st.column_config.LinkColumn("URL")},
        hide_index=True,
    )
