"""Composite growing-up relevance score computation."""

from __future__ import annotations

GROWING_UP_KEYWORDS = {"growing", "adult", "adulthood", "becoming"}
PAST_PRESENT_SIGNALS = {
    "past",
    "present",
    "now",
    "then",
    "before",
    "after",
    "remember",
    "become",
}


def compute_index(
    title: str,
    tokens: list[str],
    themes: list[str],
    life_stage: str,
    tfidf_keywords: list[str],
) -> int:
    """Compute the article's growing-up relevance index.

    Args:
        title: Article title.
        tokens: Preprocessed article tokens.
        themes: Classified theme names.
        life_stage: Detected life-stage signal.
        tfidf_keywords: Top TF-IDF keywords for the article.

    Returns:
        Integer relevance score clamped to the range 1 through 10.
    """
    score = 1
    token_set = set(tokens)
    keyword_set = {keyword.lower() for keyword in tfidf_keywords}

    if "growing up" in title.lower():
        score += 3

    matched_theme_keyword_count = min(len(themes), 5)
    score += min(int((matched_theme_keyword_count / 5) * 2), 2)

    if life_stage != "unspecified":
        score += 1

    if {
        "coming-of-age",
        "growing up in your 20s",
        "identity formation",
        "self-discovery",
    } & set(themes):
        score += 1

    if GROWING_UP_KEYWORDS & token_set or GROWING_UP_KEYWORDS & keyword_set:
        score += 1

    if len(tokens) > 300:
        score += 1

    if {"past", "present"} <= token_set or len(PAST_PRESENT_SIGNALS & token_set) >= 3:
        score += 1

    return max(1, min(10, score))
