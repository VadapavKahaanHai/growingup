"""RSS fetching and extraction for registered public feeds."""

from __future__ import annotations

import logging
import time
from typing import Any
from urllib import robotparser
from urllib.parse import urljoin, urlparse

import feedparser
import requests

from ingestion.article_scraper import fetch_article_text
from ingestion.feed_registry import FEEDS, FeedEntry, RawArticle, ValidationErrorRecord
from ingestion.text_cleaner import clean_article_with_error

logger = logging.getLogger(__name__)

USER_AGENT = "GrowingUpNarratives/1.0 (research project)"
REQUEST_TIMEOUT = (5, 15)


def check_robots(url: str) -> bool:
    """Check whether the project user agent may fetch a URL.

    Args:
        url: Feed URL to check against the domain's robots.txt.

    Returns:
        True if fetching is allowed or robots.txt cannot be read, otherwise False.
    """
    parsed_url = urlparse(url)
    robots_url = urljoin(f"{parsed_url.scheme}://{parsed_url.netloc}", "/robots.txt")
    robots = robotparser.RobotFileParser()
    robots.set_url(robots_url)

    try:
        response = requests.get(
            robots_url,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        if response.status_code >= 400:
            logger.warning(
                "Could not read robots.txt for %s: HTTP %s.",
                url,
                response.status_code,
            )
            return True
        robots.parse(response.text.splitlines())
    except requests.RequestException as exc:
        logger.warning("Could not read robots.txt for %s: %s.", url, exc)
        return True

    allowed = robots.can_fetch(USER_AGENT, url)
    if not allowed:
        logger.warning("Robots.txt disallows fetching %s.", url)
    return allowed


def _extract_tags(entry: Any) -> list[str]:
    """Extract normalized tag terms from a feedparser entry.

    Args:
        entry: A feedparser entry object.

    Returns:
        A list of tag terms.
    """
    tags = []
    for tag in getattr(entry, "tags", []) or []:
        term = tag.get("term") if isinstance(tag, dict) else getattr(tag, "term", None)
        if term:
            tags.append(str(term).strip())
    return tags


def _entry_to_raw_dict(entry: Any, feed: FeedEntry) -> dict[str, Any]:
    """Convert one feedparser entry into the raw article shape.

    Args:
        entry: A feedparser entry object.
        feed: Feed metadata from the registry.

    Returns:
        Raw article fields before cleaning.
    """
    post_url = str(getattr(entry, "link", "") or "")
    return {
        "post_url": post_url,
        "title": str(getattr(entry, "title", "") or ""),
        "author": getattr(entry, "author", None),
        "publication_name": feed["publication_name"],
        "published_at": str(
            getattr(entry, "published", None) or getattr(entry, "updated", None) or ""
        ),
        "excerpt": str(
            getattr(entry, "summary", None) or getattr(entry, "description", None) or ""
        ),
        "full_text": fetch_article_text(post_url) if post_url else None,
        "tags": _extract_tags(entry),
        "feed_url": feed["url"],
    }


def fetch_feed_with_errors(
    feed: FeedEntry,
) -> tuple[list[RawArticle], list[ValidationErrorRecord]]:
    """Fetch, parse, clean, and validate articles from one RSS feed.

    Args:
        feed: Registered feed metadata.

    Returns:
        Cleaned article records and validation errors extracted from the feed.
    """
    feed_url = feed["url"]
    if not check_robots(feed_url):
        return [], []

    try:
        logger.info("Fetching RSS feed %s.", feed_url)
        response = requests.get(
            feed_url,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        time.sleep(2)
        if response.status_code >= 400:
            logger.warning("Feed %s returned HTTP %s.", feed_url, response.status_code)
            return [], []
        parsed_feed = feedparser.parse(response.content)
    except (requests.RequestException, OSError, ValueError) as exc:
        logger.warning("Failed to fetch feed %s: %s.", feed_url, exc)
        return [], []

    status = getattr(parsed_feed, "status", None)
    if status and int(status) >= 400:
        logger.warning("Feed %s returned HTTP %s.", feed_url, status)
        return [], []

    if getattr(parsed_feed, "bozo", False):
        logger.warning(
            "Feed %s parsed with warnings: %s.",
            feed_url,
            getattr(parsed_feed, "bozo_exception", "unknown parser warning"),
        )

    articles: list[RawArticle] = []
    validation_errors: list[ValidationErrorRecord] = []
    for entry in getattr(parsed_feed, "entries", []) or []:
        cleaned, validation_error = clean_article_with_error(
            _entry_to_raw_dict(entry, feed)
        )
        if cleaned is not None:
            articles.append(cleaned)
        elif validation_error is not None:
            validation_errors.append(validation_error)

    logger.info(
        "Fetched %s valid articles from %s; rejected=%s.",
        len(articles),
        feed_url,
        len(validation_errors),
    )
    return articles, validation_errors


def fetch_all_feeds_with_errors(
    feeds: list[FeedEntry] | None = None,
) -> tuple[list[RawArticle], list[ValidationErrorRecord]]:
    """Fetch all active feeds with valid records and validation errors.

    Args:
        feeds: Optional feed list. Defaults to all active registry entries.

    Returns:
        Deduplicated cleaned article records and validation errors.
    """
    selected_feeds = feeds if feeds is not None else FEEDS
    active_feeds = [feed for feed in selected_feeds if feed["active"]]

    articles_by_hash: dict[str, RawArticle] = {}
    validation_errors: list[ValidationErrorRecord] = []
    total_fetched = 0

    for feed in active_feeds:
        feed_articles, feed_errors = fetch_feed_with_errors(feed)
        total_fetched += len(feed_articles)
        validation_errors.extend(feed_errors)
        for article in feed_articles:
            articles_by_hash.setdefault(article["url_hash"], article)

    deduplicated = list(articles_by_hash.values())
    logger.info(
        "Fetched %s valid articles from %s active feeds; %s remained after "
        "deduplication; validation_errors=%s.",
        total_fetched,
        len(active_feeds),
        len(deduplicated),
        len(validation_errors),
    )
    return deduplicated, validation_errors
