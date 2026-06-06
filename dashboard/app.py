"""Streamlit entry point for the Growing Up Narratives dashboard."""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="Growing Up Narratives",
    layout="wide",
)

st.title("Growing Up Narratives")
st.write(
    "An interactive dashboard analyzing public RSS essays about adulthood, "
    "identity, life transitions, sentiment, topics, and recurring themes."
)

st.subheader("Corpus Health")
st.write(
    "Use the pages in the sidebar to inspect themes, sentiment, topics, and "
    "individual article records from the enriched PostgreSQL corpus."
)
