"""Checks for the index of coincidence and its Vigenere prediction."""

from __future__ import annotations

import random

import pytest

from app.ciphers import shift, substitution
from app.ciphers.alphabet import to_symbols
from app.errors import AttackError
from app.stats.coincidence import expected_index, index_of_coincidence
from app.stats.english import English
from app.tuning import ENGLISH_IC, ENGLISH_IC_TOLERANCE


def test_index_of_coincidence_hand_example() -> None:
    # Property: "AABBC" has counts 2, 2, 1, so
    # kappa = (2*1 + 2*1 + 1*0) / (5*4) = 4/20 = 0.2.
    assert index_of_coincidence(to_symbols("AABBC"), 26) == 0.2


def test_index_is_unchanged_by_shift_and_substitution() -> None:
    # Property: relabelling letters only permutes the counts, so the
    # integer sum, and hence the index, is exactly the same.
    text = to_symbols("THEQUICKBROWNFOXJUMPSOVERTHELAZYDOG")
    pi = list(range(26))
    random.Random(5).shuffle(pi)
    plain = index_of_coincidence(text, 26)
    assert index_of_coincidence(shift.encrypt(text, 11, 26), 26) == plain
    assert index_of_coincidence(substitution.encrypt(text, pi), 26) == plain


def test_index_needs_two_symbols() -> None:
    # Property: a pair of positions needs at least two symbols.
    with pytest.raises(AttackError):
        index_of_coincidence((3,), 26)


def test_expected_index_period_one_is_plain_value() -> None:
    # Property: with L = 1 the formula reduces to kappa_plain itself.
    assert expected_index(1000, 1, 0.0667, 26) == pytest.approx(0.0667)


def test_expected_index_hand_example() -> None:
    # Property: length 5, period 2, kappa 0.1, n 4:
    # (5-2)/(2*4) * 0.1 + (1*5)/(2*4) * 0.25 = 0.0375 + 0.15625 = 0.19375
    assert expected_index(5, 2, 0.1, 4) == pytest.approx(0.19375)


def test_expected_index_falls_towards_uniform_as_period_grows() -> None:
    # Property: longer keys flatten the text towards 1/n.
    values = [expected_index(10_000, p, 0.0667, 26) for p in (1, 2, 4, 8, 16)]
    assert values == sorted(values, reverse=True)
    assert values[-1] > 1 / 26


def test_expected_index_rejects_impossible_period() -> None:
    # Property: the period is between 1 and the text length.
    with pytest.raises(AttackError):
        expected_index(10, 0, 0.0667, 26)
    with pytest.raises(AttackError):
        expected_index(10, 11, 0.0667, 26)


def test_corpus_index_is_english(english: English) -> None:
    # Property: the corpus index matches the textbook value for English.
    assert abs(english.index - ENGLISH_IC) <= ENGLISH_IC_TOLERANCE


def test_expected_index_rejects_a_text_without_pairs() -> None:
    # Property: fewer than two letters has no pair, whatever the period.
    with pytest.raises(AttackError, match="no pair"):
        expected_index(1, 1, 0.0667, 26)
