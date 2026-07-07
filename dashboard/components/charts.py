"""Reusable Plotly chart builders for the dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def _empty_figure(title: str, subtitle: str) -> go.Figure:
    """Build an empty chart placeholder.

    Args:
        title: Chart title.
        subtitle: Chart subtitle annotation.

    Returns:
        Empty Plotly figure.
    """
    figure = go.Figure()
    figure.update_layout(title=title)
    figure.add_annotation(
        text=subtitle,
        x=0.5,
        y=0.5,
        showarrow=False,
        xref="paper",
        yref="paper",
    )
    return figure


def _add_subtitle(figure: go.Figure, subtitle: str) -> go.Figure:
    """Add a consistent subtitle annotation below a chart.

    Args:
        figure: Plotly figure to annotate.
        subtitle: One-sentence chart explanation.

    Returns:
        Annotated Plotly figure.
    """
    figure.add_annotation(
        text=subtitle,
        x=0,
        y=-0.22,
        xref="paper",
        yref="paper",
        showarrow=False,
        align="left",
    )
    figure.update_layout(margin={"b": 80})
    return figure


def theme_bar_chart(df: pd.DataFrame) -> go.Figure:
    """Build a horizontal bar chart of theme counts."""
    if df.empty:
        return _empty_figure("Theme Counts", "No theme data is available.")

    chart_df = df.sort_values("count", ascending=True)
    figure = px.bar(
        chart_df,
        x="count",
        y="theme",
        orientation="h",
        color="avg_index" if "avg_index" in chart_df.columns else None,
        title="Theme Counts",
        labels={"count": "Articles", "theme": "Theme", "avg_index": "Avg index"},
    )
    return _add_subtitle(figure, "Shows how often each theme appears in the corpus.")


def meaning_dimension_chart(df: pd.DataFrame) -> go.Figure:
    """Build a theme chart focused on what growing up means in the corpus."""
    if df.empty:
        return _empty_figure(
            "Meaning Dimensions",
            "No enriched theme data is available.",
        )

    chart_df = df.sort_values("article_count", ascending=True).tail(12)
    figure = px.bar(
        chart_df,
        x="article_count",
        y="theme",
        orientation="h",
        color="avg_sentiment",
        color_continuous_scale="RdYlGn",
        title="Meaning Dimensions",
        labels={
            "article_count": "Articles",
            "theme": "Dimension",
            "avg_sentiment": "Avg sentiment",
        },
        hover_data={"avg_index": ":.1f", "avg_sentiment": ":.2f"},
    )
    return _add_subtitle(
        figure,
        "Shows the strongest recurring dimensions in articles about growing up.",
    )


def life_stage_bar_chart(df: pd.DataFrame) -> go.Figure:
    """Build a bar chart of life-stage signals."""
    if df.empty:
        return _empty_figure(
            "Life-stage Signals",
            "No life-stage signal data is available.",
        )

    chart_df = df.sort_values("count", ascending=False)
    figure = px.bar(
        chart_df,
        x="life_stage_signal",
        y="count",
        color="avg_index",
        title="Life-stage Signals",
        labels={
            "life_stage_signal": "Life stage",
            "count": "Articles",
            "avg_index": "Avg index",
        },
    )
    return _add_subtitle(
        figure,
        "Shows which stages of life are most often connected to growing up.",
    )


def keyword_frequency_chart(df: pd.DataFrame) -> go.Figure:
    """Build a keyword frequency bar chart as a word cloud fallback."""
    if df.empty:
        return _empty_figure("Keyword Signals", "No keyword data is available.")

    chart_df = df.head(20).sort_values("count", ascending=True)
    figure = px.bar(
        chart_df,
        x="count",
        y="keyword",
        orientation="h",
        title="Keyword Signals",
        labels={"count": "Mentions", "keyword": "Keyword"},
    )
    return _add_subtitle(
        figure,
        "Shows the most frequent extracted words and phrases in enriched articles.",
    )


def sentiment_area_chart(df: pd.DataFrame) -> go.Figure:
    """Build a stacked area chart of monthly sentiment counts."""
    if df.empty:
        return _empty_figure("Sentiment Over Time", "No sentiment data is available.")

    figure = px.area(
        df,
        x="month",
        y="count",
        color="sentiment_label",
        title="Sentiment Over Time",
        labels={
            "month": "Month",
            "count": "Articles",
            "sentiment_label": "Sentiment",
        },
    )
    return _add_subtitle(figure, "Shows how sentiment labels shift month by month.")


def topic_bubble_chart(df: pd.DataFrame) -> go.Figure:
    """Build a bubble chart of topic distribution."""
    if df.empty:
        return _empty_figure("Topic Distribution", "No topic data is available.")

    chart_df = df.reset_index(drop=True)
    chart_df["position"] = chart_df.index + 1
    figure = px.scatter(
        chart_df,
        x="position",
        y="count",
        size="count",
        color="topic_label",
        text="topic_label",
        title="Topic Distribution",
        labels={"position": "Topic", "count": "Articles", "topic_label": "Topic"},
    )
    figure.update_traces(textposition="top center")
    return _add_subtitle(figure, "Shows article volume assigned to each LDA topic.")


def keyword_line_chart(df: pd.DataFrame) -> go.Figure:
    """Build a multi-line chart of keyword frequency over time."""
    if df.empty:
        return _empty_figure("Keyword Trends", "No keyword data is available.")

    top_keywords = (
        df.groupby("keyword")["count"].sum().sort_values(ascending=False).head(8).index
    )
    chart_df = df[df["keyword"].isin(top_keywords)]
    figure = px.line(
        chart_df,
        x="month",
        y="count",
        color="keyword",
        markers=True,
        title="Keyword Trends",
        labels={"month": "Month", "count": "Mentions", "keyword": "Keyword"},
    )
    return _add_subtitle(figure, "Tracks frequent extracted keywords over time.")


def cooccurrence_heatmap(df: pd.DataFrame) -> go.Figure:
    """Build a heatmap of theme co-occurrence pairs."""
    if df.empty:
        return _empty_figure(
            "Theme Co-occurrence",
            "No co-occurrence data is available.",
        )

    pivot = df.pivot_table(
        index="left_theme",
        columns="right_theme",
        values="cooccurrence_count",
        aggfunc="sum",
        fill_value=0,
    )
    figure = px.imshow(
        pivot,
        text_auto=True,
        title="Theme Co-occurrence",
        labels={"x": "Theme", "y": "Theme", "color": "Articles"},
    )
    return _add_subtitle(figure, "Shows which themes commonly appear together.")


def index_line_chart(df: pd.DataFrame) -> go.Figure:
    """Build a line chart of average growing-up index over time."""
    if df.empty:
        return _empty_figure("Average Growing-up Index", "No index data is available.")

    figure = px.line(
        df,
        x="month",
        y="avg_index",
        markers=True,
        title="Average Growing-up Index",
        labels={"month": "Month", "avg_index": "Average index"},
    )
    figure.update_yaxes(range=[0, 10])
    return _add_subtitle(
        figure,
        "Shows how central the growing-up theme is across monthly articles.",
    )
