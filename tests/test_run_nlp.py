"""Unit tests for NLP enrichment orchestration helpers."""

from __future__ import annotations

from pipeline.run_nlp import ArticleRow, _article_text


def test_article_text_prefers_full_text_over_excerpt() -> None:
    article = ArticleRow(
        id=1,
        title="Growing up and finding direction",
        excerpt="Short dashboard preview text.",
        full_text="Complete article body for NLP processing.",
    )

    assert _article_text(article) == (
        "Growing up and finding direction Complete article body for NLP processing."
    )


def test_article_text_falls_back_to_excerpt_without_full_text() -> None:
    article = ArticleRow(
        id=1,
        title="Growing up and finding direction",
        excerpt="Short dashboard preview text.",
        full_text="",
    )

    assert _article_text(article) == (
        "Growing up and finding direction Short dashboard preview text."
    )
