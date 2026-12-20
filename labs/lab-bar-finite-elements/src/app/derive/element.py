"""Lecture step 6: the element stiffness matrix and load vector, exactly.

Equations (21) and (22) are integrated over the reference element with
SymPy, for any polynomial EA(x) and q(x) on an element that starts at x_1
and has length l_e. The numeric loops of `app.numeric.element` do the same
sums with Gauss rules; the tests compare the two.
"""

from __future__ import annotations

import sympy as sp

from app.derive.mapping import derive_mapping
from app.derive.model import Derivation, Step
from app.derive.shape import derive_shape
from app.derive.symbols import ALPHA, EA, EA0, ELL, Q0, X1, XI, L, Q, X, psi


def _integrate_entries(integrands: sp.Matrix) -> sp.Matrix:
    """Each entry integrated over -1 <= xi <= 1 and simplified."""
    return integrands.applyfunc(lambda e: sp.simplify(sp.integrate(e, (XI, -1, 1))))


def _stiffness_integrands(order: int, stiffness: sp.Expr) -> sp.Matrix:
    """The integrand of (21) for every pair of local nodes."""
    shapes = derive_shape(order).result["psi"]
    x_of_xi = derive_mapping().result["x"]
    ea = stiffness.subs(X, x_of_xi)
    slopes = [sp.diff(f, XI) for f in shapes]
    return sp.Matrix(
        [[ea * a * b * 2 / ELL for b in slopes] for a in slopes]
    )  # (21) EA psi_a' psi_b' (2 / l_e)


def element_stiffness_symbolic(order: int, stiffness: sp.Expr) -> sp.Matrix:
    """k_e of (21) on [x_1, x_1 + l_e] for EA given as an expression in x."""
    return _integrate_entries(_stiffness_integrands(order, stiffness))


def _load_integrands(order: int, load: sp.Expr) -> sp.Matrix:
    """The integrand of (22) for every local node."""
    shapes = derive_shape(order).result["psi"]
    x_of_xi = derive_mapping().result["x"]
    q = load.subs(X, x_of_xi)
    return sp.Matrix([q * f * ELL / 2 for f in shapes])  # (22) q psi_a (l_e / 2)


def element_load_symbolic(order: int, load: sp.Expr) -> sp.Matrix:
    """f_e of (22) on [x_1, x_1 + l_e] for q given as an expression in x."""
    return _integrate_entries(_load_integrands(order, load))


def _names(order: int) -> str:
    """Prints "linear" or "quadratic"."""
    return {1: "linear", 2: "quadratic"}[order]


def derive_stiffness(order: int) -> Derivation:
    """k_e of the element of degree `order` for constant EA."""
    shapes = derive_shape(order).result["psi"]
    integrands = _stiffness_integrands(order, EA)
    matrix = _integrate_entries(integrands)
    steps = (
        Step(
            "Slopes with respect to ξ",
            tuple(
                sp.Eq(sp.Derivative(psi(a)(XI), XI), sp.diff(f, XI))
                for a, f in enumerate(shapes, 1)
            ),
            "The map has dξ/dx = 2/ℓₑ, so dψ/dx = (2/ℓₑ) dψ/dξ.",
        ),
        Step(
            "The integrand EA (dψₐ/dξ)(dψ_b/dξ) 2/ℓₑ",
            (integrands,),
            "Entry (a, b) of the matrix under the integral; dx = (ℓₑ/2) dξ "
            "cancels one factor 2/ℓₑ.",
        ),
        Step(
            "Integrate over -1 ≤ ξ ≤ 1: kₑ",
            (matrix,),
            "EA is constant, so it leaves the integral.",
        ),
    )
    return Derivation(
        topic=f"stiffness-{_names(order)}",
        title=f"Stiffness matrix of the {_names(order)} element, constant EA",
        steps=steps,
        result={"matrix": matrix},
    )


def derive_stiffness_taper() -> Derivation:
    """k_e of the linear element for EA(x) = EA_0 (1 - alpha x / L)."""
    stiffness = EA0 * (1 - ALPHA * X / L)
    x_of_xi = derive_mapping().result["x"]
    on_element = sp.simplify(stiffness.subs(X, x_of_xi))
    matrix = element_stiffness_symbolic(1, stiffness)
    mean = sp.simplify(sp.integrate(stiffness, (X, X1, X1 + ELL)) / ELL)
    pattern = sp.Matrix([[1, -1], [-1, 1]])
    steps = (
        Step(
            "EA along the element",
            (sp.Eq(sp.Function("EA")(XI), on_element),),
            "Put x(ξ) into EA(x): a linear function of ξ.",
        ),
        Step(
            "The element-mean stiffness",
            (sp.Eq(sp.Symbol("EA_mean"), mean),),
            "The mean of a linear function is its value at the midpoint.",
        ),
        Step(
            "Integrate over -1 ≤ ξ ≤ 1: kₑ",
            (matrix,),
            "The slopes are constants, so only EA is integrated: kₑ equals the "
            "constant-EA matrix with EA replaced by its mean.",
        ),
    )
    return Derivation(
        topic="stiffness-taper",
        title="Stiffness matrix of the linear element, tapered bar",
        steps=steps,
        result={"matrix": matrix, "mean": mean, "pattern": pattern},
    )


def derive_load(order: int) -> Derivation:
    """f_e of the element of degree `order` for constant and ramp q."""
    ramp_load = Q0 * X / L
    constant = element_load_symbolic(order, Q)
    ramp = element_load_symbolic(order, ramp_load)
    x_of_xi = derive_mapping().result["x"]
    steps = (
        Step(
            "The integrand q ψₐ ℓₑ/2, constant q",
            (_load_integrands(order, Q),),
            "One entry per local node.",
        ),
        Step("Integrate over -1 ≤ ξ ≤ 1: fₑ", (constant,)),
        Step(
            "The ramp q = q₀ x/L along the element",
            (sp.Eq(sp.Function("q")(XI), sp.simplify(ramp_load.subs(X, x_of_xi))),),
            "Put x(ξ) into q(x).",
        ),
        Step(
            "Integrate over -1 ≤ ξ ≤ 1: fₑ for the ramp",
            (ramp,),
            "The entries add up to the total force of the element.",
        ),
    )
    return Derivation(
        topic=f"load-{_names(order)}",
        title=f"Load vector of the {_names(order)} element",
        steps=steps,
        result={"constant": constant, "ramp": ramp},
    )
