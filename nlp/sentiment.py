"""Sentiment analysis using NLTK VADER."""

from __future__ import annotations

import logging
from typing import TypedDict

import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer

logger = logging.getLogger(__name__)


class SentimentResult(TypedDict):
    """VADER sentiment output fields."""

    sentiment_label: str
    sentiment_score: float


def load_vader() -> SentimentIntensityAnalyzer:
    """Load the VADER sentiment analyser.

    Downloads the VADER lexicon if it is not already available locally.

    Returns:
        A configured NLTK SentimentIntensityAnalyzer instance.
    """
    try:
        nltk.data.find("sentiment/vader_lexicon.zip")
    except LookupError:
        logger.info("Downloading NLTK vader_lexicon data.")
        nltk.download("vader_lexicon", quiet=True)
    return SentimentIntensityAnalyzer()


def analyze_sentiment(
    text: str,
    analyser: SentimentIntensityAnalyzer,
) -> SentimentResult:
    """Analyze article sentiment with VADER.

    Args:
        text: Article text to score.
        analyser: Loaded VADER sentiment analyser.

    Returns:
        A dictionary with sentiment_label and sentiment_score.
    """
    if not text.strip():
        return {"sentiment_label": "neutral", "sentiment_score": 0.0}

    scores = analyser.polarity_scores(text)
    compound = scores["compound"]

    if scores["pos"] > 0.3 and scores["neg"] > 0.2:
        label = "mixed"
    elif compound >= 0.05:
        label = "positive"
    elif compound <= -0.05:
        label = "negative"
    else:
        label = "neutral"

    return {
        "sentiment_label": label,
        "sentiment_score": round(float(compound), 3),
    }
