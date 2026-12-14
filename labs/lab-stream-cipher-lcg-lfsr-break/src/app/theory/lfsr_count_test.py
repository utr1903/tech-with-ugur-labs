"""Checks for counting the maximal-period tap sets of a short register."""

from __future__ import annotations

from app.arith.gf2 import is_irreducible
from app.theory.lfsr_count import TapCount, count_maximal


def test_maximal_tap_sets_equal_phi_over_length_for_lengths_2_to_8() -> None:
    # Property: stepping every tap set finds phi(2^L - 1) / L maximal ones.
    expected = (1, 2, 2, 6, 6, 18, 16)
    for length, count in zip(range(2, 9), expected, strict=True):
        result = count_maximal(length)
        assert result == TapCount(length, 2 ** (length - 1), count, count)


def _irreducible_count(length: int) -> int:
    """Counts T(X) = 1 + ... + X^L of degree `length` that are irreducible."""
    middle = range(1 << (length - 1))
    return sum(is_irreducible((1 << length) | (m << 1) | 1) for m in middle)


def test_irreducible_means_maximal_when_2_to_the_l_minus_1_is_prime() -> None:
    # Property: for L = 2, 3, 5, 7 (2^L - 1 = 3, 7, 31, 127, all prime) the
    # irreducible and the maximal tap sets are equally many (1, 2, 6, 18);
    # for L = 4 (15 = 3 * 5) 3 are irreducible and only 2 are maximal.
    for length, count in ((2, 1), (3, 2), (5, 6), (7, 18)):
        assert _irreducible_count(length) == count_maximal(length).maximal == count
    assert (_irreducible_count(4), count_maximal(4).maximal) == (3, 2)
