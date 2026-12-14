"""Fixtures for the key tests: a repeatable stand-in for operating-system bytes."""

from __future__ import annotations

import pytest

from app.keys.draw import Entropy
from app.keys.testing_entropy import make_entropy

# Other test modules import `make_entropy` from here; the list makes that
# a deliberate export rather than an accident of the import above.
__all__ = ["entropy", "make_entropy"]


@pytest.fixture
def entropy() -> Entropy:
    """A repeatable entropy source."""
    return make_entropy("test")
