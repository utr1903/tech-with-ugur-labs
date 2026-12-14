"""Lecture step: bytes as bit strings, the form the LFSR works in.

The most significant bit of byte 0 comes first, the same convention the
keystream uses.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.errors import CipherError


def to_bits(data: bytes) -> tuple[int, ...]:
    """Returns the bits of `data`, most significant bit of byte 0 first."""
    # Byte b contributes (b >> 7), (b >> 6), ..., (b >> 0), each & 1.
    return tuple((byte >> shift) & 1 for byte in data for shift in range(7, -1, -1))


def from_bits(bits: Sequence[int]) -> bytes:
    """Packs bits (most significant first) back into bytes."""
    # Whole bytes only: a partial byte has no value to store.
    if len(bits) % 8 != 0:
        raise CipherError(f"{len(bits)} bits do not fill whole bytes")
    if any(bit not in (0, 1) for bit in bits):
        raise CipherError("a bit must be 0 or 1")
    out = bytearray()
    for start in range(0, len(bits), 8):
        # byte = b_0*128 + b_1*64 + ... + b_7
        value = 0
        for bit in bits[start : start + 8]:
            value = (value << 1) | bit
        out.append(value)
    return bytes(out)
