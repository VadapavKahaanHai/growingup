"""Unit tests for ingestion text cleaning helpers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from ingestion.text_cleaner import (
    clean_article_with_error,
    compute_url_hash,
    normalise_text,
    parse_date,
    strip_html,
    truncate_excerpt,
)


def test_strip_html_normal_html() -> None:
    assert strip_html("<p>Hello <strong>world</strong>.</p>") == "Hello  world ."


def test_strip_html_already_clean_text() -> None:
    assert strip_html("Already clean") == "Already clean"


def test_strip_html_empty_string() -> None:
    assert strip_html("") == ""


def test_strip_html_only_tags() -> None:
    assert strip_html("<br><hr>") == ""


def test_normalise_text_utf8_edge_cases() -> None:
    assert normalise_text("caf\udcff e") == "caf e"


def test_normalise_text_multiple_spaces() -> None:
    assert normalise_text("one   two\n\tthree") == "one two three"


def test_normalise_text_url_removal() -> None:
    text = "Read https://example.com and http://example.org now"
    assert normalise_text(text) == "Read and now"


def test_truncate_excerpt_exact_length() -> None:
    assert truncate_excerpt("a" * 10, max_chars=10) == "a" * 10


def test_truncate_excerpt_over_length() -> None:
    result = truncate_excerpt("one two three four", max_chars=13)
    assert result == "one two"
    assert len(result) <= 13


def test_truncate_excerpt_under_length() -> None:
    assert truncate_excerpt("short text", max_chars=50) == "short text"


def test_truncate_excerpt_mid_word_boundary() -> None:
    assert truncate_excerpt("alpha beta gamma", max_chars=12) == "alpha beta"


def test_parse_date_valid_rfc_date() -> None:
    parsed = parse_date("Wed, 01 May 2024 10:00:00 GMT")
    assert parsed is not None
    assert parsed.year == 2024


def test_parse_date_valid_iso_date() -> None:
    parsed = parse_date("2024-05-01T10:00:00+00:00")
    assert parsed is not None
    assert parsed.month == 5


def test_parse_date_unparseable_returns_none() -> None:
    assert parse_date("not a date") is None


def test_compute_url_hash_same_url_same_hash() -> None:
    assert compute_url_hash(" HTTPS://Example.com/Post ") == compute_url_hash(
        "https://example.com/post"
    )


def test_compute_url_hash_different_urls_different_hashes() -> None:
    assert compute_url_hash("https://example.com/a") != compute_url_hash(
        "https://example.com/b"
    )


def _valid_raw_article() -> dict[str, object]:
    """Build a valid raw article fixture."""
    return {
        "post_url": "https://example.com/post",
        "title": "Growing up and becoming myself",
        "author": "Author Name",
        "publication_name": "Example",
        "published_at": "2024-05-01T10:00:00+00:00",
        "excerpt": (
            "This is a long enough personal essay excerpt about becoming an "
            "adult and learning responsibility over time."
        ),
        "tags": ["essay"],
        "feed_url": "https://example.substack.com/feed",
    }


def test_clean_article_valid_article_passes() -> None:
    cleaned, validation_error = clean_article_with_error(_valid_raw_article())
    assert cleaned is not None
    assert validation_error is None
    assert cleaned["url_hash"]
    assert cleaned["excerpt"].startswith("This is a long enough")


def test_clean_article_short_excerpt_returns_none() -> None:
    raw = _valid_raw_article()
    raw["excerpt"] = "Too short."
    cleaned, _validation_error = clean_article_with_error(raw)
    assert cleaned is None


def test_clean_article_with_error_reports_short_excerpt() -> None:
    raw = _valid_raw_article()
    raw["excerpt"] = "Too short."

    cleaned, validation_error = clean_article_with_error(raw)

    assert cleaned is None
    assert validation_error is not None
    assert validation_error["post_url"] == "https://example.com/post"
    assert validation_error["field_name"] == "excerpt"
    assert "usable full_text" in validation_error["expected"]


def test_clean_article_uses_full_text_when_excerpt_is_short() -> None:
    raw = _valid_raw_article()
    raw["excerpt"] = "Too short."
    raw["full_text"] = "This full article body is useful for NLP analysis. " * 20

    cleaned, validation_error = clean_article_with_error(raw)

    assert cleaned is not None
    assert validation_error is None
    assert cleaned["excerpt"].startswith("This full article body")
    assert cleaned["full_text"].startswith("This full article body")


def test_clean_article_keeps_full_text_when_excerpt_is_valid() -> None:
    raw = _valid_raw_article()
    raw["full_text"] = "This full article body is useful for NLP analysis. " * 20

    cleaned, validation_error = clean_article_with_error(raw)

    assert cleaned is not None
    assert validation_error is None
    assert cleaned["excerpt"].startswith("This is a long enough")
    assert cleaned["full_text"].startswith("This full article body")


def test_clean_article_future_date_returns_none() -> None:
    raw = _valid_raw_article()
    raw["published_at"] = (datetime.now(UTC) + timedelta(days=2)).isoformat()
    cleaned, _validation_error = clean_article_with_error(raw)
    assert cleaned is None


def test_clean_article_with_error_reports_future_date() -> None:
    raw = _valid_raw_article()
    raw["published_at"] = (datetime.now(UTC) + timedelta(days=2)).isoformat()

    cleaned, validation_error = clean_article_with_error(raw)

    assert cleaned is None
    assert validation_error is not None
    assert validation_error["field_name"] == "published_at"
    assert validation_error["expected"] == "datetime not in the future"
