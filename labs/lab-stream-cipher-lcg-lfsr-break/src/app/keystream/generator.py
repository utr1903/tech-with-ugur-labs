"""Lecture step: one keystream policy for every generator.

A generator is built from its key, positioned at a byte offset and hands
out the next bytes. The cipher is c = m XOR z with z taken from here.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.errors import CipherError
from app.generators.hashctr import HashKey, hash_bytes
from app.generators.lcg import LcgKey, lcg_bytes
from app.generators.lfsr import LfsrKey, lfsr_bytes

# The scenes of the lecture: an LCG with a public modulus, an LCG with a
# secret one, an LFSR, and the hash-counter control.
FAMILIES = ("lcg", "lcg-secret", "lfsr", "control")

GeneratorKey = LcgKey | LfsrKey | HashKey


@dataclass(frozen=True)
class Take:
    """Keystream bytes together with the offset they start at."""

    offset: int
    key: bytes


def keystream(key: GeneratorKey, offset: int, length: int) -> bytes:
    """Returns `length` keystream bytes starting at byte `offset`."""
    if offset < 0 or length < 0:
        raise CipherError(f"cannot take {length} bytes from position {offset}")
    # Each key type knows its own generator.
    if isinstance(key, LcgKey):
        return lcg_bytes(key, offset, length)
    if isinstance(key, LfsrKey):
        return lfsr_bytes(key, offset, length)
    return hash_bytes(key, offset, length)


def take_next(key: GeneratorKey, used: int, length: int) -> Take:
    """Hands out the next `length` bytes after the `used` bytes already spent."""
    return Take(used, keystream(key, used, length))
