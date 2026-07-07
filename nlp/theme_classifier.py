"""Rule-based theme and life-stage classification."""

from __future__ import annotations

THEME_KEYWORDS: dict[str, list[str]] = {
    "coming-of-age": [
        "coming of age",
        "grow up",
        "growing up",
        "adolescence",
        "childhood",
        "becoming",
        "mature",
    ],
    "adulting": [
        "adulting",
        "responsibility",
        "responsible",
        "bills",
        "chores",
        "rent",
        "obligation",
        "grown up",
    ],
    "growing up in your 20s": [
        "twenties",
        "20s",
        "early twenties",
        "mid twenties",
        "quarter life",
        "22",
        "23",
        "24",
        "25",
    ],
    "facing life challenges": [
        "challenge",
        "struggle",
        "hardship",
        "difficult",
        "survive",
        "overcome",
        "setback",
        "crisis",
    ],
    "identity formation": [
        "identity",
        "who i am",
        "who am i",
        "becoming",
        "self",
        "belonging",
        "reinvent",
        "authentic",
    ],
    "emotional maturity": [
        "emotional",
        "maturity",
        "mature",
        "patience",
        "self awareness",
        "boundaries",
        "regulate",
        "forgive",
    ],
    "financial independence as a young adult": [
        "financial independence",
        "money",
        "salary",
        "rent",
        "debt",
        "savings",
        "budget",
        "broke",
        "paycheck",
    ],
    "navigating relationships and heartbreak": [
        "relationship",
        "heartbreak",
        "dating",
        "love",
        "breakup",
        "partner",
        "romance",
        "attachment",
    ],
    "mental health in early adulthood": [
        "mental health",
        "anxiety",
        "depression",
        "therapy",
        "burnout",
        "stress",
        "lonely",
        "overwhelmed",
    ],
    "finding purpose and direction": [
        "purpose",
        "direction",
        "meaning",
        "calling",
        "future",
        "path",
        "goal",
        "ambition",
    ],
    "first jobs and career anxiety": [
        "first job",
        "career",
        "job",
        "work",
        "office",
        "unemployed",
        "interview",
        "impostor",
        "promotion",
    ],
    "leaving home and homesickness": [
        "leaving home",
        "left home",
        "moved out",
        "homesick",
        "homesickness",
        "family",
        "parents",
        "childhood home",
    ],
    "self-discovery": [
        "self discovery",
        "discover myself",
        "learned about myself",
        "introspection",
        "reflection",
        "inner life",
        "who i became",
    ],
    "building habits and discipline": [
        "habit",
        "discipline",
        "routine",
        "practice",
        "consistency",
        "self control",
        "daily",
        "focus",
    ],
    "lessons learned from failure": [
        "failure",
        "fail",
        "mistake",
        "regret",
        "lesson",
        "learned",
        "wrong turn",
        "rejection",
    ],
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

    return matched_themes or ["self-discovery"]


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
