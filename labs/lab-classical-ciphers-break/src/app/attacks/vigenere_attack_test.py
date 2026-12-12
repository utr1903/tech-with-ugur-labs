"""Checks for breaking Vigenere from ciphertext alone."""

from __future__ import annotations

import random

import pytest

from app.attacks.vigenere_attack import break_vigenere
from app.ciphers import vigenere
from app.ciphers.alphabet import LETTERS
from app.errors import AttackError
from app.logging_setup import Logger
from app.stats.english import English


def test_break_vigenere_recovers_key_and_plaintext(
    english: English, messages: tuple[tuple[int, ...], ...], log: Logger
) -> None:
    # Property: key and every plaintext come back from ciphertext only.
    rng = random.Random(11)
    key = tuple(rng.randrange(LETTERS) for _ in range(9))
    cipher = [vigenere.encrypt(m, key, LETTERS) for m in messages]
    result = break_vigenere(cipher, english.letters, log=log)
    assert result.key == key
    assert result.plaintexts == messages
    assert result.estimate.length == 9


def test_break_vigenere_no_messages_rejected(english: English, log: Logger) -> None:
    # Property: with no ciphertext there is nothing to break.
    with pytest.raises(AttackError):
        break_vigenere([], english.letters, log=log)
