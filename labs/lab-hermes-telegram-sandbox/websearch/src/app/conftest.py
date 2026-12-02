"""Shared test fixtures for the whole app."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
import structlog


@pytest.fixture(autouse=True)
def reset_structlog() -> Iterator[None]:
    """Undo configure_logging after each test.

    configure_logging binds stdout as it is at call time; under capsys that
    stream is closed once the test ends, and later tests would write to it.
    """
    yield
    structlog.reset_defaults()
