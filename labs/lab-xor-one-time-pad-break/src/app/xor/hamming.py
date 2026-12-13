"""Step 5 of the lecture, the repeating key: Hamming distance.

The number of bits in which two byte strings differ is how the attack
tells prose from random bytes without knowing the key.
"""

from __future__ import annotations

from app.errors import CipherError
from app.xor.core import xor_bytes


def weight(u: bytes) -> int:
    """Returns wt(u), the number of bits set to 1 in `u`."""
    # wt(u) = sum over bytes of the number of 1 bits in that byte
    return sum(byte.bit_count() for byte in u)


def hamming(a: bytes, b: bytes) -> int:
    """Returns d_H(a, b) = wt(a XOR b), the number of differing bits."""
    # Distance is only defined between equal lengths; refuse early so
    # the message names the distance, not the XOR.
    if len(a) != len(b):
        raise CipherError(f"cannot compare {len(a)} bytes with {len(b)} bytes")
    # d_H(a, b) = wt(a XOR b)
    return weight(xor_bytes(a, b))
