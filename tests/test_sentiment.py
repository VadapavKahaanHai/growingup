"""Unit tests for VADER sentiment labeling logic."""

from __future__ import annotations

from nlp.sentiment import analyze_sentiment


class FakeAnalyser:
    """Small polarity scorer for deterministic sentiment tests."""

    def polarity_scores(self, text: str) -> dict[str, float]:
        """Return fixed polarity scores based on input text."""
        lowered = text.lower()
        if "excellent" in lowered:
            return {"compound": 0.8, "pos": 0.7, "neg": 0.0, "neu": 0.3}
        if "terrible" in lowered:
            return {"compound": -0.8, "pos": 0.0, "neg": 0.7, "neu": 0.3}
        return {"compound": 0.0, "pos": 0.0, "neg": 0.0, "neu": 1.0}


def test_analyze_sentiment_positive_text_returns_positive_label() -> None:
    result = analyze_sentiment("This was an excellent day.", FakeAnalyser())
    assert result["sentiment_label"] == "positive"


def test_analyze_sentiment_negative_text_returns_negative_label() -> None:
    result = analyze_sentiment("This was a terrible day.", FakeAnalyser())
    assert result["sentiment_label"] == "negative"


def test_analyze_sentiment_empty_string_returns_neutral() -> None:
    result = analyze_sentiment("", FakeAnalyser())
    assert result == {"sentiment_label": "neutral", "sentiment_score": 0.0}


def test_sentiment_scores_are_in_expected_range() -> None:
    result = analyze_sentiment("This was an excellent day.", FakeAnalyser())
    assert -1.0 <= result["sentiment_score"] <= 1.0
