"""Database connection management for the Growing Up Narratives pipeline."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import logging
import os

from sqlalchemy import Engine, URL, create_engine, text
from sqlalchemy.engine import Connection
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)

_ENGINE: Engine | None = None


def _get_required_env(name: str) -> str:
    """Read a required environment variable.

    Args:
        name: Environment variable name.

    Returns:
        The environment variable value.

    Raises:
        RuntimeError: If the environment variable is missing or empty.
    """
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def get_engine() -> Engine:
    """Create or return the shared SQLAlchemy engine.

    The engine is configured from PostgreSQL environment variables and uses
    connection pooling suitable for local pipeline and dashboard workloads.

    Returns:
        A pooled SQLAlchemy engine connected to the application database.

    Raises:
        RuntimeError: If any required PostgreSQL environment variable is missing.
    """
    global _ENGINE

    if _ENGINE is not None:
        return _ENGINE

    database_url = URL.create(
        drivername="postgresql+psycopg2",
        username=_get_required_env("POSTGRES_USER"),
        password=_get_required_env("POSTGRES_PASSWORD"),
        host=_get_required_env("POSTGRES_HOST"),
        port=int(_get_required_env("POSTGRES_PORT")),
        database=_get_required_env("POSTGRES_DB"),
    )

    _ENGINE = create_engine(
        database_url,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,
    )
    return _ENGINE


@contextmanager
def get_connection() -> Iterator[Connection]:
    """Yield a database connection inside a managed transaction.

    Commits when the caller exits normally and rolls back if an exception is
    raised inside the context manager.

    Yields:
        An active SQLAlchemy connection.

    Raises:
        SQLAlchemyError: If SQLAlchemy fails while opening or using the connection.
    """
    engine = get_engine()

    with engine.connect() as conn:
        transaction = conn.begin()
        try:
            yield conn
        except SQLAlchemyError:
            transaction.rollback()
            logger.exception("Database transaction failed and was rolled back.")
            raise
        except Exception:
            transaction.rollback()
            logger.exception("Unexpected error during database transaction.")
            raise
        else:
            transaction.commit()


def test_connection() -> bool:
    """Run a simple database health check.

    Returns:
        True when the database responds to SELECT 1, otherwise False.
    """
    try:
        with get_connection() as conn:
            conn.execute(text("SELECT 1")).scalar_one()
        logger.info("Database connection test succeeded.")
        return True
    except SQLAlchemyError:
        logger.exception("Database connection test failed.")
        return False
    except RuntimeError:
        logger.exception("Database connection configuration is incomplete.")
        return False
