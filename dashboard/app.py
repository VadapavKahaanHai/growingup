"""Streamlit entry point for meaning-focused article analysis."""

from __future__ import annotations

from collections.abc import Callable

import pandas as pd
import streamlit as st

from dashboard.components.charts import (
    index_line_chart,
    keyword_frequency_chart,
    life_stage_bar_chart,
    meaning_dimension_chart,
    sentiment_area_chart,
    topic_bubble_chart,
)
from dashboard.components.filters import render_sidebar_filters
from dashboard.components.queries import (
    get_articles,
    get_index_monthly,
    get_keyword_frequencies,
    get_life_stage_counts,
    get_meaning_dimensions,
    get_overview_stats,
    get_sentiment_monthly,
    get_topic_distribution,
)

try:
    from wordcloud import WordCloud
except ImportError:  # pragma: no cover - dependency may be absent before rebuild.
    WordCloud = None


GENERIC_KEYWORDS = {
    "able",
    "actually",
    "ai",
    "article",
    "art",
    "away",
    "bad",
    "best",
    "better",
    "big",
    "book",
    "come",
    "day",
    "did",
    "does",
    "doing",
    "dont",
    "feel",
    "going",
    "good",
    "great",
    "idea",
    "just",
    "kind",
    "know",
    "life",
    "like",
    "little",
    "long",
    "look",
    "lot",
    "make",
    "making",
    "man",
    "new",
    "old",
    "people",
    "person",
    "place",
    "read",
    "really",
    "right",
    "said",
    "say",
    "says",
    "story",
    "sure",
    "thing",
    "things",
    "think",
    "time",
    "today",
    "use",
    "want",
    "way",
    "week",
    "work",
    "world",
    "write",
    "year",
    "years",
}

THEME_ANSWERS = {
    "coming-of-age": (
        "Growing up is described as becoming a different version of yourself."
    ),
    "adulting": "Growing up is taking responsibility for ordinary obligations.",
    "growing up in your 20s": (
        "Growing up is especially concentrated in the uncertainty of the twenties."
    ),
    "facing life challenges": (
        "Growing up is learning how to continue through setbacks."
    ),
    "identity formation": (
        "Growing up is forming an identity instead of inheriting one."
    ),
    "emotional maturity": (
        "Growing up is developing emotional control, patience, and boundaries."
    ),
    "financial independence as a young adult": (
        "Growing up is becoming financially responsible and independent."
    ),
    "navigating relationships and heartbreak": (
        "Growing up is learning through love, attachment, and loss."
    ),
    "mental health in early adulthood": (
        "Growing up is managing anxiety, burnout, loneliness, and pressure."
    ),
    "finding purpose and direction": (
        "Growing up is searching for direction and a meaningful future."
    ),
    "first jobs and career anxiety": (
        "Growing up is entering work and facing career uncertainty."
    ),
    "leaving home and homesickness": (
        "Growing up is separating from home while still carrying family history."
    ),
    "self-discovery": "Growing up is discovering what kind of person you are becoming.",
    "building habits and discipline": (
        "Growing up is building routines, discipline, and self-control."
    ),
    "lessons learned from failure": (
        "Growing up is turning mistakes into practical self-knowledge."
    ),
}


st.set_page_config(
    page_title="Growing Up Narratives",
    layout="wide",
)

st.title("What Does It Mean to Grow Up?")

filters = render_sidebar_filters()


def _safe_dataframe(loader: Callable, *args, **kwargs) -> pd.DataFrame:
    """Run a dataframe loader without crashing the page."""
    try:
        return loader(*args, **kwargs)
    except Exception as exc:
        st.error(f"Data query failed: {exc}")
        return pd.DataFrame()


def _filter_keywords(keyword_df: pd.DataFrame) -> pd.DataFrame:
    """Remove generic words that do not explain the growing-up narrative."""
    if keyword_df.empty:
        return keyword_df

    filtered = keyword_df.copy()
    filtered["keyword"] = filtered["keyword"].astype(str).str.lower().str.strip()
    filtered = filtered[
        ~filtered["keyword"].isin(GENERIC_KEYWORDS)
        & (filtered["keyword"].str.len() >= 4)
        & filtered["keyword"].str.contains(r"[a-z]", regex=True)
    ]
    return filtered.sort_values(["count", "keyword"], ascending=[False, True])


