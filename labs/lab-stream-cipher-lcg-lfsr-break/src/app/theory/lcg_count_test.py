"""Checks for counting the full-period LCGs of a small modulus."""

from __future__ import annotations

from app.theory.lcg_count import PeriodCount, count_full_period


def test_modulus_256_has_8192_full_period_pairs_all_predicted() -> None:
    # Property: of 65536 pairs (alpha, beta) exactly the 8192 that meet
    # the Hull-Dobell conditions return to 0 after 2^8 steps and not before.
    assert count_full_period(256) == PeriodCount(65536, 8192, 8192, 0)


def test_a_modulus_with_two_primes_has_no_disagreement() -> None:
    # Property: the theorem also holds for 12 = 2^2 * 3.
    result = count_full_period(12)
    assert result.pairs == 144
    assert result.disagreements == 0
    assert result.full_period == result.predicted > 0
