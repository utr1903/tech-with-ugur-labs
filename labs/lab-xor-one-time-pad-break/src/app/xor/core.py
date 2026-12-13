"""Step 1 of the lecture, XOR: combine two byte strings bit by bit.

XOR is the one operation behind the pad, its misuse and every attack:
applying the same key twice gives the message back.
"""

from __future__ import annotations

from app.errors import CipherError


def xor_bytes(a: bytes, b: bytes) -> bytes:
    """Returns the bytes whose i-th byte is a[i] XOR b[i]."""
    # Every byte needs a partner; silently dropping the tail would hide
    # a key that is too short.
    if len(a) != len(b):
        raise CipherError(f"cannot XOR {len(a)} bytes with {len(b)} bytes")
    # out[i] = a[i] XOR b[i]
    return bytes(x ^ y for x, y in zip(a, b, strict=True))


def xor_cycle(data: bytes, key: bytes) -> bytes:
    """XORs `data` with `key` repeated from its first byte as often as needed."""
    # An empty key has no byte to repeat.
    if not key:
        raise CipherError("the key is empty, so it cannot be repeated")
    # out[i] = data[i] XOR key[i mod len(key)]
    n = len(key)
    return bytes(d ^ key[i % n] for i, d in enumerate(data))
