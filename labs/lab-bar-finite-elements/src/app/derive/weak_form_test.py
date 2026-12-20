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


def test_potential_energy_bracket_is_the_weak_form() -> None:
    # Property: the first-order term of Pi(u + eta) is a(u,eta) - F(eta).
    bracket = derive_potential_energy().result["bracket"]
    assert bracket == bilinear_form(U, ETA) - linear_form(ETA)


def test_potential_energy_expansion_is_an_identity() -> None:
    # Property: Pi(u+eta) - Pi(u) - bracket - a(eta,eta)/2 expands to exactly 0.
    assert derive_potential_energy().result["remainder"] == 0
