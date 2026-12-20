"""Lecture step 2: the potential energy and why its minimum is the weak form.

Pi(v) = a(v, v)/2 - F(v). Expanding Pi(u + eta) by bilinearity leaves a
bracket a(u, eta) - F(eta): the weak form, which vanishes at the solution.
"""

from __future__ import annotations

import sympy as sp

from app.derive.model import Derivation, Step
from app.derive.symbols import L, P, X
from app.derive.weak_form import (
    EAX,
    ETA,
    QX,
    U,
    bilinear_form,
    linear_form,
)

PI = sp.Function("Π")


def _energy_parts(w: sp.Expr) -> tuple[sp.Expr, sp.Expr]:
    """Pi(w) as (integrand over 0..L, point term at x = L)."""
    # (16) Pi(w) = a(w, w)/2 - F(w)
    slope = sp.diff(w, X)
    return EAX * slope**2 / 2 - QX * w, -P * w.subs(X, L)


def _remainder() -> sp.Expr:
    """Pi(u+eta) - Pi(u) - bracket - a(eta,eta)/2, as integrand and point term."""
    whole = _energy_parts(U + ETA)
    base = _energy_parts(U)
    cross = (EAX * sp.diff(U, X) * sp.diff(ETA, X) - QX * ETA, -P * ETA.subs(X, L))
    quad = (EAX * sp.diff(ETA, X) ** 2 / 2, sp.Integer(0))
    return sp.expand(
        sum(w - b - c - q for w, b, c, q in zip(whole, base, cross, quad, strict=True))
    )


def derive_potential_energy() -> Derivation:
    """Expansion of Pi(u + eta) into Pi(u), the bracket and a(eta, eta)/2."""
    bracket = bilinear_form(U, ETA) - linear_form(ETA)
    half = sp.Rational(1, 2) * bilinear_form(ETA, ETA)
    energy = sp.Rational(1, 2) * bilinear_form(U, U) - linear_form(U)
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
            (sp.Eq(PI(U + ETA), energy + bracket + half),),
            "Π(u) plus the bracket plus a(η, η)/2.",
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
        result={"bracket": bracket, "remainder": _remainder()},
    )
