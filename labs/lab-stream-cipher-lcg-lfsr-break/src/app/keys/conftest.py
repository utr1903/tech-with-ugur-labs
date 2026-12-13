"""Fixtures for the key tests: a repeatable stand-in for operating-system bytes."""

from __future__ import annotations

from hashlib import sha256

import pytest

from app.keys.draw import Entropy


def make_entropy(label: str) -> Entropy:
    """Returns a function giving a repeatable byte stream, different per label."""
    counter = 0

    def entropy(count: int) -> bytes:
        """Returns `count` bytes: SHA-256 of the label and a running counter."""
        nonlocal counter
        out = b""
        while len(out) < count:
            out += sha256(f"{label}:{counter}".encode()).digest()
            counter += 1
        return out[:count]

    return entropy


@pytest.fixture
def entropy() -> Entropy:
    """A repeatable entropy source."""
    return make_entropy("test")
