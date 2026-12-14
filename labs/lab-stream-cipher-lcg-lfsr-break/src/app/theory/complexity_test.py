"""Checks for the 2L rule and the linear complexity of random bits."""

from __future__ import annotations

from fractions import Fraction
from itertools import product

from app.arith.berlekamp_massey import berlekamp_massey
from app.theory.complexity import (
    _draw_keys,
    below_threshold,
    expected_complexity,
    mean_random_complexity,
    settles_at_2l,
)


def test_expected_complexity_equals_the_average_over_every_string() -> None:
    # Property: for n = 1..10 the formula is the exact mean of Lambda
    # over all 2^n bit strings of length n.
    for n in range(1, 11):
        total = sum(berlekamp_massey(bits).length for bits in product((0, 1), repeat=n))
        assert expected_complexity(n) == Fraction(total, 2**n)


def test_the_complexity_settles_at_2l_for_the_lab_lengths() -> None:
    # Property: for irreducible taps Lambda is L at 2L bits and still L at 4L bits.
    for length in (8, 16, 32):
        assert settles_at_2l(length, 20, seed=5)


def test_one_bit_short_of_2l_often_predicts_the_next_bit_wrongly() -> None:
    # Property: the register found from 2L - 1 bits is wrong sometimes.
    result = below_threshold(16, 1, 100, seed=5)
    assert (result.length, result.missing, result.trials) == (16, 1, 100)
    assert result.wrong > 0


def test_at_2l_bits_the_register_predicts_the_next_bit() -> None:
    # Property: with nothing missing there is no wrong prediction.
    assert below_threshold(16, 0, 100, seed=5).wrong == 0


def test_below_threshold_is_deterministic_for_a_seed() -> None:
    # Property: the same seed gives the same count from independent draws.
    first = below_threshold(8, 2, 50, seed=9)
    _draw_keys.cache_clear()
    assert first == below_threshold(8, 2, 50, seed=9)


def test_mean_random_complexity_is_the_hand_average() -> None:
    # Property: bits 00000000 have Lambda 0 and 00000001 have Lambda 8,
    # so a source alternating between them has mean 4.
    chunks = iter([b"\x00", b"\x01"])

    def entropy(_count: int) -> bytes:
        """Hands out the next prepared byte."""
        return next(chunks)

    assert mean_random_complexity(8, 2, entropy) == 4.0
