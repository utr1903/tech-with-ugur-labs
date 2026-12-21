"""Checks for the rigid-body motions of a mesh and the 3 x 3 solves."""

from __future__ import annotations

import pytest

from app.errors import CaseError
from app.numeric.mesh import rectangle_mesh
from app.numeric.rigid import best_fit, rigid_shift, rigid_vectors


def _rigid(
    point: tuple[float, float], motion: tuple[float, float, float]
) -> tuple[float, float]:
    """(34): u = tau1 - theta z, w = tau2 + theta x."""
    return motion[0] - motion[2] * point[1], motion[1] + motion[2] * point[0]


def test_rigid_vectors_are_the_rigid_motions_of_the_nodes() -> None:
    # Property: tau1, tau2 and theta read (1, 0), (0, 1) and (-z, x) at every node.
    mesh = rectangle_mesh(1.0, 0.1, 2, 1, "q4")
    tau1, tau2, theta = rigid_vectors(mesh)
    for a, (x, z) in enumerate(mesh.nodes):
        assert (tau1[2 * a], tau1[2 * a + 1]) == (1.0, 0.0)
        assert (tau2[2 * a], tau2[2 * a + 1]) == (0.0, 1.0)
        assert (theta[2 * a], theta[2 * a + 1]) == (-z, x)


def test_rigid_shift_solves_constraints() -> None:
    # Property: the shift's rigid motion cancels each misfit at its point and component.
    points = [(0.0, -0.05), (0.0, 0.05), (0.0, -0.05)]
    components = [0, 0, 1]
    misfit = [3e-4, -2e-4, 5e-5]
    motion = rigid_shift(points, components, misfit)
    for point, comp, m in zip(points, components, misfit, strict=True):
        assert _rigid(point, motion)[comp] == pytest.approx(-m, abs=1e-15)


def test_rigid_shift_refuses_constraints_that_leave_a_motion_free() -> None:
    # Property: three u constraints cannot fix tau2, so the 3 x 3 is singular.
    with pytest.raises(CaseError):
        rigid_shift([(0.0, 0.0), (0.0, 1.0), (0.0, 2.0)], [0, 0, 0], [1.0, 2.0, 3.0])


def test_best_fit_recovers_a_rigid_error_field() -> None:
    # Property: samples of an exactly rigid error field give back its motion.
    motion = (2e-4, -1e-4, 3e-3)
    points = [(0.0, 0.0), (0.2, 0.01), (0.1, 0.08), (0.24, 0.12)]
    samples = [
        (p, _rigid(p, motion), w) for p, w in zip(points, (1, 2, 3, 4), strict=True)
    ]
    assert best_fit(samples) == pytest.approx(motion, rel=1e-10)
