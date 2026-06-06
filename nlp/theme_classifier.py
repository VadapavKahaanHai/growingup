"""Rule-based theme and life-stage classification."""

from __future__ import annotations

THEME_KEYWORDS: dict[str, list[str]] = {
    "career": ["job", "work", "career", "office", "salary", "promotion", "unemployed"],
    "parents": ["parent", "mother", "father", "mom", "dad", "family", "childhood home"],
    "loneliness": ["alone", "lonely", "isolation", "disconnected", "missing"],
    "money": ["money", "debt", "rent", "broke", "savings", "financial"],
    "love": ["love", "relationship", "heartbreak", "partner", "dating"],
    "identity": ["identity", "who i am", "self", "becoming", "lost", "purpose"],
    "responsibility": ["responsible", "bills", "adulting", "obligation", "duty"],
    "loss": ["loss", "grief", "death", "miss", "gone", "no longer"],
    "independence": ["independent", "on my own", "moved out", "freedom", "autonomy"],
    "ambition": ["ambition", "dream", "goal", "future", "aspire", "potential"],
    "friendship": ["friend", "friendship", "drift apart", "growing apart"],
    "anxiety": ["anxiety", "stress", "overwhelmed", "worry", "pressure"],
    "nostalgia": ["nostalgia", "remember", "used to", "childhood", "simpler"],
    "freedom": ["free", "freedom", "choice", "escape", "open road"],
    "failure": ["fail", "failure", "mistake", "regret", "wrong turn"],
}

LIFE_STAGE_SIGNALS: dict[str, list[str]] = {
    "teenager": ["high school", "16", "17", "18", "teenager", "prom"],
    "early_twenties": ["22", "23", "24", "college", "graduate", "first job"],
    "mid_twenties": ["25", "26", "27", "28", "quarter life", "late twenties"],
    "thirties": ["30", "31", "32", "turning 30", "30s", "my thirties"],
    "forties_plus": ["40", "midlife", "my forties", "at 45", "looking back"],
}


def classify_themes(tokens: list[str]) -> list[str]:
    """Classify article themes from preprocessed tokens.

    Args:
        tokens: Preprocessed lowercase lemma tokens.

    Returns:
        Theme names with at least two matched keyword signals.
    """
    token_set = set(tokens)
    token_text = " ".join(tokens)
    matched_themes: list[str] = []

    for theme, keywords in THEME_KEYWORDS.items():
        match_count = 0
        for keyword in keywords:
            normalized_keyword = keyword.lower()
            if " " in normalized_keyword:
                if normalized_keyword in token_text:
                    match_count += 1
            elif normalized_keyword in token_set:
                match_count += 1
        if match_count >= 2:
            matched_themes.append(theme)

    return matched_themes


def detect_life_stage(text: str) -> str:
    """Detect the first life-stage signal present in article text.

    Args:
        text: Article title or excerpt text.

    Returns:
        Matched life-stage name, or "unspecified" if no signal is found.
    """
    lowered_text = text.lower()
    for stage, signals in LIFE_STAGE_SIGNALS.items():
        if any(signal in lowered_text for signal in signals):
            return stage
    return "unspecified"
