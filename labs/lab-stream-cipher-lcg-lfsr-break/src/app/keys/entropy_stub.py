"""Test support: a repeatable stand-in for operating-system random bytes.

Not part of any lecture step. Tests of key drawing and of the report hand
this to the functions that take an `entropy` argument, so a run can be
repeated byte for byte.
"""

from __future__ import annotations

from hashlib import sha256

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
