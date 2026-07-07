"""Unit tests for rule-based early-adulthood theme classification."""

from __future__ import annotations

from nlp.theme_classifier import classify_themes


def test_classify_themes_matches_requested_theme_labels() -> None:
    tokens = [
        "first",
        "job",
        "career",
        "anxiety",
        "rent",
        "budget",
        "financial",
        "independence",
        "failure",
        "lesson",
    ]

    themes = classify_themes(tokens)

    assert "first jobs and career anxiety" in themes
    assert "financial independence as a young adult" in themes
    assert "lessons learned from failure" in themes