def _render_answer_summary(meaning_df: pd.DataFrame) -> None:
    """Render direct answer cards from the strongest meaning dimensions."""
    st.subheader("Direct Answer")
    if meaning_df.empty:
        st.info("Run the NLP enrichment DAG to generate meaning dimensions.")
        return

    top_dimensions = meaning_df.sort_values(
        ["article_count", "avg_index"],
        ascending=[False, False],
    ).head(4)
    columns = st.columns(2)
    for index, row in enumerate(top_dimensions.itertuples()):
        answer = THEME_ANSWERS.get(
            row.theme,
            f"Growing up is strongly associated with {row.theme}.",
        )
        with columns[index % 2]:
            st.metric(
                label=str(row.theme).title(),
                value=f"{int(row.article_count)} articles",
                delta=(
                    f"index {float(row.avg_index):.1f}"
                    if pd.notna(row.avg_index)
                    else None
                ),
            )
            st.write(answer)


def _render_word_cloud(keyword_df: pd.DataFrame) -> None:
    """Render a word cloud from aggregate keyword counts."""
    if keyword_df.empty:
        st.info("No keyword data is available.")
        return

    frequencies = {
        str(row["keyword"]): int(row["count"])
        for row in keyword_df[["keyword", "count"]].to_dict("records")
        if row["keyword"] and int(row["count"]) > 0
    }
    if not frequencies:
        st.info("No keyword data is available.")
        return

    if WordCloud is None:
        st.plotly_chart(keyword_frequency_chart(keyword_df), use_container_width=True)
        return

    word_cloud = WordCloud(
        width=1400,
        height=520,
        background_color="white",
        colormap="viridis",
        max_words=120,
        prefer_horizontal=0.9,
        collocations=False,
    ).generate_from_frequencies(frequencies)

    st.image(
        word_cloud.to_array(),
        caption="Word cloud generated from aggregate extracted keywords.",
        use_container_width=True,
    )


stats = _safe_dataframe(get_overview_stats)
if not stats.empty:
    row = stats.iloc[0]
    total_articles = int(row.get("total_articles") or 0)
    enriched_count = int(row.get("enriched_count") or 0)
    publication_count = int(row.get("publication_count") or 0)
    avg_index = row.get("avg_index")

    metric_columns = st.columns(4)
    metric_columns[0].metric("Articles", f"{total_articles:,}")
    metric_columns[1].metric("Analyzed", f"{enriched_count:,}")
    metric_columns[2].metric("Publications", f"{publication_count:,}")
    metric_columns[3].metric(
        "Growing-up index",
        f"{float(avg_index):.1f}" if avg_index is not None else "n/a",
    )

meaning_df = _safe_dataframe(
    get_meaning_dimensions,
    filters["date_from"],
    filters["date_to"],
)
keyword_df = _safe_dataframe(
    get_keyword_frequencies,
    filters["date_from"],
    filters["date_to"],
)
sentiment_df = _safe_dataframe(
    get_sentiment_monthly,
    filters["date_from"],
    filters["date_to"],
)
life_stage_df = _safe_dataframe(
    get_life_stage_counts,
    filters["date_from"],
    filters["date_to"],
)
topic_df = _safe_dataframe(
    get_topic_distribution,
    filters["date_from"],
    filters["date_to"],
)
index_df = _safe_dataframe(
    get_index_monthly,
    filters["date_from"],
    filters["date_to"],
)
keyword_df = _filter_keywords(keyword_df)

_render_answer_summary(meaning_df)

left_column, right_column = st.columns([3, 2])
left_column.plotly_chart(meaning_dimension_chart(meaning_df), use_container_width=True)
with right_column:
    st.subheader("Language Signals")
    _render_word_cloud(keyword_df)

middle_left, middle_right = st.columns(2)
middle_left.plotly_chart(sentiment_area_chart(sentiment_df), use_container_width=True)
middle_right.plotly_chart(life_stage_bar_chart(life_stage_df), use_container_width=True)

bottom_left, bottom_right = st.columns(2)
bottom_left.plotly_chart(topic_bubble_chart(topic_df), use_container_width=True)
bottom_right.plotly_chart(
    keyword_frequency_chart(keyword_df),
    use_container_width=True,
)

st.plotly_chart(index_line_chart(index_df), use_container_width=True)

representative_articles = _safe_dataframe(
    get_articles,
    filters["date_from"],
    filters["date_to"],
    filters["themes"],
    filters["sentiment"],
    filters["life_stage"],
    50,
)

st.subheader("Representative Articles")
if representative_articles.empty:
    st.info("No articles match the current filters.")
else:
    table = representative_articles.sort_values(
        "growing_up_index_score",
        ascending=False,
    )
    st.dataframe(
        table[
            [
                "title",
                "publication_name",
                "sentiment_label",
                "themes",
                "topic_label",
                "life_stage_signal",
                "growing_up_index_score",
                "post_url",
            ]
        ],
        use_container_width=True,
        column_config={"post_url": st.column_config.LinkColumn("URL")},
        hide_index=True,
    )
