"""Lecture: assembly: the mesh, node coordinates and the connectivity table.

An element lists its global node numbers in local order: left, (middle,)
right. A quadratic element has a middle node halfway between its vertices.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from app.errors import MeshError
from app.numeric.shape import bad_degree


@dataclass(frozen=True)
class Mesh:
    """Node coordinates and, per element, its global node numbers."""

    order: int
    nodes: np.ndarray
    elements: tuple[tuple[int, ...], ...]


def mesh_from_vertices(vertices: Sequence[float], order: int) -> Mesh:
    """A mesh with an element between each pair of neighbouring `vertices`."""
    if order not in (1, 2):
        raise bad_degree(order)
    if len(vertices) < 2:
        raise MeshError("a mesh needs at least 2 vertices")
    for left, right in zip(vertices, vertices[1:], strict=False):
        if right <= left:
            raise MeshError("the vertices must be strictly increasing")
    coordinates: list[float] = [vertices[0]]
    elements: list[tuple[int, ...]] = []
    for left, right in zip(vertices, vertices[1:], strict=False):
        first = len(coordinates) - 1
        if order == 2:
            coordinates.append((left + right) / 2)
        coordinates.append(right)
        elements.append(tuple(range(first, first + order + 1)))
    return Mesh(order=order, nodes=np.array(coordinates), elements=tuple(elements))


def uniform_mesh(length: float, elements: int, order: int) -> Mesh:
    """A mesh of `elements` equal elements over 0 <= x <= `length`."""
    if elements < 1:
        raise MeshError(f"a mesh needs at least 1 element, not {elements}")
    vertices = [length * i / elements for i in range(elements + 1)]
    return mesh_from_vertices(vertices, order)
