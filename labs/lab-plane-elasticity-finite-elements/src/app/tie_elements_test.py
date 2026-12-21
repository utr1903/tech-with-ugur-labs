"""The tie for the elements: derived k_e, rules and loads against the loops.

Lives outside both packages, so neither side imports the other.
"""

from __future__ import annotations

import numpy as np
import pytest
import sympy as sp

from app.derive.element_symbols import (
    AREA_E,
    BETA_X,
    BETA_Z,
    ELL,
    ELL_X,
    ELL_Z,
    node_x,
    node_z,
    traction,
)
from app.derive.gauss import derive_gauss_line
from app.derive.gauss_area import derive_gauss_square, derive_gauss_triangle
from app.derive.loads import derive_body_load, derive_edge_load
from app.derive.q4 import derive_mapping_q4, q4_stiffness_exact
from app.derive.symbols import NU, B, E
from app.derive.t3 import derive_stiffness_t3
from app.numeric.element import body_load, edge_load, element_stiffness
from app.numeric.quadrature import line_rule, square_rule
from app.numeric.tensors import Material, plane_stress_matrix
from app.numeric.triangle_rules import TRIANGLE_RULES

STEEL = Material(youngs_modulus=210e9, poisson=0.3)
WIDTH = 0.05
NUMBERS = {E: sp.Integer(210 * 10**9), NU: sp.Rational(3, 10), B: sp.Rational(1, 20)}
D = plane_stress_matrix(STEEL)
TRIANGLE = ((0.3, 0.1), (0.5, 0.12), (0.32, 0.2))
PARALLELOGRAM = ((0.0, 0.0), (0.3, 0.05), (0.4, 0.15), (0.1, 0.1))
DISTORTED = ((0.0, 0.0), (0.3, 0.02), (0.35, 0.16), (0.05, 0.12))


def _assert_close(derived: sp.Matrix, loops: np.ndarray, rel: float) -> None:
    """Every entry equal to `rel` of the largest entry."""
    scale = max(abs(float(v)) for v in derived)
    for r in range(derived.rows):
        for c in range(derived.cols):
            assert float(derived[r, c]) == pytest.approx(
                loops[r, c], rel=rel, abs=rel * scale
            ), (r, c)


def _rational(nodes: tuple[tuple[float, float], ...]) -> dict[sp.Symbol, sp.Expr]:
    """Node coordinates as exact rationals, keyed by x_a and z_a."""
    values: dict[sp.Symbol, sp.Expr] = {}
    for a, (x, z) in enumerate(nodes, 1):
        values[node_x(a)] = sp.nsimplify(x)
        values[node_z(a)] = sp.nsimplify(z)
    return values


def test_t3_stiffness_tie() -> None:
    # Property: numeric element_stiffness on (0.3,0.1),(0.5,0.12),(0.32,0.2)
    # equals the closed-form T3 k_e to 1e-12 relative.
    k = derive_stiffness_t3().result["matrix"].subs(_rational(TRIANGLE)).subs(NUMBERS)
    loops = element_stiffness(np.array(TRIANGLE), "t3", D, WIDTH, TRIANGLE_RULES[1])
    _assert_close(k, loops, 1e-12)


def test_q4_rectangle_and_parallelogram_tie() -> None:
    # Property: 2x2 numeric k_e equals the exact symbolic one on a 0.3 x 0.1
    # rectangle away from the origin and on a parallelogram, 1e-12 relative.
    rectangle = derive_mapping_q4().result["stiffness_rectangle"]
    exact = rectangle.subs({ELL_X: sp.Rational(3, 10), ELL_Z: sp.Rational(1, 10)})
    nodes = np.array([(0.2, 0.1), (0.5, 0.1), (0.5, 0.2), (0.2, 0.2)])
    _assert_close(
        exact.subs(NUMBERS),
        element_stiffness(nodes, "q4", D, WIDTH, square_rule(2)),
        1e-12,
    )
    exact = q4_stiffness_exact(
        tuple((sp.nsimplify(x), sp.nsimplify(z)) for x, z in PARALLELOGRAM)
    ).subs(NUMBERS)
    loops = element_stiffness(np.array(PARALLELOGRAM), "q4", D, WIDTH, square_rule(2))
    _assert_close(exact, loops, 1e-12)


