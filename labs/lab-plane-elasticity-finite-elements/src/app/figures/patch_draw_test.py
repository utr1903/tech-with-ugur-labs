"""Checks for the patch figure: nodes and elements are the lab's mesh."""

from __future__ import annotations

import numpy as np
import pytest
from matplotlib.patches import Polygon

from app.figures.conftest import LayoutCheck, line_points, text_position
from app.figures.patch_draw import ORIGINS, SCALE, draw_patch
from app.numeric.mesh import patch_mesh


@pytest.mark.parametrize("element", ["q4", "t3"])
def test_node_markers_are_the_nodes_of_the_patch_mesh(element: str) -> None:
    # Property: the markers sit at patch_mesh's node coordinates, scaled
    # and shifted onto the page, z growing downwards.
    mesh = patch_mesh(element)
    origin = np.array(ORIGINS[element])
    expected = [tuple(origin + SCALE * node) for node in mesh.nodes]
    drawn = np.array(line_points(draw_patch(), f"nodes-{element}"))
    assert drawn == pytest.approx(np.array(expected), abs=1e-5)


@pytest.mark.parametrize(("element", "count"), [("q4", 5), ("t3", 10)])
def test_every_element_is_drawn_through_its_nodes(element: str, count: int) -> None:
    # Property: one polygon per element of the mesh, through the page
    # positions of its nodes in the mesh's order.
    mesh = patch_mesh(element)
    origin = np.array(ORIGINS[element])
    figure = draw_patch()
    drawn = {p.get_gid(): p for p in figure.findobj(Polygon) if p.get_gid()}
    assert len(mesh.elements) == count
    for k, nodes in enumerate(mesh.elements, start=1):
        expected = [tuple(origin + SCALE * mesh.nodes[a]) for a in nodes]
        vertices = np.asarray(drawn[f"{element}-{k}"].get_xy())[: len(nodes)]
        assert vertices == pytest.approx(np.array(expected), abs=1e-5)


def test_every_node_is_numbered_on_both_panels() -> None:
    # Property: nodes 1 to 8 carry their number, corners outside the
    # patch and interior nodes inside it.
    figure = draw_patch()
    for element in ("q4", "t3"):
        for number in range(1, 9):
            text_position(figure, f"node-{element}-{number}")


def test_z_points_down() -> None:
    # Property: the vertical axis is inverted.
    assert draw_patch().axes[0].yaxis_inverted()


def test_the_figure_keeps_its_margins(check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_patch())
