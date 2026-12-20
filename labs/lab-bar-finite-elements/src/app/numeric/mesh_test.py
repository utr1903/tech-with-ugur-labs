"""Checks for the mesh."""

from __future__ import annotations

import pytest

from app.errors import MeshError
from app.numeric.mesh import mesh_from_vertices, uniform_mesh


def test_non_uniform_quadratic_mesh_inserts_midpoints() -> None:
    # Property: vertices 0, 0.3, 1 give nodes 0, 0.15, 0.3, 0.65, 1 and shared ends.
    mesh = mesh_from_vertices([0.0, 0.3, 1.0], 2)
    assert list(mesh.nodes) == pytest.approx([0.0, 0.15, 0.3, 0.65, 1.0])
    assert mesh.elements == ((0, 1, 2), (2, 3, 4))


def test_uniform_linear_mesh() -> None:
    # Property: n equal linear elements have n + 1 nodes and neighbours share one.
    mesh = uniform_mesh(2.0, 4, 1)
    assert list(mesh.nodes) == [0.0, 0.5, 1.0, 1.5, 2.0]
    assert mesh.elements == ((0, 1), (1, 2), (2, 3), (3, 4))


@pytest.mark.parametrize(
    ("vertices", "order"),
    [([0.0], 1), ([0.0, 0.0, 1.0], 1), ([0.0, 1.0, 0.5], 2), ([0.0, 1.0], 3)],
)
def test_bad_meshes_are_refused(vertices: list[float], order: int) -> None:
    # Property: too few, repeated or unordered vertices and a bad degree are refused.
    with pytest.raises(MeshError):
        mesh_from_vertices(vertices, order)


def test_zero_elements_refused() -> None:
    # Property: a uniform mesh needs at least one element.
    with pytest.raises(MeshError):
        uniform_mesh(1.0, 0, 1)
