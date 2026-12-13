"""Checks for breaking substitution by hill climbing on n-gram fitness."""

from __future__ import annotations

import random

import pytest

from app.attacks.hill_climb import break_substitution
from app.ciphers import substitution
from app.ciphers.alphabet import LETTERS
from app.errors import AttackError
from app.logging_setup import Logger
from app.stats.english import English
from app.tuning import MIN_SUBSTITUTION_ACCURACY


def _session(
    messages: tuple[tuple[int, ...], ...], seed: int
) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """Encrypts the session under a key drawn from `seed`: (plain, cipher)."""
    key = list(range(LETTERS))
    random.Random(seed).shuffle(key)
    plain = tuple(s for m in messages for s in m)
    return plain, substitution.encrypt(plain, key)


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_break_substitution_reaches_99_percent(
    english: English,
    messages: tuple[tuple[int, ...], ...],
    log: Logger,
    seed: int,
) -> None:
    # Property: the whole session is recovered without seeing the key.
    plain, cipher = _session(messages, seed)
    # The attack's rng is separate from the one that drew the key.
    result = break_substitution(
        cipher, english, rng=random.Random(1000 + seed), log=log
    )
    hits = sum(a == b for a, b in zip(result.plaintext, plain, strict=True))
    assert hits / len(plain) >= MIN_SUBSTITUTION_ACCURACY
    # The key is the encryption table: decrypting with it gives the plaintext.
    assert substitution.decrypt(cipher, result.key) == result.plaintext


def test_break_substitution_is_repeatable_for_one_rng_seed(
    english: English, messages: tuple[tuple[int, ...], ...], log: Logger
) -> None:
    # Property: the same rng seed gives the same key, text and fitness.
    _, cipher = _session(messages, 1)
    first = break_substitution(cipher, english, rng=random.Random(5), log=log)
    second = break_substitution(cipher, english, rng=random.Random(5), log=log)
    assert first == second


def test_break_substitution_rejects_text_too_short_to_score(
    english: English, log: Logger
) -> None:
    # Property: fewer letters than the n-gram order cannot be scored.
    with pytest.raises(AttackError):
        break_substitution((), english, rng=random.Random(1), log=log)
