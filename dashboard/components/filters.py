"""Shared Streamlit sidebar filters."""

from __future__ import annotations

from datetime import date
from typing import Any

import streamlit as st

THEME_OPTIONS = [
    "coming-of-age",
    "adulting",
    "growing up in your 20s",
    "facing life challenges",
    "identity formation",
    "emotional maturity",
    "financial independence as a young adult",
    "navigating relationships and heartbreak",
    "mental health in early adulthood",
    "finding purpose and direction",
    "first jobs and career anxiety",
    "leaving home and homesickness",
    "self-discovery",
    "building habits and discipline",
    "lessons learned from failure",
]

SENTIMENT_OPTIONS = ["positive", "negative", "neutral", "mixed"]
LIFE_STAGE_OPTIONS = [
    "teenager",
    "early_twenties",
    "mid_twenties",
    "thirties",
    "forties_plus",
    "unspecified",
]


def render_sidebar_filters() -> dict[str, Any]:
    """Render standard sidebar filters and return selected values."""
    st.sidebar.header("Filters")
    selected_range = st.sidebar.date_input(
        "Date range",
        value=(),
    )

    date_from: date | None = None
    date_to: date | None = None
    if isinstance(selected_range, tuple):
        if len(selected_range) >= 1:
            date_from = selected_range[0]
        if len(selected_range) >= 2:
            date_to = selected_range[1]
    elif isinstance(selected_range, date):
        date_from = selected_range

    themes = st.sidebar.multiselect("Themes", THEME_OPTIONS)
    sentiment = st.sidebar.multiselect("Sentiment", SENTIMENT_OPTIONS)
    life_stage = st.sidebar.multiselect("Life stage", LIFE_STAGE_OPTIONS)

    return {
        "date_from": date_from,
        "date_to": date_to,
        "themes": themes,
        "sentiment": sentiment,
        "life_stage": life_stage,
    }
