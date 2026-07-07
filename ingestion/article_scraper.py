"""Article page fetching and readable text extraction helpers."""

from __future__ import annotations

import logging
import time
from urllib import robotparser
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from ingestion.text_cleaner import normalise_text

logger = logging.getLogger(__name__)

USER_AGENT = "GrowingUpNarratives/1.0 (research NLP project)"
REQUEST_TIMEOUT = (5, 15)
MIN_ARTICLE_TEXT_CHARS = 500
REMOVE_SELECTORS = [
    "script",
    "style",
    "noscript",
    "nav",
    "header",
    "footer",
    "aside",
    "form",
    "button",
    "iframe",
    "figure",
    "picture",
    "img",
    "video",
    "audio",
    "svg",
]


def can_fetch_url(url: str) -> bool:
    """Check whether the project user agent may fetch a URL.

    Args:
        url: Public URL to check against the domain robots.txt.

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


def extract_article_text(html: str) -> str:
    """Extract readable article text from an HTML document.

    Args:
        html: Article page HTML.

    Returns:
        Cleaned plain text with media and page chrome removed.
    """
    soup = BeautifulSoup(html, "html.parser")
    for element in soup.select(",".join(REMOVE_SELECTORS)):
        element.decompose()

    content_node = (
        soup.find("article")
        or soup.find("main")
        or soup.find(attrs={"role": "main"})
        or soup.body
        or soup
    )
    paragraphs = [
        normalise_text(node.get_text(" ", strip=True))
        for node in content_node.find_all(["h1", "h2", "p", "li", "blockquote"])
    ]
    paragraphs = [paragraph for paragraph in paragraphs if paragraph]

    if paragraphs:
        return normalise_text(" ".join(paragraphs))
    return normalise_text(content_node.get_text(" ", strip=True))


def fetch_article_text(url: str) -> str | None:
    """Fetch a public article page and extract readable text.

    Args:
        url: Article URL from the RSS entry.

    Returns:
        Clean article body text, or None when fetching/extraction fails.
    """
    if not can_fetch_url(url):
        return None

    try:
        logger.info("Fetching article body %s.", url)
        response = requests.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        time.sleep(2)
        if response.status_code >= 400:
            logger.warning("Article %s returned HTTP %s.", url, response.status_code)
            return None
    except requests.RequestException as exc:
        logger.warning("Failed to fetch article %s: %s.", url, exc)
        return None

    full_text = extract_article_text(response.text)
    if len(full_text) < MIN_ARTICLE_TEXT_CHARS:
        logger.warning(
            "Article %s produced only %s text characters after extraction.",
            url,
            len(full_text),
        )
        return None
    return full_text
