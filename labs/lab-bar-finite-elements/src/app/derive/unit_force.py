"""Lecture: exact nodes and the force: the response to a unit force at a node.

Gamma_i solves a(Gamma_i, v) = v(x_i) for all v. Its normal force is 1
before x_i and 0 after, so Gamma_i' = 1/EA before x_i and 0 after. The
result is real for the taper, where the integral of 1/EA is a logarithm.
"""

from __future__ import annotations

import sympy as sp

from app.derive.model import Derivation, Step
from app.derive.symbols import ALPHA, EA, EA0, L, X
from app.derive.weak_form import EAX, V

NODE = sp.Symbol("x_i", positive=True)  # where the unit force acts
GAMMA = sp.Function("Γ_i")


def _flip_negative_logs(expr: sp.Expr) -> sp.Expr:
    """Rewrites ln(arg) as ln(-arg) where arg is negative at x = 0.

    The two differ by an imaginary constant, which an antiderivative may drop.
    """
    flips = {
        log: sp.log(-log.args[0])
        for log in expr.atoms(sp.log)
        if log.args[0].subs(X, 0).is_negative is True
    }
    return expr.xreplace(flips)


def _antiderivative(expr: sp.Expr) -> sp.Expr:
    """The real antiderivative of expr in x that is 0 at x = 0."""
    result: sp.Expr = sp.integrate(expr, X)
    if result.has(sp.I) or any(
        log.args[0].subs(X, 0).is_negative is True for log in result.atoms(sp.log)
    ):
        # the manual integrator keeps the logarithm of a positive argument
        result = _flip_negative_logs(sp.integrate(expr, X, manual=True))
    return sp.simplify(result - result.subs(X, 0))


def _response(stiffness: sp.Expr) -> tuple[sp.Expr, sp.Piecewise]:
    """The branch left of x_i and the whole Gamma_i for the given EA(x)."""
    left = _antiderivative(1 / stiffness)
    return left, sp.Piecewise((left, X <= NODE), (left.subs(X, NODE), True))


def derive_unit_force_response() -> Derivation:
    """Gamma_i for constant EA (piecewise linear) and for the taper (logarithm)."""
    taper_ea = EA0 * (1 - ALPHA * X / L)
    constant_left, constant = _response(EA)
    taper_left, taper = _response(taper_ea)
    steps = (
        Step(
            "The problem",
            (sp.Eq(sp.Symbol("a(Γ_i, v)"), V.subs(X, NODE)),),
            "A unit force at x_i, a bar fixed at x = 0: N = 1 for x < x_i and "
            "N = 0 for x > x_i.",
        ),
        Step(
            "The slope",
            (
                sp.Eq(
                    sp.Derivative(GAMMA(X), X),
                    sp.Piecewise((1 / EAX, X <= NODE), (0, True)),
                ),
            ),
            "Γ_i' = N/EA(x) with the same N for any EA(x).",
        ),
        Step(
            "Check against the weak form",
            (
                sp.Eq(
                    sp.Symbol("a(Γ_i, v)"),
                    sp.Integral(EAX * (1 / EAX) * sp.diff(V, X), (X, 0, NODE)),
                ),
                sp.Eq(
                    sp.Integral(sp.diff(V, X), (X, 0, NODE)),
                    sp.Integral(sp.diff(V, X), (X, 0, NODE)).doit(),
                ),
            ),
            "EA cancels, whatever EA(x) is. With v(0) = 0 the integral is "
            "v(x_i), so a(Γ_i, v) = v(x_i) holds.",
        ),
        Step(
            "Constant EA: piecewise linear",
            (sp.Eq(GAMMA(X), constant),),
            "A straight line up to x_i, then constant: a kink at x_i. For a bar "
            "fixed at both ends Γ_i is still piecewise linear (two lines that "
            "vanish at both ends), so the nodal exactness covers that case.",
        ),
        Step(
            "The taper: 1/EA integrated",
            (sp.Eq(sp.Integral(1 / taper_ea, (X, 0, X)), taper_left),),
            "The integral of 1/(1 - αx/L) is a logarithm, taken of a positive "
            "argument.",
        ),
        Step(
            "The taper: Γ_i",
            (sp.Eq(GAMMA(X), taper),),
            "Not a polynomial, so no finite element space contains it.",
        ),
    )
    return Derivation(
        topic="unit-force-response",
        title="The response to a unit force at node i",
        steps=steps,
        result={
            "constant": constant,
            "taper": taper,
            "constant_left": constant_left,
            "taper_left": taper_left,
        },
    )
