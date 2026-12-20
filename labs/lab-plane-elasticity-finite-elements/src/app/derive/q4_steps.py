"""Lecture: the four-node element: the recorded steps of the mapping topic.

Kept apart from the algebra in `q4.py` so each file reads on its own.
"""

from __future__ import annotations

import sympy as sp

from app.derive.element_symbols import node_x, node_z
from app.derive.model import Step
from app.derive.shape import shape_functions
from app.derive.symbols import NU, B, E, X, Z

DET_J = sp.Symbol("det J")
STIFFNESS = sp.Symbol("k_e")


def _position() -> tuple[sp.Eq, sp.Eq]:
    """x and z of a point of the element, from the four corners."""
    psi = shape_functions("q4")
    return (
        sp.Eq(X, sum(f * node_x(a) for a, f in enumerate(psi, 1))),
        sp.Eq(Z, sum(f * node_z(a) for a, f in enumerate(psi, 1))),
    )


def mapping_steps(
    *,
    j: sp.Matrix,
    det: sp.Expr,
    bad: tuple[sp.Expr, ...],
    distorted: sp.Expr,
    parallelogram: sp.Expr,
    rectangle: sp.Matrix,
    integrand: sp.Expr,
) -> tuple[Step, ...]:
    """The steps of the mapping-q4 topic, from the map to the rectangle k_e."""
    unit = E * B / (1 - NU**2)
    k_unit = (rectangle / unit).applyfunc(sp.factor)
    psi_x = sp.Symbol("ψ_1,x")
    return (
        Step(
            "The bilinear map (48)",
            _position(),
            "The same shape functions carry the geometry and the displacement.",
        ),
        Step(
            "The Jacobian J_ij = d x_i / d xi_j",
            (sp.Eq(sp.Symbol("J"), j, evaluate=False),),
            "Each entry is linear in one reference coordinate.",
        ),
        Step(
            "det J is linear in xi",
            (sp.Eq(DET_J, det),),
            "The xi_1 xi_2 terms cancel. dA = det J d xi_1 d xi_2, (49).",
        ),
        Step(
            "A bad element: det J at the corners of a re-entrant Q4",
            tuple(sp.Eq(DET_J, v) for v in bad),
            "Nodes (0, 0), (1, 0), (3/10, 3/10), (0, 1): the third corner points "
            "inwards and det J < 0 there. The loops refuse such an element.",
        ),
        Step(
            "The chain rule (49) on a distorted element",
            (sp.Eq(psi_x, distorted),),
            "psi_a,i = (d psi_a / d xi_j)(J^-1)_ji: det J in the denominator "
            "depends on xi, so B^T D B det J is rational and no Gauss rule "
            "integrates it exactly.",
        ),
        Step(
            "The same gradient on a parallelogram",
            (sp.Eq(psi_x, parallelogram),),
            "J is constant: the gradient is a polynomial, as on a rectangle.",
        ),
        Step(
            "Rectangle ell_x by ell_z: the integrand of k_11",
            (sp.Eq(sp.Symbol("integrand_11"), integrand),),
            "J = diag(ell_x/2, ell_z/2) is constant, so every entry of the "
            "integrand is a polynomial of degree at most 2 in each xi_i.",
        ),
        Step(
            "Rectangle ell_x by ell_z: exact k_e",
            (
                sp.Eq(
                    STIFFNESS, sp.MatMul(unit, k_unit, evaluate=False), evaluate=False
                ),
            ),
            "Integrated exactly; the 2x2 rule, exact to degree 3 in each "
            "variable, gives the same matrix.",
        ),
    )
