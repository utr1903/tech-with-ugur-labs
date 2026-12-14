"""Checks for Euclid, inverses, congruences and Euler's phi."""

from __future__ import annotations

from math import gcd

import pytest

from app.arith.modular import egcd, euler_phi, inverse, solve_congruence
from app.errors import CipherError


def test_egcd_satisfies_bezout_identity() -> None:
    # Property: s*a + t*b = g and g is the non-negative gcd, signs included.
    for a in range(-30, 31):
        for b in range(-30, 31):
            g, s, t = egcd(a, b)
            assert g == gcd(a, b)
            assert s * a + t * b == g


def test_inverse_matches_brute_force_for_every_modulus() -> None:
    # Property: inverse(a, m) is the unique x with a*x = 1 (mod m), and
    # it exists exactly when gcd(a, m) = 1.
    for modulus in range(2, 201):
        for a in range(modulus):
            brute = [x for x in range(modulus) if (a * x) % modulus == 1]
            if gcd(a, modulus) == 1:
                assert [inverse(a, modulus)] == brute
            else:
                assert brute == []
                with pytest.raises(CipherError):
                    inverse(a, modulus)


def test_the_worked_example_of_euclid_and_the_inverse() -> None:
    # Property: -87 * 153 + 52 * 256 = 1, so 153^-1 = -87 = 169 (mod 256);
    # 77^-1 = 133 (mod 256) and 5^-1 = 13 (mod 16).
    assert egcd(153, 256) == (1, -87, 52)
    assert inverse(153, 256) == 169
    assert inverse(77, 256) == 133
    assert inverse(5, 16) == 13


def test_inverse_rejects_a_modulus_below_two() -> None:
    # Property: modulo 0 or 1 there is no inverse to speak of.
    for modulus in (1, 0, -5):
        with pytest.raises(CipherError):
            inverse(1, modulus)


def test_solve_congruence_returns_exactly_the_brute_force_solutions() -> None:
    # Property: x0 + j*step for all j covers every solution and nothing else.
    for modulus in range(1, 41):
        for a in range(modulus):
            for b in range(modulus):
                brute = [x for x in range(modulus) if (a * x) % modulus == b]
                found = solve_congruence(a, b, modulus)
                if not brute:
                    assert found is None
                    continue
                assert found is not None
                x0, step = found
                assert 0 <= x0 < step
                assert step == modulus // gcd(a, modulus)
                assert brute == list(range(x0, modulus, step))


def test_solve_congruence_reduces_a_negative_coefficient() -> None:
    # Property: -3*x = 1 (mod 7) has the same solution as 4*x = 1 (mod 7).
    assert solve_congruence(-3, 1, 7) == solve_congruence(4, 1, 7)


def test_solve_congruence_with_negative_b_or_large_a_matches_brute_force() -> None:
    # Property: b below 0 and a outside [0, modulus) give the same
    # solutions as direct search, e.g. 6*x = -3 (mod 9) has x = 1, 4, 7.
    cases = [(6, -3, 9), (-6, 3, 9), (15, 12, 9), (-4, -10, 14), (25, -1, 7)]
    for a, b, modulus in cases:
        brute = [x for x in range(modulus) if (a * x - b) % modulus == 0]
        found = solve_congruence(a, b, modulus)
        if not brute:
            assert found is None
            continue
        assert found is not None
        x0, step = found
        assert brute == list(range(x0, modulus, step))
    assert solve_congruence(6, -3, 9) == (1, 3)


def test_solve_congruence_rejects_a_modulus_below_one() -> None:
    # Property: a modulus of zero is not a congruence.
    with pytest.raises(CipherError):
        solve_congruence(1, 1, 0)


def test_euler_phi_matches_a_gcd_count() -> None:
    # Property: phi(a) counts the k in 1..a with gcd(k, a) = 1.
    for a in range(1, 201):
        assert euler_phi(a) == sum(1 for k in range(1, a + 1) if gcd(k, a) == 1)


def test_euler_phi_of_a_composite_modulus() -> None:
    # Property: 2^11 - 1 = 23 * 89, so phi = 22 * 88 = 1936.
    assert euler_phi(2**11 - 1) == 1936


def test_euler_phi_rejects_zero() -> None:
    # Property: phi is only defined from 1 upward.
    with pytest.raises(CipherError):
        euler_phi(0)
