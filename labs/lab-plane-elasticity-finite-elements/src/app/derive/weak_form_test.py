"""Tests of the weak-form derivation on a rectangle."""

from __future__ import annotations

import sympy as sp

from app.derive.symbols import DISPLACEMENT, TEST, B
from app.derive.weak_form import bilinear_integrand, derive_weak_form


def test_divergence_theorem_on_the_rectangle_gives_the_traction_term() -> None:
    # Property: the integrated d/dx and d/dz terms equal sum over edges of
    # v_i sigma_ij m_j, and the product rule and symmetry steps leave 0.
    result = derive_weak_form().result
    assert result["boundary_residual"] == 0
    assert result["product_rule_residual"] == 0
    assert result["symmetry_residual"] == 0


def test_bilinear_form_is_symmetric_and_the_result_is_a_and_f() -> None:
    # Property: eps(v) D eps(u) = eps(u) D eps(v), and a, F are integrals times b.
    result = derive_weak_form().result
    swapped = bilinear_integrand(TEST, DISPLACEMENT) - bilinear_integrand(
        DISPLACEMENT, TEST
    )
    assert sp.expand(swapped) == 0
    assert isinstance(result["a"], sp.Integral)
    assert result["a"].function == bilinear_integrand(DISPLACEMENT, TEST) * B
    assert result["F"].has(B)
    assert result["weak_form"] == sp.Eq(result["a"], result["F"])
