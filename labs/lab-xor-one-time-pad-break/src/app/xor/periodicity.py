"""Periods of a byte sequence: when a key or a block repeats itself.

Lecture: step 5 (a short key of length L cycled over the disk image is
well defined only if the key does not repeat itself, and the zero
padding shows a sector that is the key repeated, whose period is L).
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
