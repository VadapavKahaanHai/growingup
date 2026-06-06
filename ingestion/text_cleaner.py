"""Text cleaning helpers for RSS article excerpts."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import logging
import re
from typing import Any

from bs4 import BeautifulSoup
from dateutil import parser

from ingestion.feed_registry import RawArticle

logger = logging.getLogger(__name__)

URL_PATTERN = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
WHITESPACE_PATTERN = re.compile(r"\s+")


def strip_html(html_text: str) -> str:
    """Strip HTML tags from a text fragment.

    Args:
        html_text: Raw HTML or plain text.

    Returns:
        Plain text with tags removed and surrounding whitespace stripped.
    """
    if not html_text:
        return ""
    soup = BeautifulSoup(html_text, "html.parser")
    return soup.get_text(separator=" ").strip()


def normalise_text(text: str) -> str:
    """Normalise text encoding, whitespace, and inline URLs.

    Args:
        text: Text to normalise.

    Returns:
        Cleaned text with invalid UTF-8 ignored, URLs removed, and whitespace
        collapsed to single spaces.
    """
    if not text:
        return ""
    normalised = text.encode("utf-8", errors="ignore").decode(
        "utf-8", errors="ignore"
    )
    normalised = URL_PATTERN.sub("", normalised)
    normalised = WHITESPACE_PATTERN.sub(" ", normalised)
    return normalised.strip()


def truncate_excerpt(text: str, max_chars: int = 800) -> str:
    """Truncate excerpt text without cutting through a word.

    Args:
        text: Excerpt text to truncate.
        max_chars: Maximum allowed character count.

    Returns:
        Truncated text at or below max_chars.
    """
    if len(text) <= max_chars:
        return text

    truncated = text[:max_chars].rstrip()
    if " " not in truncated:
        return truncated
    return truncated.rsplit(" ", 1)[0].strip()


def parse_date(raw_date: str) -> datetime | None:
    """Parse a raw feed date into a timezone-aware datetime.

    Args:
        raw_date: Raw date string from the RSS entry.

    Returns:
        A timezone-aware datetime in UTC, or None if parsing fails.
    """
    if not raw_date:
        logger.warning("Could not parse empty publication date.")
        return None

    try:
        parsed = parser.parse(raw_date)
    except (TypeError, ValueError, OverflowError) as exc:
        logger.warning("Could not parse publication date %r: %s", raw_date, exc)
        return None

    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def compute_url_hash(url: str) -> str:
    """Compute the stable deduplication hash for a URL.

    Args:
        url: Article URL.

    Returns:
        First 16 hexadecimal characters of the SHA-256 URL hash.
    """
    cleaned_url = url.lower().strip()
    return hashlib.sha256(cleaned_url.encode("utf-8")).hexdigest()[:16]


def clean_article(raw: dict[str, Any]) -> RawArticle | None:
    """Clean and validate a raw RSS article record.

    Args:
        raw: Raw article dictionary extracted from a feed entry.

    Returns:
        A cleaned article dictionary, or None if validation fails.
    """
    post_url = str(raw.get("post_url") or "").strip()
    if not post_url:
        logger.warning("Skipping article with missing URL.")
        return None

    raw_excerpt = str(raw.get("excerpt") or "")
    excerpt = truncate_excerpt(normalise_text(strip_html(raw_excerpt)))
    if len(excerpt) < 50:
        logger.warning(
            "Skipping article %s: excerpt is shorter than 50 characters.",
            post_url,
        )
        return None

    raw_published_at = str(raw.get("published_at") or "")
    published_at = parse_date(raw_published_at)
    if published_at is None:
        logger.warning("Skipping article %s: invalid publication date.", post_url)
        return None

    now = datetime.now(timezone.utc)
    if published_at > now:
        logger.warning(
            "Skipping article %s: publication date is in the future.",
            post_url,
        )
        return None

    title = normalise_text(strip_html(str(raw.get("title") or "")))
    if not title:
        logger.warning("Skipping article %s: missing title.", post_url)
        return None

    author = raw.get("author")
    cleaned_author = normalise_text(str(author)) if author else None

    return RawArticle(
        post_url=post_url,
        url_hash=compute_url_hash(post_url),
        title=title,
        author=cleaned_author or None,
        publication_name=str(raw.get("publication_name") or "").strip(),
        feed_url=str(raw.get("feed_url") or "").strip(),
        published_at=published_at,
        excerpt=excerpt,
        tags=list(raw.get("tags") or []),
    )
