"""Checks for polynomial arithmetic over F_2 (ints, bit j = coefficient of X^j)."""

from __future__ import annotations

import random

import pytest

from app.arith.gf2 import degree, is_irreducible, poly_gcd, poly_mod, poly_mulmod
from app.errors import CipherError


def _clmul(p: int, q: int) -> int:
    """Multiplies two polynomials over F_2 without reducing (carry-less)."""
    out = 0
    while q:
        if q & 1:
            out ^= p
        p <<= 1
        q >>= 1
    return out


def _divides(d: int, p: int) -> bool:
    """Says whether the polynomial d divides p, by plain long division."""
    while p.bit_length() >= d.bit_length():
        p ^= d << (p.bit_length() - d.bit_length())
    return p == 0


def test_degree_of_zero_is_minus_one() -> None:
    # Property: the zero polynomial has degree -1; X^5 + 1 has degree 5.
    assert degree(0) == -1
    assert degree(0b100001) == 5


def test_poly_mod_leaves_a_remainder_of_lower_degree() -> None:
    # Property: p = q*m + r with deg r < deg m, checked by multiplying back.
    rng = random.Random(4)
    for _ in range(200):
        p, m = rng.randrange(1 << 20), rng.randrange(2, 1 << 8)
        r = poly_mod(p, m)
        assert degree(r) < degree(m)
        assert _divides(m, p ^ r)


def test_poly_mod_by_zero_is_refused() -> None:
    # Property: division by the zero polynomial is an error.
    with pytest.raises(CipherError):
        poly_mod(5, 0)


def test_poly_mulmod_matches_multiply_then_reduce() -> None:
    # Property: reducing while multiplying equals multiplying then reducing.
    rng = random.Random(5)
    for _ in range(200):
        p, q = rng.randrange(1 << 12), rng.randrange(1 << 12)
        m = rng.randrange(2, 1 << 9)
        assert poly_mulmod(p, q, m) == poly_mod(_clmul(p, q), m)


def test_poly_gcd_divides_both_and_finds_a_planted_factor() -> None:
    # Property: gcd(f*a, f*b) is divisible by f and divides both inputs.
    rng = random.Random(6)
    for _ in range(100):
        f, a, b = (rng.randrange(2, 1 << 6) for _ in range(3))
        g = poly_gcd(_clmul(f, a), _clmul(f, b))
        assert _divides(g, _clmul(f, a)) and _divides(g, _clmul(f, b))
        assert _divides(f, g)


def test_is_irreducible_agrees_with_trial_division_up_to_degree_ten() -> None:
    # Property: p is irreducible exactly when no polynomial of lower
    # degree (at least 1) divides it.
    for p in range(2, 1 << 11):
        # A proper factor of degree >= 1 exists iff one of degree <= n/2 does.
        candidates = range(2, min(p, 1 << (degree(p) // 2 + 1)))
        brute = not any(_divides(d, p) for d in candidates)
        assert is_irreducible(p) == brute


def test_is_irreducible_accepts_two_large_known_trinomials() -> None:
    # Property: X^127 + X + 1 and X^89 + X^38 + 1 are irreducible.
    assert is_irreducible((1 << 127) | 0b11)
    assert is_irreducible((1 << 89) | (1 << 38) | 1)


def test_is_irreducible_rejects_a_large_reducible_polynomial() -> None:
    # Property: X^127 + 1 is divisible by X + 1.
    assert not is_irreducible((1 << 127) | 1)


def test_is_irreducible_needs_degree_one_or_more() -> None:
    # Property: constants have no irreducibility to test.
    for p in (0, 1):
        with pytest.raises(CipherError):
            is_irreducible(p)
