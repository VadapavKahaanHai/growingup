"""Keyword extraction with TF-IDF and RAKE."""

from __future__ import annotations

import logging

import nltk
from rake_nltk import Rake
from sklearn.feature_extraction.text import TfidfVectorizer

logger = logging.getLogger(__name__)


def extract_tfidf_keywords(texts: list[str], top_n: int = 10) -> list[list[str]]:
    """Extract per-document keywords from a text corpus using TF-IDF.

    Args:
        texts: Corpus of article texts.
        top_n: Maximum number of keywords to return per document.

    Returns:
        One keyword list per input document.
    """
    if not texts:
        return []

    min_df = 1 if len(texts) < 3 else 3
    max_df = 1.0 if len(texts) < 3 else 0.85
    vectorizer = TfidfVectorizer(
        max_features=2000,
        min_df=min_df,
        max_df=max_df,
        stop_words="english",
        ngram_range=(1, 2),
    )

    try:
        matrix = vectorizer.fit_transform(texts)
    except ValueError:
        logger.warning("TF-IDF keyword extraction failed because vocabulary is empty.")
        return [[] for _ in texts]
    feature_names = vectorizer.get_feature_names_out()
    keywords_by_doc: list[list[str]] = []

    for row_index in range(matrix.shape[0]):
        row = matrix.getrow(row_index)
        if row.nnz == 0:
            keywords_by_doc.append([])
            continue

        ranked_indices = row.indices[row.data.argsort()[::-1]]
        keywords = [feature_names[index] for index in ranked_indices[:top_n]]
        keywords_by_doc.append(keywords)

    return keywords_by_doc


def extract_rake_keywords(text: str, top_n: int = 5) -> list[str]:
    """Extract ranked keyphrases from one text using RAKE.

    Args:
        text: Article text to analyze.
        top_n: Maximum number of keyphrases to return.

    Returns:
        Ranked keyphrases from the text.
    """
    if not text.strip():
        return []

    try:
        rake = Rake()
        rake.extract_keywords_from_text(text)
    except LookupError:
        logger.info("Downloading NLTK punkt and stopwords data for RAKE.")
        nltk.download("punkt", quiet=True)
        nltk.download("stopwords", quiet=True)
        rake = Rake()
        rake.extract_keywords_from_text(text)

    return rake.get_ranked_phrases()[:top_n]
