"""Curated RSS feed registry for public growing-up narrative sources."""

from __future__ import annotations

from datetime import datetime
from typing import TypedDict


class FeedEntry(TypedDict):
    """Metadata for one RSS feed source."""

    url: str
    publication_name: str
    genre: str
    language: str
    active: bool


class RawArticle(TypedDict, total=False):
    """Cleaned article fields ready for database loading."""

    post_url: str
    url_hash: str
    title: str
    author: str | None
    publication_name: str
    feed_url: str
    published_at: datetime
    excerpt: str
    full_text: str | None
    tags: list[str]


class ValidationErrorRecord(TypedDict):
    """Validation failure fields ready for raw.validation_errors."""

    post_url: str | None
    field_name: str
    expected: str
    actual: str


FEEDS: list[FeedEntry] = [
    {
        "url": "https://moretothat.substack.com/feed",
        "publication_name": "More To That",
        "genre": "personal_essay",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://annehelen.substack.com/feed",
        "publication_name": "Culture Study",
        "genre": "culture_and_identity",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://experimentalhistory.substack.com/feed",
        "publication_name": "Experimental History",
        "genre": "psychology_essay",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://theconvivialsociety.substack.com/feed",
        "publication_name": "The Convivial Society",
        "genre": "technology_and_society",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://askpolly.substack.com/feed",
        "publication_name": "Ask Polly",
        "genre": "advice_and_life_transitions",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://oldster.substack.com/feed",
        "publication_name": "Oldster",
        "genre": "aging_and_life_stage",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://lenny.substack.com/feed",
        "publication_name": "Lenny's Newsletter",
        "genre": "career_and_work",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://theprofile.substack.com/feed",
        "publication_name": "The Profile",
        "genre": "career_and_identity",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://freddiedeboer.substack.com/feed",
        "publication_name": "Freddie deBoer",
        "genre": "culture_and_mental_health",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://jessicadefino.substack.com/feed",
        "publication_name": "The Unpublishable",
        "genre": "identity_and_body_culture",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://drdevonprice.substack.com/feed",
        "publication_name": "Devon Price",
        "genre": "identity_and_mental_health",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://laurathomasphd.substack.com/feed",
        "publication_name": "Can I Have Another Snack?",
        "genre": "mental_health_and_body_image",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://embedded.substack.com/feed",
        "publication_name": "Embedded",
        "genre": "internet_culture",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://internetprincess.substack.com/feed",
        "publication_name": "Internet Princess",
        "genre": "identity_and_culture",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://whyisthisinteresting.substack.com/feed",
        "publication_name": "Why Is This Interesting?",
        "genre": "culture_and_work",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://noahpinion.substack.com/feed",
        "publication_name": "Noahpinion",
        "genre": "career_economics_and_society",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://sashachapin.substack.com/feed",
        "publication_name": "Sasha Chapin",
        "genre": "personal_essay",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://marginalian.substack.com/feed",
        "publication_name": "The Marginalian",
        "genre": "meaning_and_reflection",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://loveandwork.substack.com/feed",
        "publication_name": "Love and Work",
        "genre": "work_and_life",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://smalls.substack.com/feed",
        "publication_name": "Smalls",
        "genre": "personal_essay",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://haleynahman.substack.com/feed",
        "publication_name": "Maybe Baby",
        "genre": "identity_and_relationships",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://theaudacity.substack.com/feed",
        "publication_name": "The Audacity",
        "genre": "personal_essay_and_identity",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://austinkleon.substack.com/feed",
        "publication_name": "Austin Kleon",
        "genre": "creativity_and_work",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://thehonestly.substack.com/feed",
        "publication_name": "Honestly",
        "genre": "culture_and_public_life",
        "language": "en",
        "active": True,
    },
    {
        "url": "https://sarahhaider.substack.com/feed",
        "publication_name": "Hold That Thought",
        "genre": "identity_and_culture",
        "language": "en",
        "active": True,
    },
]

RELEVANCE_KEYWORDS: list[str] = [
    "growing up",
    "adulthood",
    "becoming",
    "coming of age",
    "leaving home",
    "first apartment",
    "quarter life",
    "identity",
    "responsibility",
    "independence",
    "childhood",
    "nostalgia",
    "who i am",
    "who i've become",
    "growing older",
    "life stage",
]
