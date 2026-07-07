"""Unit tests for NLP preprocessing, theme classification, and scoring."""

from __future__ import annotations

from nlp.growing_up_index import compute_index
from nlp.preprocessor import preprocess
from nlp.theme_classifier import classify_themes


class FakeToken:
    """Minimal spaCy-like token used by preprocess tests."""

    def __init__(
        self,
        lemma: str,
        *,
        is_stop: bool = False,
        is_punct: bool = False,
        is_digit: bool = False,
        is_space: bool = False,
    ) -> None:
        """Create a fake token with spaCy token attributes."""
        self.lemma_ = lemma
        self.is_stop = is_stop
        self.is_punct = is_punct
        self.is_digit = is_digit
        self.is_space = is_space


class FakeNlp:
    """Minimal callable spaCy-like pipeline."""

    def __call__(self, text: str) -> list[FakeToken]:
        """Return deterministic tokens for preprocessing."""
        return [
            FakeToken("the", is_stop=True),
            FakeToken("career"),
            FakeToken("42", is_digit=True),
            FakeToken(".", is_punct=True),
            FakeToken("growth"),
        ]


def test_preprocess_returns_strings_without_stopwords() -> None:
    tokens = preprocess("The career 42. growth", FakeNlp())
    assert tokens == ["career", "growth"]
    assert all(isinstance(token, str) for token in tokens)
    assert "the" not in tokens


def test_classify_themes_with_career_keywords_returns_career_anxiety() -> None:
    themes = classify_themes(["job", "work", "office"])
    assert "first jobs and career anxiety" in themes


def test_classify_themes_with_no_keywords_returns_default_theme() -> None:
    assert classify_themes(["cloud", "table", "window"]) == ["self-discovery"]


def test_compute_index_max_possible_signals_returns_10() -> None:
    tokens = ["growing", "past", "present", "remember"] + ["word"] * 301
    score = compute_index(
        title="Growing up and becoming an adult",
        tokens=tokens,
        themes=["career", "identity", "nostalgia", "loss", "money"],
        life_stage="early_twenties",
        tfidf_keywords=["adult", "becoming"],
    )
    assert score == 10


def test_compute_index_no_signals_returns_1() -> None:
    score = compute_index(
        title="A quiet afternoon",
        tokens=["table", "window"],
        themes=[],
        life_stage="unspecified",
        tfidf_keywords=[],
    )
    assert score == 1
