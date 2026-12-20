"""Checks for the mapping figure: the arrows are the columns of J."""

from __future__ import annotations

import numpy as np
import pytest

from app.figures.conftest import LayoutCheck, arrow_ends, line_points
from app.figures.mapping_draw import PHYSICAL, POINTS, draw_mapping
from app.numeric.mapping import determinant, jacobian
from app.numeric.shape import shape_gradients, shape_values

TOLERANCE = 0.06


@pytest.mark.parametrize("element", ["t3", "q4"])
def test_the_arrows_are_the_columns_of_the_jacobian(element: str) -> None:
    # Property: at the marked point the arrow k starts at x(xi) and runs
    # by the k-th column of J = dx/dxi, as app.numeric.mapping gives it.
    figure = draw_mapping()
    coords = np.array(PHYSICAL[element])
    xi = POINTS[element]
    j = jacobian(coords, shape_gradients(element, xi))
    start = np.array(shape_values(element, xi)) @ coords
    for k in (0, 1):
        tail, tip = arrow_ends(figure, f"jacobian-{element}-{k + 1}")
        assert tail == pytest.approx(tuple(start), abs=1e-3)
        assert np.array(tip) - np.array(tail) == pytest.approx(j[:, k], abs=TOLERANCE)


@pytest.mark.parametrize("element", ["t3", "q4"])
def test_the_physical_elements_are_positively_oriented(element: str) -> None:
    # Property: det J > 0 at the point, so the node order is the lab's.
    coords = np.array(PHYSICAL[element])
    j = jacobian(coords, shape_gradients(element, POINTS[element]))
    assert determinant(j) > 0


@pytest.mark.parametrize("element", ["t3", "q4"])
def test_the_drawn_nodes_are_the_physical_nodes(element: str) -> None:
    # Property: the node markers of each physical element sit at its nodes.
    points = line_points(draw_mapping(), f"nodes-{element}")
    assert np.array(points) == pytest.approx(np.array(PHYSICAL[element]), abs=1e-5)


def test_z_points_down() -> None:
    # Property: the vertical axis is inverted.
    assert draw_mapping().axes[0].yaxis_inverted()


def test_the_figure_keeps_its_margins(check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_mapping())