def test_distorted_q4_needs_more_points() -> None:
    # Property: on a distorted Q4 the 2x2 and 4x4 k_e differ by more than 1e-8
    # of the largest entry (no rule is exact: the integrand is rational); 3x3
    # is already closer to 4x4 than 2x2 is (measured: 3.6e-4 and 6.0e-7).
    def k(n: int) -> np.ndarray:
        """k_e of the distorted element with the n x n rule."""
        return element_stiffness(np.array(DISTORTED), "q4", D, WIDTH, square_rule(n))

    scale = float(abs(k(4)).max())
    two = float(abs(k(2) - k(4)).max()) / scale
    three = float(abs(k(3) - k(4)).max()) / scale
    assert two > 1e-8
    assert three < two


def test_numeric_rules_equal_derived() -> None:
    # Property: every line, triangle and square rule of the loops has the
    # derived points and weights to 1e-15.
    for n in (1, 2, 3, 4):
        result = derive_gauss_line(n).result
        rule = line_rule(n)
        assert rule.points == pytest.approx(
            [float(p) for p in result["points"]], abs=1e-15
        )
        assert rule.weights == pytest.approx(
            [float(w) for w in result["weights"]], abs=1e-15
        )
    for n in (1, 3):
        result = derive_gauss_triangle(n).result
        area = TRIANGLE_RULES[n]
        for got, want in zip(area.points, result["points"], strict=True):
            assert got == pytest.approx([float(v) for v in want], abs=1e-15)
        assert area.weights == pytest.approx(
            [float(w) for w in result["weights"]], abs=1e-15
        )
    for n, (points, weights) in derive_gauss_square().result["rules"].items():
        area = square_rule(n)
        for got, want in zip(area.points, points, strict=True):
            assert got == pytest.approx([float(v) for v in want], abs=1e-15)
        assert area.weights == pytest.approx([float(w) for w in weights], abs=1e-15)


def test_body_load_tie() -> None:
    # Property: the numeric body load of beta = (3, -2) on the sample T3
    # equals beta_i b A_e / 3 per node to 1e-14 relative.
    derived = derive_body_load().result["t3"]
    (x1, z1), (x2, z2), (x3, z3) = TRIANGLE
    area = ((x2 - x1) * (z3 - z1) - (x3 - x1) * (z2 - z1)) / 2
    values = {BETA_X: 3, BETA_Z: -2, B: sp.Rational(1, 20), AREA_E: sp.nsimplify(area)}
    loops = body_load(np.array(TRIANGLE), "t3", (3.0, -2.0), WIDTH, TRIANGLE_RULES[3])
    for a in range(6):
        assert float(derived[a].subs(values)) == pytest.approx(loops[a], rel=1e-14)


def test_rectangle_body_load_tie() -> None:
    # Property: the numeric body load of beta = (3, -2) on a 0.3 x 0.1
    # rectangle away from the origin equals beta_i b ell_x ell_z / 4 per node
    # to 1e-14 relative.
    derived = derive_body_load().result["rectangle"]
    rectangle = ((0.2, 0.05), (0.5, 0.05), (0.5, 0.15), (0.2, 0.15))
    values = {
        BETA_X: 3,
        BETA_Z: -2,
        B: sp.Rational(1, 20),
        ELL_X: sp.Rational(3, 10),
        ELL_Z: sp.Rational(1, 10),
    }
    loops = body_load(np.array(rectangle), "q4", (3.0, -2.0), WIDTH, square_rule(2))
    for a in range(8):
        assert float(derived[a].subs(values)) == pytest.approx(loops[a], rel=1e-14)


def test_edge_load_tie() -> None:
    # Property: the 2-point numeric load of a linear traction on an edge of
    # length 0.3 equals b ell (2 t_1 + t_2)/6, b ell (t_1 + 2 t_2)/6 to 1e-14.
    derived = derive_edge_load().result["linear"]
    values = {
        traction("x", 1): 10**6,
        traction("x", 2): sp.Rational(13, 10) * 10**6,
        traction("z", 1): 0,
        traction("z", 2): -sp.Rational(15, 100) * 10**6,
        ELL: sp.Rational(3, 10),
        B: sp.Rational(1, 20),
    }
    loops = edge_load(
        (0.1, 0.0),
        (0.1, 0.3),
        lambda _x, z: (1e6 * (1 + z), -5e5 * z),
        WIDTH,
        line_rule(2),
    )
    for a in range(4):
        want = float(derived[a].subs(values))
        assert loops[a] == pytest.approx(want, rel=1e-14, abs=1e-9)
