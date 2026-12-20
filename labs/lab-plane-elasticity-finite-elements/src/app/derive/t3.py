"""Lecture: the three-node triangle: affine map, constant B, closed-form k_e.

The map from the reference triangle is affine, so J, det J = 2 A_e and
every psi_a,i are constants. B is constant and the integral of (44) is
the integrand times the area: k_e = B^T D B b A_e, (46). A worked right
triangle with legs 1/10 then gives the numbers.
"""

from __future__ import annotations

from functools import cache

import sympy as sp

from app.derive.element_symbols import AREA_E, node_x, node_z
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
    steps = (
        Step(
            "The affine map and its Jacobian",
            (sp.Eq(sp.Symbol("J"), j, evaluate=False), sp.Eq(sp.Symbol("det J"), det)),
            "Constant: J does not depend on xi, and det J is twice the area A_e.",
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
                sp.Eq(sp.Symbol("k_11"), k[0, 0]),
                sp.Eq(sp.Symbol("k_12"), k[0, 1]),
            ),
            "B is constant, so the integral of (44) is the integrand times A_e; "
            "two entries shown, the others follow the same pattern.",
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
            ),
            "k_e times the translation [1, 0, 1, 0, 1, 0] is zero: a rigid motion "
            "costs nothing.",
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
        },
    )
