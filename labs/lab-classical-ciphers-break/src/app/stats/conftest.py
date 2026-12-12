"""Shared fixtures: the English statistics model and the sender's messages."""

from __future__ import annotations

from pathlib import Path

import pytest
import structlog

from app.logging_setup import Logger, get_logger
from app.settings import load_settings
from app.stats.english import English, load_english

# The lab folder, three levels above this file: stats -> app -> src -> lab.
_LAB = Path(__file__).resolve().parents[3]


def _corpus_file(configured: Path, name: str) -> Path:
    """Returns the configured path if it exists, else the lab's own copy."""
    # In the test container the settings point at /app/corpus; on a
    # host checkout that path is absent, so fall back to the repository.
    return configured if configured.exists() else _LAB / "corpus" / name


def _fresh_logger() -> Logger:
    """Returns a logger bound to the stdout of the code under test."""
    # An earlier test may have configured structlog against a stdout
    # that pytest has since closed; start again from the defaults.
    structlog.reset_defaults()
    return get_logger()


@pytest.fixture
def log() -> Logger:
    """A logger that is safe to write to inside one test."""
    return _fresh_logger()


@pytest.fixture(scope="session")
def english() -> English:
    """The English model, built once from the statistics corpus."""
    path = _corpus_file(load_settings().statistics_file, "statistics.txt")
    return load_english(path, log=_fresh_logger())


@pytest.fixture(scope="session")
def messages_text() -> str:
    """The raw text of the sender's messages, never part of the model."""
    path = _corpus_file(load_settings().messages_file, "messages.txt")
    return path.read_text(encoding="utf-8")
