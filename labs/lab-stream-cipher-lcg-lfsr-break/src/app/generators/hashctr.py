"""Lecture step: the control, the keystream both solvers are aimed at for comparison.

What they return on it is measured and printed; nothing more is claimed.

Block j is SHA-256(secret || j as 8 bytes, big-endian); the keystream is
the blocks in order, 32 bytes each.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

from app.errors import CipherError

BLOCK_BYTES = 32


@dataclass(frozen=True)
class HashKey:
    """The secret of the control generator."""

    secret: bytes  # 32 bytes

    def __post_init__(self) -> None:
        """Refuses a secret that is not exactly one block long."""
        if len(self.secret) != BLOCK_BYTES:
            raise CipherError(f"the secret must be {BLOCK_BYTES} bytes")


def hash_bytes(key: HashKey, offset: int, length: int) -> bytes:
    """Returns keystream bytes offset .. offset+length-1."""
    if offset < 0 or length < 0:
        raise CipherError(f"cannot take {length} bytes from position {offset}")
    if length == 0:
        return b""
    # Hash every block the slice touches, then cut the slice out of them.
    first = offset // BLOCK_BYTES
    last = (offset + length - 1) // BLOCK_BYTES
    data = b"".join(
        sha256(key.secret + j.to_bytes(8, "big")).digest()
        for j in range(first, last + 1)
    )
    start = offset - first * BLOCK_BYTES
    return data[start : start + length]
