"""Text cleaning helpers for RSS article excerpts."""

from __future__ import annotations

import hashlib
import logging
import re
from datetime import UTC, datetime
from typing import Any

from bs4 import BeautifulSoup
from dateutil import parser

from ingestion.feed_registry import RawArticle, ValidationErrorRecord

logger = logging.getLogger(__name__)

URL_PATTERN = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
WHITESPACE_PATTERN = re.compile(r"\s+")
MIN_EXCERPT_CHARS = 50
MIN_FULL_TEXT_CHARS = 500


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
    normalised = text.encode("utf-8", errors="ignore").decode("utf-8", errors="ignore")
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
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def compute_url_hash(url: str) -> str:
    """Compute the stable deduplication hash for a URL.

    Args:
        url: Article URL.

    Returns:
        First 16 hexadecimal characters of the SHA-256 URL hash.
    """
    cleaned_url = url.lower().strip()
    return hashlib.sha256(cleaned_url.encode("utf-8")).hexdigest()[:16]


def _validation_error(
    field_name: str,
    post_url: str | None,
    expected: str,
    actual: str,
) -> ValidationErrorRecord:
    """Build a validation error record for raw.validation_errors."""
    return ValidationErrorRecord(
        post_url=post_url,
        field_name=field_name,
        expected=expected,
        actual=actual,
    )


def clean_article_with_error(
    raw: dict[str, Any],
) -> tuple[RawArticle | None, ValidationErrorRecord | None]:
    """Clean and validate a raw RSS article record.

    Args:
        raw: Raw article dictionary extracted from a feed entry.

    Returns:
        A tuple containing a cleaned article dictionary when validation passes,
        or one validation error record when validation fails.
    """
    post_url = str(raw.get("post_url") or "").strip()
    if not post_url:
        logger.warning("Skipping article with missing URL.")
        return None, _validation_error(
            "post_url",
            None,
            "valid non-empty URL",
            "",
        )

    raw_full_text = str(raw.get("full_text") or "")
    full_text = normalise_text(strip_html(raw_full_text)) or None

    raw_excerpt = str(raw.get("excerpt") or "")
    excerpt = truncate_excerpt(normalise_text(strip_html(raw_excerpt)))
    if len(excerpt) < MIN_EXCERPT_CHARS and full_text:
        excerpt = truncate_excerpt(full_text)

    has_useful_excerpt = len(excerpt) >= MIN_EXCERPT_CHARS
    has_useful_full_text = bool(full_text and len(full_text) >= MIN_FULL_TEXT_CHARS)
    if not has_useful_excerpt and not has_useful_full_text:
        logger.warning(
            "Skipping article %s: excerpt is shorter than %s characters and "
            "full text is unavailable or too short.",
            post_url,
            MIN_EXCERPT_CHARS,
        )
        return None, _validation_error(
            "excerpt",
            post_url,
            f"at least {MIN_EXCERPT_CHARS} characters or usable full_text",
            f"excerpt_length={len(excerpt)}, full_text_length={len(full_text or '')}",
        )

    raw_published_at = str(raw.get("published_at") or "")
    published_at = parse_date(raw_published_at)
    if published_at is None:
        logger.warning("Skipping article %s: invalid publication date.", post_url)
        return None, _validation_error(
            "published_at",
            post_url,
            "parseable datetime",
            raw_published_at,
        )

    now = datetime.now(UTC)
    if published_at > now:
        logger.warning(
            "Skipping article %s: publication date is in the future.",
            post_url,
        )
        return None, _validation_error(
            "published_at",
            post_url,
            "datetime not in the future",
            published_at.isoformat(),
        )

    title = normalise_text(strip_html(str(raw.get("title") or "")))
    if not title:
        logger.warning("Skipping article %s: missing title.", post_url)
        return None, _validation_error(
            "title",
            post_url,
            "non-empty title",
            "",
        )

    author = raw.get("author")
    cleaned_author = normalise_text(str(author)) if author else None

    return (
        RawArticle(
            post_url=post_url,
            url_hash=compute_url_hash(post_url),
            title=title,
            author=cleaned_author or None,
            publication_name=str(raw.get("publication_name") or "").strip(),
            feed_url=str(raw.get("feed_url") or "").strip(),
            published_at=published_at,
            excerpt=excerpt,
            full_text=full_text,
            tags=list(raw.get("tags") or []),
        ),
        None,
    )
