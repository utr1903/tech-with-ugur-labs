"""Checks for counting the maximal-period tap sets of a short register."""

from __future__ import annotations

from app.theory.lfsr_count import TapCount, count_maximal


def test_maximal_tap_sets_equal_phi_over_length_for_lengths_2_to_8() -> None:
    # Property: stepping every tap set finds phi(2^L - 1) / L maximal ones.
    expected = (1, 2, 2, 6, 6, 18, 16)
    for length, count in zip(range(2, 9), expected, strict=True):
        result = count_maximal(length)
        assert result == TapCount(length, 2 ** (length - 1), count, count)
