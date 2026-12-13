"""Suite-wide test setup shared by every test under `app`.

Resets logging between tests and provides the fixtures the tests share:
a logger, a silent logger for server threads, the text of the sender's
messages and the paths of the messages file and the sample folder.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path

import pytest
import structlog

from app.logging_setup import Logger, get_logger
from app.settings import load_settings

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


@pytest.fixture
def silent_log() -> Logger:
    """A logger that drops every call and never touches stdout."""
    # Server threads log at moments no test controls: before the program
    # configures logging (the default setup prints to stdout), or after
    # the test has read its captured output. Any such line would land in
    # the output a test asserts on. This logger has no output at all (its
    # sink, ReturnLogger, returns the line instead of printing it), so
    # what a thread does can never reach stdout.
    logger: Logger = structlog.wrap_logger(
        structlog.ReturnLogger(),
        wrapper_class=structlog.make_filtering_bound_logger(logging.CRITICAL),
    )
    return logger


@pytest.fixture(scope="session")
def messages_text() -> str:
    """The raw text of the sender's messages."""
    path = _corpus_file(load_settings().messages_file, "messages.txt")
    return path.read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def messages_file() -> Path:
    """The file the sender's messages are cut from."""
    return _corpus_file(load_settings().messages_file, "messages.txt")


@pytest.fixture(scope="session")
def sample_folder() -> Path:
    """The folder the vault seals."""
    configured = load_settings().sample_dir
    return configured if configured.exists() else _LAB / "sample-folder"
