"""spaCy-based preprocessing for article excerpts."""

from __future__ import annotations

import logging
from functools import lru_cache

import spacy

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def load_spacy_model(model_name: str = "en_core_web_sm") -> spacy.Language:
    """Load and cache a spaCy language model.

    Args:
        model_name: Installed spaCy model name.

    Returns:
        Loaded spaCy language pipeline.

    Raises:
        OSError: If the requested model is not installed.
    """
    logger.info("Loading spaCy model: %s.", model_name)
    return spacy.load(model_name)


def preprocess(text: str, nlp: spacy.Language) -> list[str]:
    """Tokenise, lemmatise, and filter text for downstream NLP.

    Args:
        text: Article text to preprocess.
        nlp: Loaded spaCy language pipeline.

    Returns:
        Lowercase lemma tokens with stop words, punctuation, digits, and
        whitespace removed.
    """
    if not text:
        return []

    doc = nlp(text)
    tokens: list[str] = []
    for token in doc:
        if token.is_stop or token.is_punct or token.is_digit or token.is_space:
            continue
        lemma = token.lemma_.strip().lower()
        if lemma and lemma.isalpha():
            tokens.append(lemma)
    return tokens
