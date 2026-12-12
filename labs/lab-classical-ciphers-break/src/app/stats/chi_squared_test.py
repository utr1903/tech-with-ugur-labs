"""Checks for the chi-squared distance between counts and a letter model."""

from __future__ import annotations

import pytest

from app.errors import AttackError
from app.stats.chi_squared import chi_squared
from app.stats.frequencies import LetterModel


def test_chi_squared_hand_example() -> None:
    # Property: counts (3, 1), p = (0.5, 0.5): N = 4, E = (2, 2), so
    # chi2 = (3-2)^2/2 + (1-2)^2/2 = 0.5 + 0.5 = 1.0.
    assert chi_squared((3, 1), LetterModel((0.5, 0.5))) == 1.0


def test_chi_squared_zero_for_perfect_fit() -> None:
    # Property: observed counts equal to the expected counts give 0.
    assert chi_squared((2, 6), LetterModel((0.25, 0.75))) == 0.0


def test_zero_probability_letter_never_seen_contributes_nothing() -> None:
    # Property: p = 0 with count 0 adds 0; the other letter is exact.
    assert chi_squared((4, 0), LetterModel((1.0, 0.0))) == 0.0


def test_zero_probability_letter_that_occurs_is_refused() -> None:
    # Property: p = 0 with a non-zero count has no finite distance.
    with pytest.raises(AttackError):
        chi_squared((3, 1), LetterModel((1.0, 0.0)))


def test_length_mismatch_is_refused() -> None:
    # Property: counts and model must cover the same alphabet.
    with pytest.raises(AttackError):
        chi_squared((1, 2, 3), LetterModel((0.5, 0.5)))


def test_all_zero_counts_are_refused() -> None:
    # Property: with no observations the expected counts are all 0.
    with pytest.raises(AttackError):
        chi_squared((0, 0), LetterModel((0.5, 0.5)))
