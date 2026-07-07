"""Unit tests for database loading helpers."""

from __future__ import annotations

from ingestion.db_loader import log_validation_errors


class FakeResult:
    """Minimal SQLAlchemy result stand-in for rowcount assertions."""

    rowcount = 2


class FakeConnection:
    """Capture execute calls without requiring a live database."""

    def __init__(self) -> None:
        """Create an empty capture buffer."""
        self.executed_rows: list[dict[str, str | None]] = []

    def execute(self, _query: object, rows: list[dict[str, str | None]]) -> FakeResult:
        """Capture inserted rows and return a fake rowcount."""
        self.executed_rows.extend(rows)
        return FakeResult()


def test_log_validation_errors_batches_error_rows() -> None:
    conn = FakeConnection()
    validation_errors = [
        {
            "post_url": "https://example.com/a",
            "field_name": "excerpt",
            "expected": "at least 50 characters",
            "actual": "Too short.",
        },
        {
            "post_url": "https://example.com/b",
            "field_name": "published_at",
            "expected": "parseable datetime",
            "actual": "not a date",
        },
    ]

    inserted_count = log_validation_errors(validation_errors, conn)

    assert inserted_count == 2
    assert conn.executed_rows[0]["post_url"] == "https://example.com/a"
    assert conn.executed_rows[0]["error_message"] == (
        "Validation failed for field: excerpt"
    )
