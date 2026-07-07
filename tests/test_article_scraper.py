"""Unit tests for article body extraction helpers."""

from __future__ import annotations

import responses

from ingestion.article_scraper import extract_article_text, fetch_article_text


def test_extract_article_text_removes_media_and_page_chrome() -> None:
    html = """
    <html>
      <body>
        <header>Navigation</header>
        <article>
          <h1>Growing up in your twenties</h1>
          <p>First paragraph about adulting and finding direction.</p>
          <figure><img src="photo.jpg" alt="media"></figure>
          <p>Second paragraph about identity formation and discipline.</p>
        </article>
        <footer>Footer</footer>
      </body>
    </html>
    """

    text = extract_article_text(html)

    assert "Growing up in your twenties" in text
    assert "identity formation" in text
    assert "Navigation" not in text
    assert "photo.jpg" not in text


@responses.activate
def test_fetch_article_text_returns_clean_body(mocker) -> None:
    mocker.patch("ingestion.article_scraper.time.sleep")
    responses.add(
        responses.GET,
        "https://example.com/robots.txt",
        body="User-agent: *\nAllow: /\n",
        status=200,
    )
    responses.add(
        responses.GET,
        "https://example.com/post",
        body=f"<article><p>{'A useful article paragraph. ' * 30}</p></article>",
        status=200,
    )

    text = fetch_article_text("https://example.com/post")

    assert text is not None
    assert text.startswith("A useful article paragraph")
