"""Lecture: the four-node element: the recorded steps of the mapping topic.

Kept apart from the algebra in `q4.py` so each file reads on its own.
"""

from __future__ import annotations

import sympy as sp

from app.derive.element_symbols import DET_J, JACOBIAN, node_x, node_z
from app.derive.model import Step
from app.derive.shape import shape_functions
from app.derive.symbols import NU, XI1, XI2, B, E, X, Z

# The coefficients of det J = j_0 + j_1 xi_1 + j_2 xi_2
DET_COEFFICIENTS = tuple(sp.Symbol(f"j_{n}") for n in range(3))


def node_block(b: int) -> sp.Symbol:
    """The name of the 2 x 2 block of k_e coupling node 1 to node b."""
    return sp.Symbol(f"k_e(1, {b})")


def _det_lines(det: sp.Expr) -> tuple[sp.Eq, ...]:
    """det J as j_0 + j_1 xi_1 + j_2 xi_2, then each coefficient on its line."""
    j0, j1, j2 = DET_COEFFICIENTS
    parts = (det.subs({XI1: 0, XI2: 0}), det.coeff(XI1), det.coeff(XI2))
    return (
        sp.Eq(DET_J, j0 + j1 * XI1 + j2 * XI2),
        *(
            sp.Eq(name, sp.factor(part))
            for name, part in zip(DET_COEFFICIENTS, parts, strict=True)
        ),
    )


def _node_1_blocks(k_unit: sp.Matrix) -> tuple[sp.Eq, ...]:
    """The four blocks k_e(1, b), each times E b / (1 - nu^2)."""
    unit = E * B / (1 - NU**2)
    return tuple(
        sp.Eq(
            node_block(b),
            sp.MatMul(unit, k_unit[0:2, 2 * b - 2 : 2 * b], evaluate=False),
            evaluate=False,
        )
        for b in range(1, 5)
    )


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
    k_unit = (rectangle * (1 - NU**2) / (E * B)).applyfunc(sp.factor)
    psi_x = sp.Symbol("ψ_1,x")
    return (
        Step(
            "The bilinear map (48)",
            _position(),
            "The same shape functions carry the geometry and the displacement. "
            "Upper 1-4 are node numbers, never powers: x^2 is the x of node 2.",
        ),
        Step(
            "The Jacobian J_ij = d x_i / d xi_j",
            (sp.Eq(JACOBIAN, j, evaluate=False),),
            "Each entry is linear in one reference coordinate.",
        ),
        Step(
            "det J is linear in xi",
            _det_lines(det),
            "The xi_1 xi_2 terms cancel, so det J has three coefficients "
            "j_0, j_1, j_2. dA = det J d xi_1 d xi_2, (49).",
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
            (sp.Eq(sp.Symbol("(BᵀDB b det J)_11"), integrand),),
            "J = diag(ell_x/2, ell_z/2) is constant, so every entry of the "
            "integrand is a polynomial of degree at most 2 in each xi_i.",
        ),
        Step(
            "Rectangle ell_x by ell_z: exact k_e, node 1's rows",
            _node_1_blocks(k_unit),
            "Integrated exactly; the 2x2 rule, exact to degree 3 in each "
            "variable, gives the same matrix. k_e(1, b) is the 2 x 2 block coupling "
            "node 1 to node b, rows u^1, w^1; every other block is one of these "
            "mirrored about x = 0 or z = 0, with the sign of u or w flipped.",
        ),
    )
