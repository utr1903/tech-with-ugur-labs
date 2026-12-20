"""Lecture: the weak form: from the strong form to the weak form.

Multiply the equilibrium equation by a test function, integrate, integrate
by parts. u, v and the stiffness are left as undefined functions, so the
steps hold for any bar; only the supports (v(0) = 0, N(L) = P) are used.
"""

from __future__ import annotations

import sympy as sp

from app.derive.model import Derivation, Step
from app.derive.symbols import L, P, X

U = sp.Function("u")(X)  # the displacement
V = sp.Function("v")(X)  # the test function
ETA = sp.Function("η")(X)  # a perturbation, used in the energy proof
EAX = sp.Function("EA")(X)  # the axial stiffness, any function of x
QX = sp.Function("q")(X)  # the distributed load, any function of x
NX = sp.Function("N")(X)  # the normal force N = EA u'


def bilinear_form(u: sp.Expr, v: sp.Expr) -> sp.Expr:
    """a(u, v) = integral of EA u' v' dx, as in (15)."""
    # (15) a(u, v) = integral from 0 to L of EA u' v' dx
    return sp.Integral(EAX * sp.diff(u, X) * sp.diff(v, X), (X, 0, L))


def linear_form(v: sp.Expr) -> sp.Expr:
    """F(v) = integral of q v dx + P v(L), as in (15)."""
    # (15) F(v) = integral from 0 to L of q v dx + P v(L)
    return sp.Integral(QX * v, (X, 0, L)) + P * v.subs(X, L)


def derive_weak_form() -> Derivation:
    """Integration by parts of (N' + q) v, the boundary term and (14)."""
    # (14) a(u, v) = F(v) for all v with v(0) = 0
    strong = sp.Eq(sp.diff(NX, X) + QX, 0)
    residual = sp.Integral(V * (sp.diff(NX, X) + QX), (X, 0, L))
    # the product rule: (v N)' = v' N + v N'
    product = sp.Eq(sp.Derivative(V * NX, X), sp.diff(V * NX, X))
    # SymPy applies the fundamental theorem of calculus to the derivative
    boundary_raw = sp.integrate(sp.Derivative(V * NX, X), (X, 0, L))
    boundary = boundary_raw.subs({NX.subs(X, L): P, V.subs(X, 0): 0})
    by_parts = sp.Eq(
        sp.Integral(V * sp.diff(NX, X), (X, 0, L)),
        boundary_raw - sp.Integral(sp.diff(V, X) * NX, (X, 0, L)),
    )
    weak = sp.Eq(bilinear_form(U, V), linear_form(V))
    steps = (
        Step(
            "The strong form",
            (strong, sp.Eq(NX, EAX * sp.diff(U, X))),
            "Equilibrium of a slice, with N = EA u'; u(0) = 0 and N(L) = P.",
        ),
        Step(
            "Multiply by a test function v and integrate",
            (sp.Eq(residual, 0),),
            "The equation holds on average against every v.",
        ),
        Step(
            "Product rule",
            (product,),
            "Rearranged, v N' = (v N)' - v' N.",
        ),
        Step(
            "Integrate by parts",
            (by_parts,),
            "SymPy applies the fundamental theorem of calculus: the integral of "
            "(v N)' is the boundary term.",
        ),
        Step(
            "The boundary term",
            (sp.Eq(boundary_raw, boundary),),
            "u(0) = 0 is essential: it is imposed on u, so the admissible v have "
            "v(0) = 0 and the term at x = 0 vanishes. N(L) = P is natural: it "
            "is never imposed on u, it enters through the boundary term as P v(L).",
        ),
        Step(
            "Collect",
            (
                sp.Eq(
                    sp.Integral(sp.diff(V, X) * NX, (X, 0, L)),
                    sp.Integral(QX * V, (X, 0, L)) + boundary,
                ),
            ),
            "Zero residual: ∫ v N' dx = -∫ q v dx, and by parts it equals "
            "boundary term - ∫ v' N dx.",
        ),
        Step(
            "The weak form",
            (weak,),
            "With N = EA u' this is a(u, v) = F(v) for all v with v(0) = 0.",
        ),
    )
    return Derivation(
        topic="weak-form",
        title="From the strong form to the weak form",
        steps=steps,
        result={"boundary": boundary, "weak_form": weak},
    )
