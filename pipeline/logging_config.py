"""Shared logging setup for standalone pipeline entry points."""

from __future__ import annotations

import logging

LOG_FORMAT = "%(asctime)s | %(name)s | %(levelname)s | %(message)s"


def configure_logging(level: int = logging.INFO) -> None:
    """Configure process-level logging for command-line pipeline runs."""
    logging.basicConfig(
        format=LOG_FORMAT,
        datefmt="%Y-%m-%d %H:%M:%S",
        level=level,
    )
