"""Step 1 of the lecture, breaking Caesar: trying all 26 keys.

Only 26 keys exist, so the attack decrypts under each one and keeps the
key whose result looks most like English by chi-squared.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.ciphers import shift
from app.ciphers.alphabet import LETTERS
from app.errors import AttackError
from app.stats.chi_squared import chi_squared
from app.stats.frequencies import LetterModel, counts


@dataclass(frozen=True)
class ShiftResult:
    """The recovered shift key and the plaintext it gives."""

    key: int
    plaintext: tuple[int, ...]


def break_shift(c: Sequence[int], model: LetterModel) -> ShiftResult:
    """Recovers the shift key of `c` as the decryption closest to English."""
    # Without ciphertext every key looks equally good.
    if len(c) == 0:
        raise AttackError("cannot break a shift cipher without ciphertext")
    # The key space is tiny, so every key k in 0..25 is tried.
    candidates = [shift.decrypt(c, k, LETTERS) for k in range(LETTERS)]
    # chi2(k) = sum_i (O_i - E_i)^2 / E_i for the counts O under key k
    scores = [chi_squared(counts(text, LETTERS), model) for text in candidates]
    # k_hat = argmin_k chi2(D_k(c)): the smallest distance to English marks
    # the most likely key.
    best = scores.index(min(scores))
    return ShiftResult(key=best, plaintext=candidates[best])
