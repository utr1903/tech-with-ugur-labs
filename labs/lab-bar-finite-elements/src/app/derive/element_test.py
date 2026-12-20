"""Tests tying the symbolic element matrices to the numeric loops."""

from __future__ import annotations

import numpy as np
import pytest
import sympy as sp

from app.cases import CASE_NAMES, CASES
from app.derive.element import (
    derive_load,
    derive_stiffness,
    derive_stiffness_taper,
    element_load_symbolic,
    element_stiffness_symbolic,
)
from app.derive.symbols import ALPHA, EA, EA0, ELL, Q0, X1, L, Q, X
from app.numeric.element import element_load, element_stiffness
from app.numeric.poly import Poly
from app.numeric.quadrature import rule_for

# The offset element of the tie: x_1 = 0.3, l_e = 0.7.
LEFT, RIGHT = 0.3, 1.0


def _as_expr(poly: Poly) -> sp.Expr:
    """The polynomial as a SymPy expression in x with exact coefficients."""
    return sp.Add(*(sp.Rational(c) * X**k for k, c in enumerate(poly.coefficients)))


def _numbers(matrix: sp.Matrix) -> np.ndarray:
    """The matrix with x_1 = 0.3 and l_e = 0.7 put in, as floats."""
    put = {X1: sp.Rational(3, 10), ELL: sp.Rational(7, 10)}
    return np.array(matrix.subs(put).evalf(30).tolist(), dtype=float).squeeze()


@pytest.mark.parametrize("case", CASE_NAMES)
@pytest.mark.parametrize("order", [1, 2])
def test_element_matrices_tie(case: str, order: int) -> None:
    # Property: numeric k_e, f_e on [0.3, 1.0] equal the symbolic ones, 1e-12 rel.
    bar = CASES[case]
    rule = rule_for(order, bar.stiffness, bar.load)
    k = element_stiffness(LEFT, RIGHT, order, bar.stiffness, rule)
    f = element_load(LEFT, RIGHT, order, bar.load, rule)
    k_sym = element_stiffness_symbolic(order, _as_expr(bar.stiffness))
    f_sym = element_load_symbolic(order, _as_expr(bar.load))
    assert np.allclose(k, _numbers(k_sym), rtol=1e-12, atol=0.0)
    assert np.allclose(f, _numbers(f_sym).reshape(-1), rtol=1e-12, atol=0.0)


def _same(found: sp.Matrix, expected: sp.Matrix) -> bool:
    """True when the two matrices are equal as exact expressions."""
    return bool(sp.simplify(found - expected) == sp.zeros(*expected.shape))


def test_stiffness_topics_show_issue_matrices() -> None:
    # Property: the two constant-EA stiffness results are the textbook matrices.
    linear = derive_stiffness(1).result["matrix"]
    assert _same(linear, EA / ELL * sp.Matrix([[1, -1], [-1, 1]]))
    quadratic = derive_stiffness(2).result["matrix"]
    pattern = sp.Matrix([[7, -8, 1], [-8, 16, -8], [1, -8, 7]])
    assert _same(quadratic, EA / (3 * ELL) * pattern)


def test_load_topics_show_issue_vectors() -> None:
    # Property: constant q gives q l_e/2 [1,1], q l_e/6 [1,4,1]; ramp entries sum to it.
    assert _same(derive_load(1).result["constant"], Q * ELL / 2 * sp.Matrix([1, 1]))
    assert _same(derive_load(2).result["constant"], Q * ELL / 6 * sp.Matrix([1, 4, 1]))
    for order in (1, 2):
        ramp = derive_load(order).result["ramp"]
        total = Q0 / L * (X1 * ELL + ELL**2 / 2)
        assert sp.simplify(sum(ramp) - total) == 0


def test_taper_topic_is_mean_stiffness() -> None:
    # Property: the taper element equals EA at the element midpoint over l_e.
    result = derive_stiffness_taper().result
    mean = EA0 * (1 - ALPHA * (X1 + ELL / 2) / L)
    assert sp.simplify(result["mean"] - mean) == 0
    assert _same(result["matrix"], mean / ELL * sp.Matrix([[1, -1], [-1, 1]]))
