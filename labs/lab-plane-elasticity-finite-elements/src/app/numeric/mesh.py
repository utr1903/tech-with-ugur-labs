"""Lecture: the mesh: nodes, a connectivity table and the edges of each side.

A structured rectangle split into Q4 or T3 cells, and the distorted
patch. Every element lists its nodes counter-clockwise in (x, z), so
det J > 0 there.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np

from app.errors import CaseError, MeshError
from app.numeric.shape import check_element

DIAGONALS = ("rising", "falling")
# Two nodes closer than this are the same place when a node is looked up.
NODE_TOLERANCE = 1e-12
# The patch: corners 1-4 counter-clockwise in (x, z), then interior nodes 5-8.
PATCH_NODES = (
    (0.0, 0.0),
    (0.24, 0.0),
    (0.24, 0.12),
    (0.0, 0.12),
    (0.04, 0.02),
    (0.18, 0.03),
    (0.16, 0.08),
    (0.08, 0.08),
)
PATCH_CELLS = ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7))


@dataclass(frozen=True)
class Mesh:
    """Nodes (x, z), element connectivity and the edges of each named side."""

    element: str
    nodes: np.ndarray
    elements: tuple[tuple[int, ...], ...]
    # "root" x = 0, "tip" x = L, "top" z = -h/2, "bottom" z = +h/2
    sides: Mapping[str, tuple[tuple[int, int], ...]]


def _split(
    cell: tuple[int, int, int, int], element: str, diagonal: str
) -> tuple[tuple[int, ...], ...]:
    """One cell (a, b, c, d) as itself (Q4) or as two triangles (T3)."""
    a, b, c, d = cell
    if element == "q4":
        return (cell,)
    if diagonal == "rising":
        return ((a, b, c), (a, c, d))  # along a-c
    return ((a, b, d), (b, c, d))  # along b-d


def rectangle_mesh(
    length: float,
    height: float,
    nx: int,
    nz: int,
    element: str,
    *,
    diagonal: str = "rising",
) -> Mesh:
    """An nx x nz grid on [0, L] x [-h/2, h/2]; node (i, j) is j (nx + 1) + i."""
    check_element(element)
    if diagonal not in DIAGONALS:
        raise CaseError(f"the diagonal is one of {DIAGONALS}, not {diagonal!r}")
    nodes = np.zeros(((nx + 1) * (nz + 1), 2))
    for j in range(nz + 1):
        for i in range(nx + 1):
            nodes[j * (nx + 1) + i, 0] = i * length / nx
            nodes[j * (nx + 1) + i, 1] = -height / 2 + j * height / nz
    elements: list[tuple[int, ...]] = []
    for j in range(nz):
        for i in range(nx):
            n = j * (nx + 1) + i
            cell = (n, n + 1, n + nx + 2, n + nx + 1)
            elements.extend(_split(cell, element, diagonal))
    column = nx + 1
    sides = {
        "root": tuple((j * column, (j + 1) * column) for j in range(nz)),
        "tip": tuple((j * column + nx, (j + 1) * column + nx) for j in range(nz)),
        "top": tuple((i, i + 1) for i in range(nx)),
        "bottom": tuple((nz * column + i, nz * column + i + 1) for i in range(nx)),
    }
    return Mesh(element, nodes, tuple(elements), sides)


def patch_mesh(element: str) -> Mesh:
    """The distorted patch: 5 Q4, or each split along its first diagonal into 10 T3."""
    check_element(element)
    nodes = np.zeros((len(PATCH_NODES), 2))
    for a, (x, z) in enumerate(PATCH_NODES):
        nodes[a, 0], nodes[a, 1] = x, z
    elements: list[tuple[int, ...]] = []
    for cell in PATCH_CELLS:
        elements.extend(_split(cell, element, "rising"))
    return Mesh(element, nodes, tuple(elements), {})


def node_at(mesh: Mesh, x: float, z: float) -> int:
    """The node at (x, z), to 1e-12; a MeshError when there is none."""
    for a in range(mesh.nodes.shape[0]):
        near_x = abs(mesh.nodes[a, 0] - x) <= NODE_TOLERANCE
        if near_x and abs(mesh.nodes[a, 1] - z) <= NODE_TOLERANCE:
            return a
    raise MeshError(f"the mesh has no node at x = {x:.6g}, z = {z:.6g}")
