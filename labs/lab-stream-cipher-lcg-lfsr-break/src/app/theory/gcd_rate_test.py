"""Checks for how often a gcd of difference terms gives the modulus."""

from __future__ import annotations

from math import pi

from app.generators.lcg import LcgKey
from app.theory.gcd_rate import gcd_of_terms, gcd_rate, zeta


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
