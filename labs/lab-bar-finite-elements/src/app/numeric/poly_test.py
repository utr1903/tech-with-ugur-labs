"""Checks for the polynomial record."""

from __future__ import annotations

from app.numeric.poly import Poly, evaluate


def test_degree_ignores_trailing_zeros() -> None:
    # Property: trailing zero coefficients do not raise the degree; zero poly is 0.
    assert Poly((1.0, 2.0, 0.0, 0.0)).degree == 1
    assert Poly((0.0,)).degree == 0
    assert Poly(()).degree == 0


def test_horner_matches_the_powers() -> None:
    # Property: evaluate gives c0 + c1 x + c2 x^2.
    assert evaluate(Poly((1.0, -2.0, 3.0)), 2.0) == 1.0 - 4.0 + 12.0
