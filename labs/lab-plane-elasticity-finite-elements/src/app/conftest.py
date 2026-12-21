"""Suite-wide test setup shared by every test under `app`.

Resets logging between tests and provides the logger fixture.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
import structlog

from app.logging_setup import Logger, get_logger


@pytest.fixture(autouse=True)
def _isolated_structlog() -> Iterator[None]:
    """Gives every test the default structlog setup, before and after."""
    # A test of `__main__` configures structlog against a stdout that
    # pytest closes afterwards; resetting keeps that from reaching the
    # next test, and resetting again keeps this test from leaking.
    structlog.reset_defaults()
    yield
    structlog.reset_defaults()


@pytest.fixture
def log() -> Logger:
    """A logger that is safe to write to inside one test."""
    return get_logger()
