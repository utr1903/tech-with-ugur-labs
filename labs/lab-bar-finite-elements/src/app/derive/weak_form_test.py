"""Tests of the weak-form and potential-energy derivations."""

from __future__ import annotations

import sympy as sp

from app.derive.energy import derive_potential_energy
from app.derive.symbols import L, P, X
from app.derive.weak_form import (
    ETA,
    U,
    V,
    bilinear_form,
    derive_weak_form,
    linear_form,
)


def test_weak_form_boundary_term_is_the_end_force() -> None:
    # Property: the boundary term reduces to P v(L) and the result is a(u,v) = F(v).
    result = derive_weak_form().result
    assert result["boundary"] == P * V.subs(X, L)
    assert result["weak_form"] == sp.Eq(bilinear_form(U, V), linear_form(V))


def test_potential_energy_expansion_is_an_identity_for_the_returned_bracket() -> None:
    # Property: the returned bracket makes Pi(u+eta) - Pi(u) - bracket - a/2 exactly 0.
    result = derive_potential_energy().result
    assert result["remainder"] == 0
    assert result["check"](result["bracket"]) == 0


def test_a_flipped_bracket_leaves_a_remainder() -> None:
    # Property: with the sign of the bracket flipped the remainder is not zero.
    result = derive_potential_energy().result
    assert result["check"](-result["bracket"]) != 0
    assert result["check"](bilinear_form(U, ETA)) != 0
