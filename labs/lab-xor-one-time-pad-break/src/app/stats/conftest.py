"""Shared fixture for the statistics tests: English learned once."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.logging_setup import get_logger
from app.stats.english import English, load_english


@pytest.fixture(scope="session")
def english(statistics_file: Path) -> English:
    """The statistics corpus, learned once per test run."""
    return load_english(statistics_file, log=get_logger())
