"""Monoalphabetic substitution, a permutation pi of Z_n.

Lecture: step 2. The key is a table pi: symbol x is replaced by pi(x). There are n!
keys, far too many to try, yet the statistics of the language leak.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.ciphers.alphabet import check_symbols
from app.errors import CipherError


def _check_permutation(pi: Sequence[int]) -> None:
    """Raises `CipherError` unless pi is a permutation of 0..n-1."""
    # pi is a bijection on Z_n exactly when its images are 0..n-1 once each.
    if sorted(pi) != list(range(len(pi))):
        raise CipherError("a substitution key must be a permutation of 0..n-1")


def invert(pi: Sequence[int]) -> tuple[int, ...]:
    """Returns the inverse table pi^-1, so that pi^-1(pi(x)) = x."""
    # Only a bijection has an inverse, so refuse anything else up front.
    _check_permutation(pi)
    # One slot per symbol, filled below with the position that maps to it.
    inverse = [0] * len(pi)
    # pi^-1(pi(x)) = x: the image of x becomes the position of x.
    for x, image in enumerate(pi):
        inverse[image] = x
    return tuple(inverse)


def encrypt(m: Sequence[int], pi: Sequence[int]) -> tuple[int, ...]:
    """Encrypts `m` by replacing every symbol x with pi(x)."""
    # The table must be a bijection, and every symbol must be in its domain.
    _check_permutation(pi)
    check_symbols(m, len(pi))
    # c_i = pi(m_i)
    return tuple(pi[s] for s in m)


def decrypt(c: Sequence[int], pi: Sequence[int]) -> tuple[int, ...]:
    """Decrypts `c` by applying the inverse table pi^-1."""
    # invert() validates pi; the ciphertext symbols are checked afterwards.
    inverse = invert(pi)
    check_symbols(c, len(pi))
    # m_i = pi^-1(c_i)
    return tuple(inverse[s] for s in c)
