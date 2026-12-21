"""Checks for the element stiffness and load vectors."""

from __future__ import annotations

import numpy as np
import pytest

from app.errors import MeshError
from app.numeric.element import body_load, default_rule, edge_load, element_stiffness
from app.numeric.mapping import physical_gradients
from app.numeric.quadrature import LINE_RULES, square_rule
from app.numeric.tensors import Material, b_matrix, plane_stress_matrix
from app.reference import POISSON, WIDTH, YOUNGS_MODULUS

D = plane_stress_matrix(Material(YOUNGS_MODULUS, POISSON))
DISTORTED = np.array([[0.0, 0.0], [2.0, 0.1], [2.3, 1.5], [-0.2, 1.1]])
TRIANGLE = np.array([[0.0, 0.0], [0.1, 0.0], [0.0, 0.1]])


def _shoelace(c: np.ndarray) -> float:
    n = c.shape[0]
    total = 0.0
    for a in range(n):
        b = (a + 1) % n
        total += c[a, 0] * c[b, 1] - c[b, 0] * c[a, 1]
    return total / 2


def test_t3_stiffness_closed_form() -> None:
    # Property: right triangle (0,0),(0.1,0),(0,0.1): k_e == B^T D B b A_e.
    k = element_stiffness(TRIANGLE, "t3", D, WIDTH, default_rule("t3"))
    b = b_matrix(np.array([[-10.0, -10.0], [10.0, 0.0], [0.0, 10.0]]))
    expected = b.T @ D @ b * WIDTH * 0.005
    assert np.allclose(k, expected, rtol=1e-12, atol=0)


@pytest.mark.parametrize(("element", "n"), [("t3", 3), ("q4", 4)])
def test_rigid_vectors_in_the_null_space(element: str, n: int) -> None:
    # Property: k_e r == 0 (1e-10 of the largest entry) for two translations and a
    # rotation, on a distorted Q4 and a T3.
    coords = DISTORTED[:n]
    k = element_stiffness(coords, element, D, WIDTH, default_rule(element))
    rigid = np.zeros((3, 2 * n))
    for a in range(n):
        rigid[0, 2 * a] = 1.0
        rigid[1, 2 * a + 1] = 1.0
        rigid[2, 2 * a] = -coords[a, 1]
        rigid[2, 2 * a + 1] = coords[a, 0]
    scale = np.abs(k).max()
    for r in rigid:
        assert np.abs(k @ r).max() < 1e-10 * scale
    assert np.allclose(k, k.T, atol=1e-10 * scale)


def test_bad_q4_stiffness_refused() -> None:
    # Property: clockwise (x, z) order raises MeshError naming the element from 1.
    with pytest.raises(MeshError, match="element 6:"):
        element_stiffness(
            DISTORTED[::-1].copy(), "q4", D, WIDTH, square_rule(2), element_index=5
        )


def test_reentrant_q4_refused_with_mixed_signs() -> None:
    # Property: a re-entrant Q4 raises MeshError naming the element, while det J
    # is positive at another Gauss point of the same element.
    reentrant = np.array([[0.0, 0.0], [2.0, 0.0], [0.05, 0.05], [0.0, 2.0]])
    with pytest.raises(MeshError, match="element 4:"):
        element_stiffness(reentrant, "q4", D, WIDTH, square_rule(2), element_index=3)
    _, det = physical_gradients(reentrant, "q4", (-0.577, -0.577))
    assert det > 0


def test_q4_corner_with_nonpositive_det_refused() -> None:
    # Property: det J > 0 at all four 2 x 2 Gauss points but <= 0 at a corner is
    # still refused, by the stiffness and by the body load.
    corner = np.array([[0.0, 0.0], [2.0, 0.0], [0.8, 0.8], [0.0, 2.0]])
    for xi in square_rule(2).points:
        assert physical_gradients(corner, "q4", xi)[1] > 0
    with pytest.raises(MeshError, match="element 5:"):
        element_stiffness(corner, "q4", D, WIDTH, square_rule(2), element_index=4)
    with pytest.raises(MeshError, match="element 5:"):
        body_load(corner, "q4", (1.0, 1.0), WIDTH, square_rule(2), element_index=4)


def test_clockwise_t3_refused() -> None:
    # Property: a T3 in clockwise (x, z) order raises MeshError naming the element.
    clockwise = TRIANGLE[::-1].copy()
    with pytest.raises(MeshError, match="element 3:"):
        element_stiffness(
            clockwise, "t3", D, WIDTH, default_rule("t3"), element_index=2
        )
    with pytest.raises(MeshError, match="element 3:"):
        body_load(
            clockwise, "t3", (1.0, 1.0), WIDTH, default_rule("t3"), element_index=2
        )


def test_edge_load_uniform_and_linear() -> None:
    # Property: uniform t on length l puts l b t / 2 on each end; linear 0 -> t puts
    # l b t / 6 on the start and l b t / 3 on the end.
    start, end = (1.0, 2.0), (1.0, 5.0)
    length = 3.0
    f = edge_load(start, end, lambda _x, _z: (10.0, -4.0), WIDTH, LINE_RULES[2])
    expected = [length * WIDTH * v / 2 for v in (10.0, -4.0, 10.0, -4.0)]
    assert np.allclose(f, expected, rtol=1e-13)
    g = edge_load(
        start, end, lambda _x, z: (10.0 * (z - 2) / 3, 0.0), WIDTH, LINE_RULES[2]
    )
    assert abs(g[0] - length * WIDTH * 10 / 6) < 1e-12
    assert abs(g[2] - length * WIDTH * 10 / 3) < 1e-12
    # a slanted edge (0, 0) -> (3, 4) of length 5 carries the same split
    slanted = edge_load(
        (0.0, 0.0), (3.0, 4.0), lambda _x, _z: (2.0, 1.0), WIDTH, LINE_RULES[2]
    )
    assert np.allclose(slanted, [5 * WIDTH * v / 2 for v in (2.0, 1.0, 2.0, 1.0)])
    ramp = edge_load(
        (0.0, 0.0), (3.0, 4.0), lambda x, _z: (2.0 * x / 3, 0.0), WIDTH, LINE_RULES[2]
    )
    assert abs(ramp[0] - 5 * WIDTH * 2 / 6) < 1e-12
    assert abs(ramp[2] - 5 * WIDTH * 2 / 3) < 1e-12


@pytest.mark.parametrize(("element", "n"), [("t3", 3), ("q4", 4)])
def test_body_load_total(element: str, n: int) -> None:
    # Property: the nodal body forces sum to beta b A_e on a distorted Q4 and a T3.
    coords = DISTORTED[:n]
    beta = (3.0, -7.0)
    f = body_load(coords, element, beta, WIDTH, default_rule(element))
    area = _shoelace(coords)
    for i in range(2):
        total = sum(f[2 * a + i] for a in range(n))
        assert abs(total - beta[i] * WIDTH * area) < 1e-12
