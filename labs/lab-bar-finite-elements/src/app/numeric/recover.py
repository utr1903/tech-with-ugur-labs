"""Lecture: exact nodes and the force: displacement and force inside an element, and
reactions.

The nodal values d describe u_h everywhere: inside an element it is the
shape functions weighted by the element's own nodal values.
"""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np

from app.numeric.mesh import Mesh
from app.numeric.poly import Poly, evaluate
from app.numeric.shape import shape_slopes, shape_values
from app.numeric.supports import Partition


def displacement_at(mesh: Mesh, d: np.ndarray, element: int, xi: float) -> float:
    """The displacement u_h at reference coordinate `xi` of `element`."""
    values = shape_values(mesh.order, xi)
    total = 0.0
    for a, node in enumerate(mesh.elements[element]):
        # (17) u_h = sum_a psi_a d_a over the element's nodes
        total += values[a] * d[node]
    return total


def force_at(
    mesh: Mesh, d: np.ndarray, element: int, xi: float, stiffness: Poly
) -> float:
    """The normal force N_h at reference coordinate `xi` of `element`."""
    connectivity = mesh.elements[element]
    length = float(mesh.nodes[connectivity[-1]] - mesh.nodes[connectivity[0]])
    values = shape_values(mesh.order, xi)
    slopes = shape_slopes(mesh.order, xi)
    x = 0.0
    slope = 0.0
    for a, node in enumerate(connectivity):
        # (18) x(xi) = sum_a psi_a(xi) x_a
        x += values[a] * float(mesh.nodes[node])
        # u_h' = sum_a (d psi_a / d xi) d_a (d xi / d x), with d xi / d x = 2 / l_e
        slope += slopes[a] * d[node] * 2 / length
    # (32) N_h = EA u_h'
    return evaluate(stiffness, x) * slope


def reactions(
    k: np.ndarray, f: np.ndarray, d: np.ndarray, part: Partition, mesh: Mesh
) -> Mapping[str, float]:
    """The support forces R0 at x = 0 and, if fixed, RL at x = L."""
    result: dict[str, float] = {}
    for row in part.fixed:
        name = "RL" if row == len(mesh.nodes) - 1 else "R0"
        value = f[row]
        for column in range(len(d)):
            # (25) r = K_r d - f_r is the force on the node; part 1's R = -r
            value -= k[row, column] * d[column]
        result[name] = value
    return result
