"""Checks for the shared secret-modulus key rule."""

from __future__ import annotations

import random
from math import gcd

from app.generators.lcg_draw import draw_secret_lcg


def test_the_rule_gives_a_coprime_multiplier_below_a_wide_modulus() -> None:
    # Property: 2^31 < mu < 2^32, 2 <= alpha < mu, gcd(alpha, mu) = 1.
    rng = random.Random(5)
    for _ in range(200):
        key = draw_secret_lcg(rng.randrange)
        assert 2**31 < key.modulus < 2**32
        assert 2 <= key.multiplier < key.modulus
        assert gcd(key.multiplier, key.modulus) == 1


def test_the_rule_is_repeatable_for_one_source() -> None:
    # Property: the same source of integers gives the same key.
    first = draw_secret_lcg(random.Random(9).randrange)
    assert first == draw_secret_lcg(random.Random(9).randrange)
