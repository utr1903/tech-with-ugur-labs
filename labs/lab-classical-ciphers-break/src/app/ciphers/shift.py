"""The shift (Caesar) cipher over Z_n.

Lecture: step 1 (Caesar over letters, n = 26) and step 4 (the disk
shift over bytes, n = 256). Every symbol moves the same distance k
around a circle of n symbols.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.ciphers.alphabet import check_symbols
from app.errors import CipherError


def _check_key(k: int, n: int) -> None:
    """Raises `CipherError` unless the key k is a symbol of Z_n."""
    # The key is itself an element of Z_n: 0 <= k < n.
    if not 0 <= k < n:
        raise CipherError(f"shift key {k} is outside 0..{n - 1}")


def encrypt(m: Sequence[int], k: int, n: int) -> tuple[int, ...]:
    """Encrypts the symbols `m` by shifting each one k places in Z_n."""
    # Validate before computing so bad input never yields a wrong answer.
    check_symbols(m, n)
    _check_key(k, n)
    # c_i = (m_i + k) mod n
    return tuple((s + k) % n for s in m)


def decrypt(c: Sequence[int], k: int, n: int) -> tuple[int, ...]:
    """Decrypts the symbols `c` by shifting each one k places back."""
    # Same validation as encryption: ciphertext symbols live in Z_n too.
    check_symbols(c, n)
    _check_key(k, n)
    # m_i = (c_i - k) mod n
    return tuple((s - k) % n for s in c)
