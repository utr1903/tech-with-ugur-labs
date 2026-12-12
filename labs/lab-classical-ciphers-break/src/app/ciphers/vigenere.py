"""The Vigenere cipher, a shift whose key repeats.

Lecture: step 3, the disk image of step 4 and the one-time key of
step 5 (the same cipher with L as long as the message). A key of L
symbols is applied in turn, so the shift changes from position to
position and the letter frequencies flatten.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.ciphers.alphabet import check_symbols
from app.errors import CipherError


def _check_inputs(text: Sequence[int], k: Sequence[int], n: int) -> None:
    """Raises `CipherError` for an empty key or any symbol outside Z_n."""
    # With L = 0 the index i mod L is undefined, so there is no cipher.
    if len(k) == 0:
        raise CipherError("a Vigenere key needs at least one symbol")
    # Both the text and every key symbol must be elements of Z_n.
    check_symbols(text, n)
    check_symbols(k, n)


def encrypt(m: Sequence[int], k: Sequence[int], n: int) -> tuple[int, ...]:
    """Encrypts `m` with the repeating key `k` over Z_n."""
    # Validate first so a bad key or symbol never yields a wrong answer.
    _check_inputs(m, k, n)
    # L is the period after which the key repeats.
    length = len(k)
    # c_i = (m_i + k_{i mod L}) mod n
    return tuple((s + k[i % length]) % n for i, s in enumerate(m))


def decrypt(c: Sequence[int], k: Sequence[int], n: int) -> tuple[int, ...]:
    """Decrypts `c` with the repeating key `k` over Z_n."""
    # Ciphertext symbols and key symbols both live in Z_n too.
    _check_inputs(c, k, n)
    # L is the period after which the key repeats.
    length = len(k)
    # m_i = (c_i - k_{i mod L}) mod n
    return tuple((s - k[i % length]) % n for i, s in enumerate(c))
