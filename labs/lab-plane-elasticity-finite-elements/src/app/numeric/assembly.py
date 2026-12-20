"""Lecture: assembly: every element's matrix and load added into K and f.

The connectivity table says which global rows and columns an element's
entries belong to; the element blocks overlap at shared nodes and add.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from app.numeric.element import default_rule, edge_load, element_stiffness
from app.numeric.mesh import Mesh
from app.numeric.quadrature import line_rule

# Tractions here are polynomials of degree <= 2 times linear shape functions
# (degree <= 3), which the 3-point rule (exact to degree 5) integrates exactly.
EDGE_RULE_POINTS = 3


@dataclass(frozen=True)
class Traction:
    """A traction (t_x, t_z) in Pa on every edge of one named side."""

    side: str
    value: Callable[[float, float], tuple[float, float]]


def element_dofs(nodes: tuple[int, ...]) -> list[int]:
    """The global dofs (2a, 2a + 1) of an element's nodes, in order."""
    return [2 * a + i for a in nodes for i in range(2)]


def assemble(mesh: Mesh, d: np.ndarray, thickness: float) -> np.ndarray:
    """The global K: the upper triangle is summed, then mirrored below."""
    size = 2 * mesh.nodes.shape[0]
    k = np.zeros((size, size))
    rule = default_rule(mesh.element)
    for number, nodes in enumerate(mesh.elements):
        k_e = element_stiffness(
            mesh.nodes[list(nodes)],
            mesh.element,
            d,
            thickness,
            rule,
            element_index=number,
        )
        dofs = element_dofs(nodes)
        for p, row in enumerate(dofs):
            for q, column in enumerate(dofs):
                if row <= column:
                    # part 2's (24) K = sum_e Z_e^T k_e Z_e, upper triangle only
                    k[row, column] += k_e[p, q]
    for row in range(size):
        for column in range(row):
            k[row, column] = k[column, row]
    return k


def assemble_loads(
    mesh: Mesh, tractions: tuple[Traction, ...], thickness: float
) -> np.ndarray:
    """The global load vector f from the edge tractions of the named sides."""
    f = np.zeros(2 * mesh.nodes.shape[0])
    rule = line_rule(EDGE_RULE_POINTS)
    for traction in tractions:
        for first, last in mesh.sides[traction.side]:
            f_e = edge_load(
                (mesh.nodes[first, 0], mesh.nodes[first, 1]),
                (mesh.nodes[last, 0], mesh.nodes[last, 1]),
                traction.value,
                thickness,
                rule,
            )
            for local, dof in enumerate(element_dofs((first, last))):
                f[dof] += f_e[local]  # part 2's (24) f = sum_e Z_e^T f_e
    return f
