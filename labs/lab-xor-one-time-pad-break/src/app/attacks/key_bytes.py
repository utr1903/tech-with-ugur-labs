"""Step 5 of the lecture, the repeating key: the key, one byte at a time.

Once the length L is known, key position j met only the plaintext bytes
at positions j, j + L, j + 2L, ... of every sector, so each position is
a single-byte XOR break over a column pooled from all the sectors.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.attacks.column_solve import best_pad_byte
from app.errors import AttackError
from app.stats.byte_model import ByteModel


def recover_key(sectors: Sequence[bytes], length: int, model: ByteModel) -> bytes:
    """Recovers the key of `length` bytes from the sectors, position by position."""
    if not sectors:
        raise AttackError("there are no sectors to recover a key from")
    if not 1 <= length <= min(len(s) for s in sectors):
        raise AttackError(f"a key length of {length} does not fit in a sector")
    key = bytearray()
    for j in range(length):
        # Column j: every byte the key byte j was XORed with, in all sectors.
        column = b"".join(s[j::length] for s in sectors)
        # k_j = argmax over k of sum log p(c XOR k), as in the column solve
        key.append(best_pad_byte(column, model))
    return bytes(key)
