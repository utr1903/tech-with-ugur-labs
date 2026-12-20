"""Tests of the closed-form T3 stiffness."""

from __future__ import annotations

import sympy as sp

from app.derive.element_symbols import node_x, node_z
from app.derive.t3 import derive_stiffness_t3


def test_t3_stiffness_is_symmetric_and_rigid_motions_cost_nothing() -> None:
    # Property: k_e = k_e^T and k_e times each of the three rigid motions is 0.
    k = derive_stiffness_t3().result["matrix"]
    assert sp.simplify(k - k.T) == sp.zeros(6, 6)
    xs = [node_x(a) for a in (1, 2, 3)]
    zs = [node_z(a) for a in (1, 2, 3)]
    motions = (
        [1, 0] * 3,
        [0, 1] * 3,
        [v for a in range(3) for v in (-zs[a], xs[a])],
    )
    for motion in motions:
        assert sp.simplify(k * sp.Matrix(motion)) == sp.zeros(6, 1)


def test_worked_triangle_has_the_numbers() -> None:
    # Property: the worked right triangle's k_e has exact rational entries,
    # k_11 = E b (1 + (1 - nu)/2) / (2 (1 - nu^2)) for legs 1/10.
    result = derive_stiffness_t3().result
    worked = result["worked"]
    assert all(isinstance(v, sp.Rational) for v in worked)
    e, nu, b = 210 * 10**9, sp.Rational(3, 10), sp.Rational(1, 20)
    assert worked[0, 0] == e * b / (1 - nu**2) * (1 + (1 - nu) / 2) / 2
    assert result["area_worked"] == sp.Rational(1, 200)
