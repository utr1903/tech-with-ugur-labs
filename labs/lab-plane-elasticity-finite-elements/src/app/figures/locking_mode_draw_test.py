"""Checks for the locking-mode figure: straight element, curved truth."""

from __future__ import annotations

import math

import numpy as np
import pytest
from matplotlib.patches import Polygon

from app.figures.conftest import LayoutCheck, line_points, text_position
from app.figures.locking_mode_draw import CHI, HALF_WIDTH, draw_locking_mode


def _polygon(gid: str) -> np.ndarray:
    """Returns the vertices of the polygon `gid`."""
    for patch in draw_locking_mode().findobj(Polygon):
        if patch.get_gid() == gid:
            return np.asarray(patch.get_xy())
    raise AssertionError(gid)


def test_the_element_edges_stay_straight_and_level() -> None:
    # Property: pure bending gives equal nodal w, so the bilinear w is
    # constant: the top edge and the bottom edge of the element stay level.
    vertices = _polygon("element")[:4]
    assert vertices[0][1] == pytest.approx(vertices[1][1], abs=1e-5)
    assert vertices[2][1] == pytest.approx(vertices[3][1], abs=1e-5)


def test_the_exact_edge_sags_below_the_element_edge() -> None:
    # Property: the exact top edge passes through the corner nodes and
    # sags by chi (a^2 - x^2) / 2 in between, z growing downwards.
    figure = draw_locking_mode()
    points = np.array(line_points(figure, "exact-top"))
    corner_z = _polygon("element")[0][1]
    assert points[0][1] == pytest.approx(corner_z, abs=1e-4)
    assert points[-1][1] == pytest.approx(corner_z, abs=1e-4)
    middle = points[len(points) // 2]
    assert middle[1] - corner_z == pytest.approx(CHI * HALF_WIDTH**2 / 2, rel=1e-3)


def test_the_shear_markers_stand_off_the_mid_line_with_angle_chi_x() -> None:
    # Property: the shaded wedge at x0 spans the angle atan(chi x0),
    # one left and one right of the mid-line, none on it.
    for gid, side in (("shear-left", -1.0), ("shear-right", 1.0)):
        vertices = _polygon(gid)
        centre, first, last = vertices[0], vertices[1], vertices[-2]
        assert side * (centre[0] - 7.0) > 0.5
        a = np.arctan2(first[1] - centre[1], first[0] - centre[0])
        b = np.arctan2(last[1] - centre[1], last[0] - centre[0])
        x0 = centre[0] - 7.0
        assert abs(a - b) == pytest.approx(math.atan(CHI * abs(x0)), abs=2e-3)


def test_the_legend_names_the_exact_shape() -> None:
    # Property: the exact and the element shapes are both labelled.
    figure = draw_locking_mode()
    text_position(figure, "name-exact")
    text_position(figure, "name-element")


def test_z_points_down() -> None:
    # Property: the vertical axis is inverted.
    assert draw_locking_mode().axes[0].yaxis_inverted()


def test_the_figure_keeps_its_margins(check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_locking_mode())
