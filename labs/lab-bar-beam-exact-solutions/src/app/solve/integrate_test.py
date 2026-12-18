"""Checks for integration without a constant (lecture step 4)."""

from __future__ import annotations

import pytest
import sympy as sp

from app.errors import SolveError
from app.solve.integrate import antiderivative
from app.symbols import ALPHA, EA0, L, P, Q, X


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
