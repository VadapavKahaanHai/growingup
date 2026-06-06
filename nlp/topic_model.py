"""Topic model training, loading, and inference."""

from __future__ import annotations

from pathlib import Path
import logging

import joblib
from sklearn.decomposition import LatentDirichletAllocation as LDA
from sklearn.feature_extraction.text import CountVectorizer

logger = logging.getLogger(__name__)

MODEL_DIR = Path(__file__).resolve().parent / "models"
MODEL_PATH = MODEL_DIR / "lda_v1.pkl"


def train_topic_model(corpus: list[str]) -> tuple[CountVectorizer, LDA]:
    """Train and persist an LDA topic model.

    Args:
        corpus: Article text corpus used for model fitting.

    Returns:
        The fitted CountVectorizer and LDA model.

    Raises:
        ValueError: If the corpus is empty.
    """
    if not corpus:
        raise ValueError("Cannot train topic model on an empty corpus.")

    min_df = 1 if len(corpus) < 3 else 3
    max_df = 1.0 if len(corpus) < 3 else 0.85
    vectorizer = CountVectorizer(
        max_features=2000,
        min_df=min_df,
        max_df=max_df,
        stop_words="english",
    )
    document_term_matrix = vectorizer.fit_transform(corpus)

    lda = LDA(
        n_components=8,
        max_iter=20,
        learning_method="online",
        random_state=42,
    )
    lda.fit(document_term_matrix)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"vectorizer": vectorizer, "lda": lda}, MODEL_PATH)
    logger.info("Trained and saved LDA topic model to %s.", MODEL_PATH)
    return vectorizer, lda


def load_topic_model() -> tuple[CountVectorizer, LDA] | None:
    """Load a persisted LDA topic model if available.

    Returns:
        The persisted CountVectorizer and LDA model, or None if no model exists.
    """
    if not MODEL_PATH.exists():
        logger.warning("Topic model not found at %s.", MODEL_PATH)
        return None

    payload = joblib.load(MODEL_PATH)
    return payload["vectorizer"], payload["lda"]


def infer_topic(
    text: str,
    vectorizer: CountVectorizer,
    lda: LDA,
    labels: dict,
) -> dict[str, int | str | float]:
    """Infer the most likely topic for one article.

    Args:
        text: Article text to classify.
        vectorizer: Fitted CountVectorizer.
        lda: Fitted LDA model.
        labels: Mapping of topic IDs to human-readable labels.

    Returns:
        A dictionary with topic_id, topic_label, and topic_confidence.
    """
    topic_distribution = lda.transform(vectorizer.transform([text]))[0]
    topic_id = int(topic_distribution.argmax())
    confidence = float(topic_distribution[topic_id])

    return {
        "topic_id": topic_id,
        "topic_label": str(labels.get(str(topic_id), f"topic_{topic_id}")),
        "topic_confidence": round(confidence, 3),
    }
