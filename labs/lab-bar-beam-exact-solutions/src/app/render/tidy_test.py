"""Checks for the handbook display form."""

from __future__ import annotations

import sympy as sp

from app.render.tidy import tidy
from app.symbols import ALPHA, EA, EA0, EI, Q0, L, P, Q, X


def test_tidy_gives_handbook_form() -> None:
    # Property: the bending deflection reads P x^2 (3L - x) / (6 EI).
    result = tidy(-P * X**2 * (-3 * L + X) / (6 * EI))
    assert str(result) == "P*x**2*(3*L - x)/(6*EI)"


def test_tidy_never_changes_the_value() -> None:
    # Property: the difference between tidy(e) and e simplifies to exactly 0.
    expressions = [
        Q * X * (-L + X) * (-(L**2) - L * X + X**2) / (24 * EI),
        -Q * (-L + X) * (-L + 4 * X) / 8,
        -Q0 * X * (-L + X) * (L + X) / (6 * EA * L),
        -Q * (-L + X) ** 2 / 2,
    ]
    for expr in expressions:
        assert sp.simplify(tidy(expr) - expr) == 0


def test_tidy_leaves_a_logarithm_alone() -> None:
    # Property: an expression that is not rational in x is returned unchanged.
    expr = -(P * L / (EA0 * ALPHA)) * sp.log(1 - ALPHA * X / L)
    assert tidy(expr) == expr


def test_tidy_leaves_a_non_polynomial_constant_alone() -> None:
    # Property: sqrt(L) x cannot be factored as a polynomial and is returned as is.
    expr = sp.sqrt(L) * X / EI
    assert tidy(expr) == expr
