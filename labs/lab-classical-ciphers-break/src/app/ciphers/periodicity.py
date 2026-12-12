"""Periods of a byte sequence: when a key or a block repeats itself.

Used by key generation (a key must not repeat itself) and by the
disk attack on Vigenere (a repeated key shows its length as a period).
"""

from __future__ import annotations

from app.errors import AttackError


def smallest_period(block: bytes) -> int:
    """Returns the smallest p >= 1 with block[i] == block[i - p] for i >= p."""
    # A period of an empty block is meaningless.
    if len(block) == 0:
        raise AttackError("an empty block has no period")
    # Shifting the block by p must line it up with itself; a trailing
    # partial repetition is allowed. p = len(block) always works, so the
    # search ends.
    return next(p for p in range(1, len(block) + 1) if block[p:] == block[:-p])
