"""Checks for estimating the Vigenere key length from ciphertext."""

from __future__ import annotations

import random

import pytest

from app.attacks.key_length import estimate_key_length, pool_columns
from app.ciphers import vigenere
from app.ciphers.alphabet import LETTERS, to_symbols
from app.errors import AttackError
from app.keys.generate import generate_control_key
from app.keys.messages import select_messages
from app.tuning import (
    COLUMN_IC_THRESHOLD,
    CONTROL_LETTERS,
    MAX_KEY_LENGTH,
    MIN_COLUMN_LETTERS,
)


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


def test_thin_columns_that_look_english_by_chance_are_not_trusted(
    messages_text: str,
) -> None:
    # Property: a length whose columns hold too few letters is never confident.
    # Seed 26's control: at L = 16 its 12-letter columns cross the threshold
    # by chance, which used to be reported as a broken one-time key.
    (plain,) = select_messages(
        messages_text, seed=26, cipher="control", count=1, letters=CONTROL_LETTERS
    )
    key = generate_control_key(26, CONTROL_LETTERS)
    cipher = vigenere.encrypt(to_symbols(plain), key, LETTERS)
    estimate = estimate_key_length([cipher], max_length=MAX_KEY_LENGTH)
    assert estimate.length == 16
    assert estimate.column_index[16] >= COLUMN_IC_THRESHOLD
    assert CONTROL_LETTERS < MIN_COLUMN_LETTERS * 16
    assert not estimate.confident


def test_short_text_with_thick_columns_is_still_trusted(
    messages: tuple[tuple[int, ...], ...],
) -> None:
    # Property: 200 letters under a 4-letter key give 50-letter columns, enough.
    key = _random_key(4, seed=4)
    cipher = vigenere.encrypt(messages[0], key, LETTERS)
    estimate = estimate_key_length([cipher], max_length=MAX_KEY_LENGTH)
    assert len(cipher) >= MIN_COLUMN_LETTERS * 4
    assert estimate.length == 4
    assert estimate.confident


def test_key_length_rejects_missing_input() -> None:
    # Property: with no letters, or no candidate length, there is no estimate.
    with pytest.raises(AttackError):
        estimate_key_length([], max_length=MAX_KEY_LENGTH)
    with pytest.raises(AttackError):
        estimate_key_length([(1, 2, 3)], max_length=0)
