"""Checks for the repeated-sequence distances and their divisor votes."""

from __future__ import annotations

import pytest

from app.attacks.kasiski import divisor_votes, repeat_distances
from app.ciphers.alphabet import to_symbols
from app.errors import AttackError


def test_kasiski_distances_hand_example() -> None:
    # Property: ABC at positions 0, 5 and 11 gives distances 5, 6 and 11.
    assert set(repeat_distances([to_symbols("ABCXXABCYYYABC")])) == {5, 6, 11}


def test_kasiski_counts_a_long_repeat_once() -> None:
    # Property: a repeat of 6 symbols at one distance votes once, not 4 times.
    assert repeat_distances([to_symbols("ABCDEFXXABCDEF")]) == (8,)


def test_kasiski_never_measures_across_messages() -> None:
    # Property: one trigram in two messages is not a repeat, no distance.
    assert repeat_distances([to_symbols("ABCXY"), to_symbols("QQABC")]) == ()


def test_kasiski_min_length_sets_the_repeat_size() -> None:
    # Property: a two-letter repeat counts only when min_length allows it.
    text = [to_symbols("ABXAB")]
    assert repeat_distances(text) == ()
    assert repeat_distances(text, min_length=2) == (3,)


def test_kasiski_rejects_a_repeat_length_below_one() -> None:
    # Property: a repeat is at least one symbol long.
    with pytest.raises(AttackError):
        repeat_distances([to_symbols("ABAB")], min_length=0)


def test_divisor_votes_count_distances_each_length_divides() -> None:
    # Property: votes[L] counts the distances that L divides; index = L.
    votes = divisor_votes([6, 9, 12], 6)
    assert votes == (0, 3, 2, 3, 1, 0, 2)


def test_divisor_votes_reject_a_maximum_below_one() -> None:
    # Property: there must be at least one candidate length.
    with pytest.raises(AttackError):
        divisor_votes([4], 0)
