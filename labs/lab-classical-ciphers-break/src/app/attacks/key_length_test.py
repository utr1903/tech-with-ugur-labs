"""Checks for estimating the Vigenere key length from ciphertext."""

from __future__ import annotations

import random

import pytest

from app.attacks.key_length import estimate_key_length, pool_columns
from app.ciphers import vigenere
from app.ciphers.alphabet import LETTERS
from app.errors import AttackError
from app.tuning import MAX_KEY_LENGTH


def _random_key(length: int, seed: int) -> tuple[int, ...]:
    """Draws a key of `length` symbols from a seeded rng."""
    rng = random.Random(seed)
    return tuple(rng.randrange(LETTERS) for _ in range(length))


def test_pool_columns_group_by_position_within_each_message() -> None:
    # Property: position i of every message goes to column i mod L.
    columns = pool_columns([(0, 1, 2, 3), (4, 5, 6)], 2)
    assert columns == ((0, 2, 4, 6), (1, 3, 5))


def test_key_length_recovered_for_lengths_5_to_12(
    messages: tuple[tuple[int, ...], ...],
) -> None:
    # Property: the smallest length reaching the threshold is the true one.
    for length in range(5, 13):
        key = _random_key(length, seed=length)
        cipher = [vigenere.encrypt(m, key, LETTERS) for m in messages]
        estimate = estimate_key_length(cipher, max_length=MAX_KEY_LENGTH)
        assert estimate.length == length
        assert estimate.confident


def test_key_length_reports_one_value_per_candidate_length(
    messages: tuple[tuple[int, ...], ...],
) -> None:
    # Property: both tables are indexed by candidate length, 0 unused.
    key = _random_key(6, seed=1)
    cipher = [vigenere.encrypt(m, key, LETTERS) for m in messages]
    estimate = estimate_key_length(cipher, max_length=MAX_KEY_LENGTH)
    assert len(estimate.column_index) == MAX_KEY_LENGTH + 1
    assert len(estimate.kasiski_votes) == MAX_KEY_LENGTH + 1


def test_key_length_not_confident_for_one_time_key(
    messages: tuple[tuple[int, ...], ...],
) -> None:
    # Property: a key as long as the message leaves no length English-like.
    cipher = [vigenere.encrypt(messages[0], _random_key(len(messages[0]), 3), LETTERS)]
    estimate = estimate_key_length(cipher, max_length=MAX_KEY_LENGTH)
    assert not estimate.confident


def test_key_length_rejects_missing_input() -> None:
    # Property: with no letters, or no candidate length, there is no estimate.
    with pytest.raises(AttackError):
        estimate_key_length([], max_length=MAX_KEY_LENGTH)
    with pytest.raises(AttackError):
        estimate_key_length([(1, 2, 3)], max_length=0)
