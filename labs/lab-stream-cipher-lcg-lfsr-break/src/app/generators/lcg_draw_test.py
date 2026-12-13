"""Checks for the shared secret-modulus key rule."""

from __future__ import annotations

import random
from math import gcd

import pytest

from app.errors import CipherError
from app.generators.lcg_draw import MAX_MULTIPLIER_DRAWS, draw_secret_lcg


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


def test_a_source_that_never_gives_a_coprime_multiplier_is_stopped() -> None:
    # Property: the coprimality redraw is capped and ends in CipherError.
    calls = 0

    def stuck(n: int) -> int:
        """Gives modulus 2^31 + 1 + 0, then multipliers that share its factor 3."""
        nonlocal calls
        calls += 1
        # n is large only for the modulus draw; the multiplier draws then
        # ask below(mu - 2). Value 1 gives alpha = 3, and 3 divides 2^31 + 1.
        return 0 if n > 2**31 - 5 and calls == 1 else 1

    with pytest.raises(CipherError, match="no multiplier coprime"):
        draw_secret_lcg(stuck)
    assert calls == 1 + MAX_MULTIPLIER_DRAWS
