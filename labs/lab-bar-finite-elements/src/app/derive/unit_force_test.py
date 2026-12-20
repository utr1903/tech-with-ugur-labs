"""Tests of the unit-force response derivation."""

from __future__ import annotations

import sympy as sp

from app.derive.symbols import ALPHA, EA, EA0, L, X
from app.derive.unit_force import NODE, derive_unit_force_response


def _left(piecewise: sp.Piecewise) -> sp.Expr:
    """The branch of the response for x up to the loaded node."""
    return piecewise.args[0].expr


def test_unit_force_constant_is_piecewise_linear_and_taper_is_not() -> None:
    # Property: constant EA gives zero curvature and a kink at x_i; the taper is curved.
    result = derive_unit_force_response().result
    left = _left(result["constant"])
    assert sp.simplify(sp.diff(left, X, 2)) == 0
    assert sp.simplify(left - X / EA) == 0
    assert result["constant"].args[1].expr == NODE / EA
    curved = _left(result["taper"])
    assert sp.simplify(sp.diff(curved, X, 2)) != 0
    assert sp.simplify(sp.diff(curved, X) - 1 / (EA0 * (1 - ALPHA * X / L))) == 0
    assert curved.subs(X, 0) == 0
    assert not curved.has(sp.I)
