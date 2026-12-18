"""Checks for integration without a constant (lecture step 4)."""

from __future__ import annotations

import pytest
import sympy as sp

from app.errors import SolveError
from app.solve.integrate import antiderivative
from app.symbols import ALPHA, CONSTANTS, EA0, L, P, Q, X


def test_polynomial_antiderivative_has_no_constant() -> None:
    # Property: the integral of q x is q x^2 / 2 with nothing added.
    assert sp.simplify(antiderivative(Q * X) - Q * X**2 / 2) == 0


def test_taper_integral_is_real() -> None:
    # Property: the integral of P/(EA_0 (1 - alpha x/L)) has no imaginary unit.
    result = antiderivative(P / (EA0 * (1 - ALPHA * X / L)))
    assert not result.has(sp.I)
    assert result.subs(X, 0) == 0


def test_imaginary_result_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    # Property: an integral that stays imaginary raises SolveError.
    monkeypatch.setattr(sp, "integrate", lambda *_a, **_k: sp.I * X)
    with pytest.raises(SolveError):
        antiderivative(X)


def test_negative_logarithm_without_imaginary_unit_is_flipped() -> None:
    # Property: the integral of 1/(alpha x - L) is ln(L - alpha x)/alpha, real.
    result = antiderivative(1 / (ALPHA * X - L))
    assert not result.has(sp.I)
    assert all(log.args[0].subs(X, 0).is_positive for log in result.atoms(sp.log))
    assert sp.simplify(sp.diff(result, X) - 1 / (ALPHA * X - L)) == 0


def test_taper_with_a_symbolic_constant_is_real() -> None:
    # Property: C_1 / (1 - alpha x / L) integrates to a real antiderivative.
    integrand = (CONSTANTS[0] - Q * X) / (1 - ALPHA * X / L)
    result = antiderivative(integrand)
    assert not result.has(sp.I)
    assert sp.simplify(sp.diff(result, X) - integrand) == 0
