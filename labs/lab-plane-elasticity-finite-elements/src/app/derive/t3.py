"""Lecture: the three-node triangle: affine map, constant B, closed-form k_e.

The map from the reference triangle is affine, so J, det J = 2 A_e and
every psi_a,i are constants. B is constant and the integral of (44) is
the integrand times the area: k_e = B^T D B b A_e, (46). A worked right
triangle with legs 1/10 then gives the numbers.
"""

from __future__ import annotations

from functools import cache

import sympy as sp

from app.derive.element_symbols import AREA_E, DET_J, JACOBIAN, node_x, node_z
from app.derive.model import Derivation, Step
from app.derive.shape import reference_gradients, shape_functions
from app.derive.strain_matrix import (
    b_matrix,
    jacobian,
    node_coordinates,
    plane_stress_d,
)
from app.derive.symbols import NU, B, E

# The worked triangle and the numbers of the lab's steel strip
WORKED_NODES = ((0, 0), (sp.Rational(1, 10), 0), (0, sp.Rational(1, 10)))
STEEL = {E: sp.Integer(210 * 10**9), NU: sp.Rational(3, 10), B: sp.Rational(1, 20)}
STIFFNESS = sp.Symbol("k_e")
PRIME = sp.MatrixSymbol("B'", 3, 6)
D_MATRIX = sp.MatrixSymbol("D", 3, 3)
K_MATRIX = sp.MatrixSymbol("k_e", 6, 6)


@cache
def _closed_form() -> tuple[sp.Matrix, sp.Matrix, sp.Expr, sp.Matrix]:
    """J, B times 2 A_e, det J and k_e for symbolic nodes."""
    j = jacobian(node_coordinates(3), shape_functions("t3"))
    det = sp.expand(j.det())
    b_scaled = b_matrix(reference_gradients("t3") * j.adjugate())
    # (46) k_e = B^T D B b A_e with B = B' / (2 A_e), A_e = det J / 2
    k = (b_scaled.T * plane_stress_d() * b_scaled * B / (4 * AREA_E)).applyfunc(
        sp.factor
    )
    return j, b_scaled, det, k


def _shown(j: sp.Matrix) -> tuple[sp.Expr, sp.Expr]:
    """det J as the cross product of two edges, and k_11 grouped by hand.

    Both are written as a reader would, then checked equal to the
    computed forms by the tests.
    """
    x2, x3, z2, z3 = node_x(2), node_x(3), node_z(2), node_z(3)
    det = j[0, 0] * j[1, 1] - j[0, 1] * j[1, 0]
    k_11 = (
        E
        * B
        * ((1 - NU) * (x2 - x3) ** 2 + 2 * (z2 - z3) ** 2)
        / (8 * AREA_E * (1 - NU**2))
    )
    return det, k_11


def _worked() -> tuple[sp.Matrix, sp.Expr, sp.Matrix]:
    """B, A_e and k_e of the worked triangle; k_e with steel's numbers."""
    _, b_scaled, det, k = _closed_form()
    nodes = {}
    for a, (x, z) in enumerate(WORKED_NODES, 1):
        nodes[node_x(a)] = x
        nodes[node_z(a)] = z
    area = det.subs(nodes) / 2
    b = b_scaled.subs(nodes) / (2 * area)
    return b, area, k.subs(nodes).subs(AREA_E, area)


def derive_stiffness_t3() -> Derivation:
    """Affine map, constant gradients, k_e of (46); the worked triangle."""
    j, b_scaled, det, k = _closed_form()
    b, area, k_worked = _worked()
    unit = E * B / (1 - NU**2)
    k_unit = (k_worked / unit).applyfunc(sp.factor)
    numbers = k_worked.subs(STEEL)
    in_coordinates = k.subs(AREA_E, det / 2)
    det_shown, k_11 = _shown(j)
    translation = sp.ImmutableMatrix([[1, 0, 1, 0, 1, 0]])
    translated = (k_worked * translation.T).applyfunc(sp.simplify)
    steps = (
        Step(
            "The affine map and its Jacobian",
            (sp.Eq(JACOBIAN, j, evaluate=False), sp.Eq(DET_J, det_shown)),
            "Constant: J does not depend on xi, and det J is twice the area A_e. "
            "Upper 1-3 are node numbers, never powers: x^2 is the x of node 2.",
        ),
        Step(
            "Constant gradients: B = B' / (2 A_e)",
            (sp.Eq(PRIME, b_scaled, evaluate=False),),
            "J^-1 = adj J / det J, so each psi_a,i is a coordinate difference "
            "over 2 A_e.",
        ),
        Step(
            "k_e = B^T D B b A_e (46)",
            (
                sp.Eq(
                    STIFFNESS,
                    B / (4 * AREA_E) * PRIME.T * D_MATRIX * PRIME,
                    evaluate=False,
                ),
                sp.Eq(sp.Symbol("k_11"), k_11),
                sp.Eq(sp.Symbol("k_12"), k[0, 1]),
            ),
            "D is the plane-stress matrix (39). B is constant, so the integral of "
            "(44) is the integrand times A_e; two entries shown, the others follow "
            "the same pattern.",
        ),
        Step(
            "Worked triangle (0, 0), (1/10, 0), (0, 1/10)",
            (sp.Eq(sp.Symbol("A_e"), area), sp.Eq(sp.Symbol("B"), b, evaluate=False)),
            "Legs 1/10 m; the nodes run so that det J > 0 in (x, z).",
        ),
        Step(
            "Its stiffness in units of E b / (1 - nu^2)",
            (
                sp.Eq(
                    STIFFNESS, sp.MatMul(unit, k_unit, evaluate=False), evaluate=False
                ),
                sp.Eq(
                    sp.MatMul(K_MATRIX, sp.Transpose(translation), evaluate=False),
                    sp.Transpose(sp.ImmutableMatrix(translated.T)),
                    evaluate=False,
                ),
            ),
            "k_e times the translation [1, 0, 1, 0, 1, 0]^T is zero: a rigid "
            "motion costs nothing.",
        ),
        Step(
            "With E = 210 GPa, nu = 3/10, b = 1/20 m",
            (sp.Eq(STIFFNESS, numbers, evaluate=False),),
            "Exact rationals, in N/m.",
        ),
    )
    return Derivation(
        topic="stiffness-t3",
        title="Stiffness matrix of the three-node triangle",
        steps=steps,
        result={
            "matrix": in_coordinates,
            "worked": numbers,
            "area_worked": area,
            "jacobian": j,
            "det_shown": det_shown,
            "k_11_shown": k_11,
            "k_11": k[0, 0],
            "translated": translated,
        },
    )
