"""Checks for the structured and the patch meshes."""

from __future__ import annotations

import pytest

from app.errors import MeshError
from app.numeric.mapping import determinant, jacobian
from app.numeric.mesh import Mesh, node_at, patch_mesh, rectangle_mesh
from app.numeric.shape import shape_gradients


def _dets(mesh: Mesh) -> list[float]:
    """det J at the centroid of every element."""
    xi = (1 / 3, 1 / 3) if mesh.element == "t3" else (0.0, 0.0)
    return [
        determinant(
            jacobian(mesh.nodes[list(nodes)], shape_gradients(mesh.element, xi))
        )
        for nodes in mesh.elements
    ]


@pytest.mark.parametrize("diagonal", ["rising", "falling"])
def test_rectangle_t3_counts_and_orientation(diagonal: str) -> None:
    # Property: a 3 x 2 rectangle has 12 nodes, 12 T3, area sum L h, all det J > 0.
    mesh = rectangle_mesh(0.3, 0.1, 3, 2, "t3", diagonal=diagonal)
    assert len(mesh.nodes) == 12
    assert len(mesh.elements) == 12
    assert min(_dets(mesh)) > 0
    assert sum(_dets(mesh)) / 2 == pytest.approx(0.3 * 0.1, rel=1e-12)


def test_rectangle_q4_numbering_and_sides() -> None:
    # Property: node (i, j) = j (nx + 1) + i at (i L / nx, -h / 2 + j h / nz);
    # element 0 is (0, 1, nx + 2, nx + 1); the root side has nz edges.
    mesh = rectangle_mesh(1.0, 0.1, 4, 2, "q4")
    assert tuple(mesh.nodes[7]) == pytest.approx((0.5, -0.05 + 0.05))
    assert mesh.elements[0] == (0, 1, 6, 5)
    assert min(_dets(mesh)) > 0
    assert mesh.sides["root"] == ((0, 5), (5, 10))
    assert mesh.sides["tip"] == ((4, 9), (9, 14))
    assert mesh.sides["top"][0] == (0, 1)
    assert mesh.sides["bottom"][-1] == (13, 14)


def test_patch_meshes_are_counter_clockwise() -> None:
    # Property: the patch has 8 nodes and 5 Q4 or 10 T3, all det J > 0, no sides.
    q4, t3 = patch_mesh("q4"), patch_mesh("t3")
    assert (len(q4.nodes), len(q4.elements), len(t3.elements)) == (8, 5, 10)
    assert min(_dets(q4)) > 0
    assert min(_dets(t3)) > 0
    assert not q4.sides


def test_node_at_finds_or_refuses() -> None:
    # Property: a node is found by position; a position with no node is a MeshError.
    mesh = rectangle_mesh(1.0, 0.1, 4, 2, "q4")
    assert node_at(mesh, 1.0, 0.05) == 14
    with pytest.raises(MeshError):
        node_at(mesh, 0.3, 0.0)
