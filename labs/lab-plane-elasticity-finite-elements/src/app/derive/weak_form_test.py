"""Tests of the weak-form derivation on a rectangle."""

from __future__ import annotations

import sympy as sp

from app.derive.symbols import DISPLACEMENT, LAM, LAM_BAR, MU, TEST, B
from app.derive.tensors import general_tensor, isotropic
from app.derive.weak_form import bilinear_integrand, derive_weak_form


def test_divergence_theorem_on_the_rectangle_gives_the_traction_term() -> None:
    # Property: the integrated d/dx and d/dz terms equal sum over edges of
    # v_i sigma_ij m_j, and the product rule and symmetry steps leave 0.
    result = derive_weak_form().result
    assert result["boundary_residual"] == 0
    assert result["product_rule_residual"] == 0
    assert result["symmetry_residual"] == 0


def test_bilinear_form_is_symmetric_for_isotropic_d_and_the_result_is_a_and_f() -> None:
    # Property: eps(v) D eps(u) = eps(u) D eps(v) for D of (37) with lambda or
    # lambda-bar; a is the integral of the general-D integrand times b.
    for lam in (LAM, LAM_BAR):
        d = isotropic(lam, MU)
        swapped = bilinear_integrand(TEST, DISPLACEMENT, d) - bilinear_integrand(
            DISPLACEMENT, TEST, d
        )
        assert sp.expand(swapped) == 0
    result = derive_weak_form().result
    assert isinstance(result["a"], sp.Integral)
    general = bilinear_integrand(DISPLACEMENT, TEST, general_tensor)
    assert result["a"].function == general * B
    assert not general.has(LAM, MU)
    assert result["F"].has(B)
    assert result["weak_form"] == sp.Eq(result["a"], result["F"])


def test_a_general_d_without_major_symmetry_gives_an_unsymmetric_form() -> None:
    # Property: symmetry of a(u, v) needs D_ijkl = D_klij; a general D breaks it.
    swapped = bilinear_integrand(TEST, DISPLACEMENT) - bilinear_integrand(
        DISPLACEMENT, TEST
    )
    assert sp.expand(swapped) != 0
