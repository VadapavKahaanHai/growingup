"""Unit tests for RSS fetching helpers."""

from __future__ import annotations

import requests
import responses

from ingestion.feed_registry import FeedEntry
from ingestion.rss_fetcher import (
    check_robots,
    fetch_all_feeds_with_errors,
    fetch_feed_with_errors,
)


def _feed() -> FeedEntry:
    """Build a test feed entry."""
    return {
        "url": "https://example.substack.com/feed",
        "publication_name": "Example",
        "genre": "personal_essay",
        "language": "en",
        "active": True,
    }


def _rss_xml(link: str = "https://example.substack.com/p/test") -> str:
    """Build a minimal RSS feed XML fixture."""
    return f"""
    <rss version="2.0">
      <channel>
        <title>Example</title>
        <item>
          <title>Growing up at work</title>
          <link>{link}</link>
          <author>writer@example.com</author>
          <pubDate>Wed, 01 May 2024 10:00:00 GMT</pubDate>
          <category>career</category>
          <description>
            This excerpt is long enough to pass validation and describes
            growing up through career changes and responsibility.
          </description>
        </item>
      </channel>
    </rss>
    """


@responses.activate
def test_fetch_feed_extracts_expected_fields(mocker) -> None:
    mocker.patch("ingestion.rss_fetcher.check_robots", return_value=True)
    mocker.patch(
        "ingestion.rss_fetcher.fetch_article_text",
        return_value=(
            "This full article body is long enough for local NLP analysis. " * 20
        ),
    )
    mocker.patch("ingestion.rss_fetcher.time.sleep")
    responses.add(responses.GET, _feed()["url"], body=_rss_xml(), status=200)

    articles, validation_errors = fetch_feed_with_errors(_feed())

    assert len(articles) == 1
    assert validation_errors == []
    assert articles[0]["title"] == "Growing up at work"
    assert articles[0]["post_url"] == "https://example.substack.com/p/test"
    assert articles[0]["publication_name"] == "Example"
    assert articles[0]["full_text"].startswith("This full article body")
    assert articles[0]["tags"] == ["career"]


@responses.activate
def test_fetch_feed_404_returns_empty_list(mocker, caplog) -> None:
    mocker.patch("ingestion.rss_fetcher.check_robots", return_value=True)
    mocker.patch("ingestion.rss_fetcher.fetch_article_text")
    mocker.patch("ingestion.rss_fetcher.time.sleep")
    responses.add(responses.GET, _feed()["url"], status=404)

    articles, validation_errors = fetch_feed_with_errors(_feed())

    assert articles == []
    assert validation_errors == []
    assert "returned HTTP 404" in caplog.text


@responses.activate
def test_fetch_feed_network_timeout_returns_empty_list(mocker, caplog) -> None:
    mocker.patch("ingestion.rss_fetcher.check_robots", return_value=True)
    mocker.patch("ingestion.rss_fetcher.fetch_article_text")
    mocker.patch("ingestion.rss_fetcher.time.sleep")
    responses.add(
        responses.GET,
        _feed()["url"],
        body=requests.exceptions.ConnectTimeout("timeout"),
    )

    articles, validation_errors = fetch_feed_with_errors(_feed())

    assert articles == []
    assert validation_errors == []
    assert "Failed to fetch feed" in caplog.text


def test_fetch_all_feeds_with_errors_deduplicates_url_hashes(mocker) -> None:
    feed_one = _feed()
    feed_two = {**_feed(), "url": "https://other.substack.com/feed"}
    article = {
        "post_url": "https://example.substack.com/p/test",
        "url_hash": "samehash",
        "title": "Test",
        "published_at": None,
        "excerpt": "Long enough excerpt for this direct deduplication test.",
        "tags": [],
    }
    mocker.patch(
        "ingestion.rss_fetcher.fetch_feed_with_errors",
        side_effect=[
            ([article], []),
            ([{**article, "title": "Duplicate"}], []),
        ],
    )

    articles, validation_errors = fetch_all_feeds_with_errors([feed_one, feed_two])

    assert len(articles) == 1
    assert articles[0]["title"] == "Test"
    assert validation_errors == []


def test_fetch_all_feeds_with_errors_keeps_validation_errors(mocker) -> None:
    feed_one = _feed()
    feed_two = {**_feed(), "url": "https://other.substack.com/feed"}
    article = {
        "post_url": "https://example.substack.com/p/test",
        "url_hash": "samehash",
        "title": "Test",
        "published_at": None,
        "excerpt": "Long enough excerpt for this direct deduplication test.",
        "tags": [],
    }
    validation_error = {
        "post_url": "https://example.substack.com/p/bad",
        "field_name": "excerpt",
        "expected": "at least 50 characters",
        "actual": "Too short.",
    }
    mocker.patch(
        "ingestion.rss_fetcher.fetch_feed_with_errors",
        side_effect=[
            ([article], [validation_error]),
            ([{**article, "title": "Duplicate"}], []),
        ],
    )

    articles, validation_errors = fetch_all_feeds_with_errors([feed_one, feed_two])

    assert len(articles) == 1
    assert articles[0]["title"] == "Test"
    assert validation_errors == [validation_error]


@responses.activate
def test_fetch_feed_with_errors_returns_rejected_record(mocker) -> None:
    mocker.patch("ingestion.rss_fetcher.check_robots", return_value=True)
    mocker.patch("ingestion.rss_fetcher.fetch_article_text", return_value=None)
    mocker.patch("ingestion.rss_fetcher.time.sleep")
    responses.add(
        responses.GET,
        _feed()["url"],
        body="""
        <rss version="2.0">
          <channel>
            <item>
              <title>Growing up at work</title>
              <link>https://example.substack.com/p/bad</link>
              <pubDate>Wed, 01 May 2024 10:00:00 GMT</pubDate>
              <description>Short.</description>
            </item>
          </channel>
        </rss>
        """,
        status=200,
    )

    articles, validation_errors = fetch_feed_with_errors(_feed())

    assert articles == []
    assert len(validation_errors) == 1
    assert validation_errors[0]["field_name"] == "excerpt"


@responses.activate
def test_check_robots_disallow_returns_false() -> None:
    responses.add(
        responses.GET,
        "https://example.substack.com/robots.txt",
        body="User-agent: *\nDisallow: /feed\n",
        status=200,
    )

    assert check_robots("https://example.substack.com/feed") is False
