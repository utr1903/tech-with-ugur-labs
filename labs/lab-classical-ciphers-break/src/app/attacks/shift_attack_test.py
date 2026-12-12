"""Checks for breaking the shift cipher with chi-squared."""

from __future__ import annotations

import pytest

from app.attacks.shift_attack import break_shift
from app.ciphers import shift
from app.ciphers.alphabet import LETTERS
from app.errors import AttackError
from app.stats.english import English


def test_break_shift_recovers_every_key(
    english: English, messages: tuple[tuple[int, ...], ...]
) -> None:
    # Property: for every key k in 1..25 the ciphertext alone gives k back.
    plain = messages[0]
    for k in range(1, LETTERS):
        result = break_shift(shift.encrypt(plain, k, LETTERS), english.letters)
        assert result.key == k
        assert result.plaintext == plain


def test_break_shift_empty_ciphertext_rejected(english: English) -> None:
    # Property: with no letters there is nothing to measure.
    with pytest.raises(AttackError):
        break_shift((), english.letters)
