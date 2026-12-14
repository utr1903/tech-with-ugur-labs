"""Checks for how often a gcd of difference terms gives the modulus."""

from __future__ import annotations

from math import pi

import pytest

from app.errors import CipherError
from app.generators.lcg import LcgKey
from app.theory.gcd_rate import gap_sentence, gcd_of_terms, gcd_rate, zeta


def test_the_gcd_of_the_terms_is_a_multiple_of_the_modulus() -> None:
    # Property: every term Delta_i * Delta_{i+2} - Delta_{i+1}^2 is a
    # multiple of mu, so their gcd is too.
    key = LcgKey(1664525, 1013904223, 2**32 - 5, 12345)
    assert gcd_of_terms(key, 3) % key.modulus == 0


def test_zeta_matches_the_closed_forms() -> None:
    # Property: zeta(2) = pi^2 / 6 and zeta(4) = pi^4 / 90.
    assert abs(zeta(2) - pi**2 / 6) < 1e-9
    assert abs(zeta(4) - pi**4 / 90) < 1e-9


def test_the_rate_is_deterministic_for_a_seed() -> None:
    # Property: the same seed gives the same count; the prediction is 1 / zeta.
    first = gcd_rate(2, 50, seed=3)
    assert first == gcd_rate(2, 50, seed=3)
    assert first.trials == 50
    assert 0 <= first.exact <= 50
    assert abs(first.predicted - 6 / pi**2) < 1e-9


def test_more_terms_find_the_modulus_more_often() -> None:
    # Property: with the same seed and 500 keys, h = 4 beats h = 2, which
    # a broken g or gcd would not do.
    assert gcd_rate(4, 500, seed=3).exact > gcd_rate(2, 500, seed=3).exact


def test_fewer_than_two_terms_are_refused() -> None:
    # Property: zeta(s) needs s >= 2 and the gcd needs h >= 2 terms.
    with pytest.raises(CipherError):
        zeta(1)
    with pytest.raises(CipherError):
        gcd_rate(1, 10, seed=1)


def test_the_gap_sentence_claims_only_what_the_differences_show() -> None:
    # Property: "below" needs every difference negative, "shrinks" needs
    # strictly smaller sizes; anything else gets a neutral sentence.
    both = gap_sentence([-0.09, -0.04, -0.02])
    assert "below" in both and "shrinks" in both
    only_below = gap_sentence([-0.09, -0.10, -0.02])
    assert "below" in only_below and "shrinks" not in only_below
    neutral = gap_sentence([-0.09, 0.01, -0.02])
    assert "not below" in neutral and "shrinks" not in neutral
