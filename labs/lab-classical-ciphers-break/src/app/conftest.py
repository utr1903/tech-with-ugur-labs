"""Suite-wide test setup shared by every test under `app`.

Resets logging between tests and provides the fixtures the statistics
and attack tests share: a logger, the English model and the sender's
messages.
"""

from __future__ import annotations

import random
from collections.abc import Iterator
from pathlib import Path

import pytest
import structlog

from app.ciphers.alphabet import normalise, to_symbols
from app.logging_setup import Logger, get_logger
from app.settings import load_settings
from app.stats.english import English, load_english
from app.tuning import MESSAGE_COUNT, MESSAGE_LETTERS

# The lab folder, two levels above this file: app -> src -> lab.
_LAB = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def _isolated_structlog() -> Iterator[None]:
    """Gives every test the default structlog setup, before and after."""
    # A test of `__main__` configures structlog against a stdout that
    # pytest closes afterwards; resetting keeps that from reaching the
    # next test, and resetting again keeps this test from leaking.
    structlog.reset_defaults()
    yield
    structlog.reset_defaults()


def _corpus_file(configured: Path, name: str) -> Path:
    """Returns the configured path if it exists, else the lab's own copy."""
    # In the test container the settings point at /app/corpus; on a
    # host checkout that path is absent, so fall back to the repository.
    return configured if configured.exists() else _LAB / "corpus" / name


@pytest.fixture
def log() -> Logger:
    """A logger that is safe to write to inside one test."""
    return get_logger()


@pytest.fixture(scope="session")
def english() -> English:
    """The English model, built once from the statistics corpus."""
    path = _corpus_file(load_settings().statistics_file, "statistics.txt")
    # Built outside any test, so reset structlog before it writes.
    structlog.reset_defaults()
    return load_english(path, log=get_logger())


@pytest.fixture(scope="session")
def messages_text() -> str:
    """The raw text of the sender's messages, never part of the model."""
    path = _corpus_file(load_settings().messages_file, "messages.txt")
    return path.read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def messages(messages_text: str) -> tuple[tuple[int, ...], ...]:
    """One session: MESSAGE_COUNT plaintexts of MESSAGE_LETTERS letters."""
    letters = to_symbols(normalise(messages_text))
    # Cut the text into non-overlapping blocks, so no two messages share
    # a letter, and let a seeded rng choose which blocks the session uses.
    blocks = len(letters) // MESSAGE_LETTERS
    chosen = random.Random(7).sample(range(blocks), MESSAGE_COUNT)
    return tuple(
        letters[b * MESSAGE_LETTERS : (b + 1) * MESSAGE_LETTERS] for b in chosen
    )
