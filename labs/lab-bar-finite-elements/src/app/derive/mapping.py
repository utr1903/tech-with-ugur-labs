"""Lecture: the reference element and shape functions: the map from the reference
element to the real one.

The geometry uses the same linear shape functions as the displacement of
the linear element, so x(xi) is their combination with the end nodes.
"""

from __future__ import annotations

import sympy as sp

from app.derive.model import Derivation, Step
from app.derive.shape import derive_shape
from app.derive.symbols import ELL, X1, XI, X, psi


def derive_mapping() -> Derivation:
    """x(xi), the Jacobian dx/dxi = l_e/2 and d psi/dx."""
    # (18) x(xi) = sum_a psi_a(xi) x_a, dx/dxi = l_e/2
    p1, p2 = derive_shape(1).result["psi"]
    x2 = X1 + ELL
    x_of_xi = sp.expand(p1 * X1 + p2 * x2)
    jacobian = sp.diff(x_of_xi, XI)
    slopes = [sp.diff(f, XI) / jacobian for f in (p1, p2)]
    steps = (
        Step(
            "The end nodes of the element",
            (sp.Eq(sp.Symbol("x_2"), x2),),
            "The element runs from x₁ to x₁ + ℓₑ.",
        ),
        Step(
            "The map x(ξ)",
            (
                sp.Eq(X, psi(1)(XI) * X1 + psi(2)(XI) * sp.Symbol("x_2")),
                sp.Eq(X, x_of_xi),
            ),
            "ξ = -1 gives x₁ and ξ = 1 gives x₁ + ℓₑ.",
        ),
        Step(
            "The Jacobian",
            (sp.Eq(sp.Derivative(X, XI), jacobian),),
            "It is constant, so dx = (ℓₑ/2) dξ on the whole element.",
        ),
        Step(
            "Slopes with respect to x",
            tuple(
                sp.Eq(sp.Derivative(psi(a)(XI), X), s) for a, s in enumerate(slopes, 1)
            ),
            "The chain rule: dψ/dx = (dψ/dξ) / (dx/dξ).",
        ),
    )
    return Derivation(
        topic="mapping",
        title="Mapping the reference element to an element of the bar",
        steps=steps,
        result={"x": x_of_xi, "jacobian": jacobian, "slopes": tuple(slopes)},
    )
