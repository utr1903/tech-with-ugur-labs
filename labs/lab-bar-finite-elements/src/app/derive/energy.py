"""Lecture: virtual work and minimum energy: the potential energy and why its minimum is
the weak form.

Pi(v) = a(v, v)/2 - F(v). Expanding Pi(u + eta) by bilinearity leaves a
bracket a(u, eta) - F(eta): the weak form, which vanishes at the solution.
"""

from __future__ import annotations

import sympy as sp

from app.derive.model import Derivation, Step
from app.derive.symbols import L, X
from app.derive.weak_form import (
    ETA,
    U,
    bilinear_form,
    linear_form,
)

PI = sp.Function("Π")


def _remainder(bracket: sp.Expr) -> sp.Expr:
    """Pi(u+eta) - Pi(u) - bracket - a(eta,eta)/2, with the integrals merged.

    Zero exactly when `bracket` is the first-order term of the expansion.
    """

    # (16) Pi(v) = a(v, v)/2 - F(v)
    def energy(w: sp.Expr) -> sp.Expr:
        """Pi(w) from the two forms."""
        return sp.Rational(1, 2) * bilinear_form(w, w) - linear_form(w)

    gap = sp.expand(
        energy(U + ETA)
        - energy(U)
        - bracket
        - sp.Rational(1, 2) * bilinear_form(ETA, ETA)
    )
    integrand: sp.Expr = sp.Integer(0)
    point: sp.Expr = sp.Integer(0)
    for term in sp.Add.make_args(gap):
        if term.has(sp.Integral):
            coefficient, integral = term.as_independent(sp.Integral, as_Add=False)
            integrand += coefficient * integral.function
        else:
            point += term
    merged = sp.expand(integrand)
    return point if merged == 0 else sp.Integral(merged, (X, 0, L)) + point


def derive_potential_energy() -> Derivation:
    """Expansion of Pi(u + eta) into Pi(u), the bracket and a(eta, eta)/2."""
    bracket = bilinear_form(U, ETA) - linear_form(ETA)
    half = sp.Rational(1, 2) * bilinear_form(ETA, ETA)
    energy = sp.Rational(1, 2) * bilinear_form(U, U) - linear_form(U)
    remainder = _remainder(bracket)
    gap = PI(U + ETA) - PI(U) - sp.Symbol("[a(u, η) - F(η)]") - sp.Symbol("½ a(η, η)")
    steps = (
        Step(
            "The potential energy",
            (
                sp.Eq(
                    PI(sp.Symbol("v")),
                    sp.Rational(1, 2) * sp.Symbol("a(v, v)") - sp.Symbol("F(v)"),
                ),
            ),
            "Strain energy minus the work of the loads.",
        ),
        Step(
            "Put v = u + η, square the slope",
            (
                sp.Eq(
                    sp.diff(U + ETA, X) ** 2,
                    sp.expand(sp.diff(U + ETA, X) ** 2),
                ),
            ),
            "a(·,·) and F(·) are linear in each argument, so the cross term "
            "appears twice and the 1/2 cancels.",
        ),
        Step(
            "Expand Π(u + η)",
            (
                sp.Eq(PI(U), energy),
                sp.Eq(sp.Symbol("bracket"), bracket),
                sp.Eq(sp.Symbol("½ a(η, η)"), half),
            ),
            "Π(u + η) is the sum of these three parts: Π(u), the bracket "
            "a(u, η) - F(η), and a(η, η)/2.",
        ),
        Step(
            "The three parts add up to Π(u + η)",
            (sp.Eq(gap, remainder),),
            "SymPy expands both sides and merges the integrals: the difference "
            "is exactly zero.",
        ),
        Step(
            "The bracket is the weak form",
            (sp.Eq(bracket, 0),),
            "If a(u, η) = F(η) for every η, the first-order change vanishes.",
        ),
        Step(
            "Why a minimum",
            (sp.Eq(PI(U + ETA), PI(U) + half),),
            "a(η, η) is the integral of EA η'² and is positive unless η' = 0, "
            "which η(0) = 0 turns into η = 0: every other function has more "
            "energy.",
        ),
    )
    return Derivation(
        topic="potential-energy",
        title="The potential energy and the weak form",
        steps=steps,
        result={"bracket": bracket, "remainder": remainder, "check": _remainder},
    )
