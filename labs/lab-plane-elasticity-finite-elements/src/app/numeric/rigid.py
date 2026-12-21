"""Lecture: rigid-body motions: the null space, and shifting an exact field to fit.

A rigid motion u = tau1 - theta z, w = tau2 + theta x costs no strain
energy. Three constraints remove it; the exact field is compared after
the motion that makes it satisfy the same three constraints.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from app.errors import CaseError
from app.numeric.mesh import Mesh

# A pivot below this fraction of the largest matrix entry is zero to rounding.
SINGULAR = 1e-12


def rigid_displacement(
    motion: tuple[float, float, float], x: float, z: float
) -> tuple[float, float]:
    """The displacement (u, w) at (x, z) of the rigid motion (tau1, tau2, theta)."""
    tau1, tau2, theta = motion
    return tau1 - theta * z, tau2 + theta * x  # (34)


def rigid_vectors(mesh: Mesh) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """tau1, tau2 and theta as vectors over the dofs (2a, 2a + 1)."""
    size = 2 * mesh.nodes.shape[0]
    vectors = np.zeros(size), np.zeros(size), np.zeros(size)
    units = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    for a in range(mesh.nodes.shape[0]):
        x, z = mesh.nodes[a, 0], mesh.nodes[a, 1]
        for vector, unit in zip(vectors, units, strict=True):
            vector[2 * a], vector[2 * a + 1] = rigid_displacement(unit, x, z)
    return vectors


def _solve3(a: list[list[float]], b: list[float]) -> tuple[float, float, float]:
    """A 3 x 3 system by elimination with partial pivoting; CaseError if singular."""
    scale = max(abs(entry) for row in a for entry in row)
    for column in range(3):
        pivot_row = column
        for row in range(column + 1, 3):
            if abs(a[row][column]) > abs(a[pivot_row][column]):
                pivot_row = row
        if abs(a[pivot_row][column]) <= SINGULAR * scale:
            raise CaseError("the three constraints leave a rigid motion free")
        a[column], a[pivot_row] = a[pivot_row], a[column]
        b[column], b[pivot_row] = b[pivot_row], b[column]
        for row in range(column + 1, 3):
            factor = a[row][column] / a[column][column]
            for k in range(column, 3):
                a[row][k] -= factor * a[column][k]
            b[row] -= factor * b[column]
    x = [0.0, 0.0, 0.0]
    for row in (2, 1, 0):
        rest = sum(a[row][k] * x[k] for k in range(row + 1, 3))
        x[row] = (b[row] - rest) / a[row][row]
    return x[0], x[1], x[2]


def _basis(point: tuple[float, float]) -> tuple[list[float], list[float]]:
    """The rows (tau1, tau2, theta) of u and of w at `point`, from (34)."""
    return [1.0, 0.0, -point[1]], [0.0, 1.0, point[0]]


def rigid_shift(
    points: Sequence[tuple[float, float]],
    components: Sequence[int],
    misfit: Sequence[float],
) -> tuple[float, float, float]:
    """tau1, tau2, theta with rigid(point)[component] == -misfit at each constraint."""
    rows = [_basis(p)[c] for p, c in zip(points, components, strict=True)]
    return _solve3(rows, [-m for m in misfit])  # (34) three constraints, 3 x 3


def best_fit(
    samples: Sequence[tuple[tuple[float, float], tuple[float, float], float]],
) -> tuple[float, float, float]:
    """The rigid motion closest, in the weighted L2 sense, to an error field.

    `samples` are (point, error (e_u, e_w), weight); the Gram system
    G c = g with G = sum w phi_k . phi_l and g = sum w phi_k . e.
    """
    gram = [[0.0] * 3 for _ in range(3)]
    rhs = [0.0] * 3
    for point, error, weight in samples:
        rows = _basis(point)
        for k in range(3):
            rhs[k] += weight * (rows[0][k] * error[0] + rows[1][k] * error[1])
            for m in range(3):
                gram[k][m] += weight * (
                    rows[0][k] * rows[0][m] + rows[1][k] * rows[1][m]
                )
    return _solve3(gram, rhs)  # (56) best-fit rigid motion removed
