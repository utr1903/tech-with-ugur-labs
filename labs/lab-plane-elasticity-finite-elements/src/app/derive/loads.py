"""Lecture: element loads: a traction on an edge and a body force over an element.

Along an edge of length ell the linear shape functions of part 2 carry
the load, with ds = (ell/2) d xi, (51): a uniform traction gives half
to each node, a linear one part 2's 1/3, 1/6 split. A constant body
force over the element, (52), gives a third to each T3 node and a
quarter to each node of a rectangle.
"""

from __future__ import annotations

import sympy as sp

from app.derive.element_symbols import (
    AREA_E,
    BETA,
    ELL,
    ELL_X,
    ELL_Z,
    XI,
    traction,
)
from app.derive.model import Derivation, Step
from app.derive.shape import shape_functions
from app.derive.symbols import XI1, XI2, B

# Part 2's linear shape functions along an edge, node 1 at xi = -1
EDGE_SHAPES = ((1 - XI) / 2, (1 + XI) / 2)
LOAD = sp.Symbol("f_e")
UNIFORM = (sp.Symbol("tbar_x", real=True), sp.Symbol("tbar_z", real=True))


def _edge_vector(t: tuple[sp.Expr, sp.Expr]) -> sp.Matrix:
    """[f_1x, f_1z, f_2x, f_2z] of a traction t(xi) on the edge."""
    entries = [
        # (51) f_ai = integral of psi_a tbar_i b (ell/2) d xi
        sp.factor(sp.integrate(psi * t[i] * B * ELL / 2, (XI, -1, 1)))
        for psi in EDGE_SHAPES
        for i in range(2)
    ]
    return sp.Matrix(entries)


def derive_edge_load() -> Derivation:
    """Uniform and linear tractions on a straight edge, (51)."""
    uniform = _edge_vector(UNIFORM)
    linear_t = tuple(
        EDGE_SHAPES[0] * traction(i, 1) + EDGE_SHAPES[1] * traction(i, 2)
        for i in ("x", "z")
    )
    linear = _edge_vector(linear_t)
    steps = (
        Step(
            "Shape functions along the edge",
            tuple(sp.Eq(sp.Symbol(f"ψ_{a}"), f) for a, f in enumerate(EDGE_SHAPES, 1)),
            "The two end nodes of the edge; the element's own shape functions "
            "reduce to these on it.",
        ),
        Step(
            "Arc length",
            (sp.Eq(sp.Symbol("ds"), ELL / 2 * sp.Symbol("dξ")),),
            "A straight edge of length ell is mapped from [-1, 1].",
        ),
        Step(
            "Uniform traction (51)",
            (sp.Eq(LOAD, uniform, evaluate=False),),
            "Half of the edge's force tbar b ell to each node.",
        ),
        Step(
            "Linear traction",
            tuple(
                sp.Eq(sp.Function(f"tbar_{i}")(XI), t)
                for i, t in zip("xz", linear_t, strict=True)
            ),
            "Interpolated between the end values, as the end-moment case's "
            "sigma_xx = M z / I is on each element edge.",
        ),
        Step(
            "Its nodal forces",
            (sp.Eq(LOAD, linear, evaluate=False),),
            "Part 2's split: 1/3 of a node's own value and 1/6 of the other's, "
            "times b ell.",
        ),
    )
    return Derivation(
        topic="edge-load",
        title="Load vector of a traction on an edge",
        steps=steps,
        result={"uniform": uniform, "linear": linear},
    )


def _body_vector(element: str, det_j: sp.Expr) -> sp.Matrix:
    """f_(a,i) of a constant body force over the reference element."""
    limits = (
        ((XI2, 0, 1 - XI1), (XI1, 0, 1))
        if element == "t3"
        else ((XI1, -1, 1), (XI2, -1, 1))
    )
    return sp.Matrix(
        [
            # (52) f_ai = integral of psi_a beta_i b det J d xi_1 d xi_2
            sp.factor(sp.integrate(psi * BETA[i] * B * det_j, *limits))
            for psi in shape_functions(element)
            for i in range(2)
        ]
    )


def derive_body_load() -> Derivation:
    """A constant body force on a T3 and on a rectangle, (52)."""
    t3 = _body_vector("t3", 2 * AREA_E)
    rectangle = _body_vector("q4", ELL_X * ELL_Z / 4)
    weight = sp.Integral(shape_functions("t3")[0], (XI2, 0, 1 - XI1), (XI1, 0, 1))
    steps = (
        Step(
            "The body force term (52)",
            (
                sp.Eq(
                    sp.Symbol("f_ai"),
                    sp.Integral(
                        sp.Symbol("ψ_a") * sp.Symbol("β_i") * B, sp.Symbol("A")
                    ),
                ),
            ),
            "Over the element; on the reference element dA = det J d xi_1 d xi_2.",
        ),
        Step(
            "T3: det J = 2 A_e is constant",
            (sp.Eq(weight, weight.doit()),),
            "Each linear shape function integrates to 1/6 over the reference "
            "triangle, a third of its area 1/2.",
        ),
        Step(
            "T3 nodal forces",
            (sp.Eq(LOAD, t3, evaluate=False),),
            "A third of the element's force beta b A_e to each node.",
        ),
        Step(
            "Rectangle: det J = ell_x ell_z / 4",
            (sp.Eq(LOAD, rectangle, evaluate=False),),
            "A quarter to each node. On a distorted Q4 det J varies and the "
            "shares differ.",
        ),
    )
    return Derivation(
        topic="body-load",
        title="Load vector of a body force",
        steps=steps,
        result={"t3": t3, "rectangle": rectangle},
    )
