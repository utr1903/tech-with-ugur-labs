"""Checks for the Gauss-point figure: points, and area as weight."""

from __future__ import annotations

import pytest
from matplotlib.patches import Circle

from app.figures.conftest import LayoutCheck
from app.figures.gauss_draw import PANELS, draw_gauss_points, rule_of


def _markers(panel: str) -> list[Circle]:
    """Returns the markers of one panel, in the rule's order."""
    figure = draw_gauss_points()
    named = {c.get_gid(): c for c in figure.findobj(Circle) if c.get_gid()}
    count = len(rule_of(panel).weights)
    return [named[f"point-{panel}-{k}"] for k in range(1, count + 1)]


@pytest.mark.parametrize("panel", list(PANELS))
def test_each_panel_has_as_many_markers_as_the_rule_has_points(panel: str) -> None:
    # Property: one marker per Gauss point, no more, no fewer.
    figure = draw_gauss_points()
    drawn = [
        c
        for c in figure.findobj(Circle)
        if (c.get_gid() or "").startswith(f"point-{panel}-")
    ]
    assert len(drawn) == len(rule_of(panel).weights)


@pytest.mark.parametrize("panel", list(PANELS))
def test_marker_area_is_proportional_to_the_weight(panel: str) -> None:
    # Property: the area pi r^2 of every marker over its weight is one
    # constant within a panel.
    rule = rule_of(panel)
    ratios = [
        c.get_radius() ** 2 / w
        for c, w in zip(_markers(panel), rule.weights, strict=True)
    ]
    assert ratios == pytest.approx([ratios[0]] * len(ratios), rel=1e-3)


@pytest.mark.parametrize("panel", list(PANELS))
def test_markers_stand_at_the_rule_points(panel: str) -> None:
    # Property: the centre of marker k is the panel's image of point k,
    # xi_2 growing downwards.
    rule = rule_of(panel)
    for marker, point in zip(_markers(panel), rule.points, strict=True):
        expected = PANELS[panel].page(point)
        assert marker.center == pytest.approx(expected, abs=1e-5)


def test_the_panels_are_the_five_rules_of_the_lab() -> None:
    # Property: triangle 1 and 3 points, square 1x1, 2x2, 3x3.
    assert [len(rule_of(p).weights) for p in PANELS] == [1, 3, 1, 4, 9]


def test_xi_two_points_down() -> None:
    # Property: the vertical axis is inverted.
    assert draw_gauss_points().axes[0].yaxis_inverted()


def test_the_figure_keeps_its_margins(check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_gauss_points())


def test_marker_area_over_weight_is_one_constant_in_the_whole_figure() -> None:
    # Property: the caption "marker area is proportional to the weight" is
    # true across panels, so pi r^2 / omega is the same for every marker.
    ratios = [
        c.get_radius() ** 2 / w
        for panel in PANELS
        for c, w in zip(_markers(panel), rule_of(panel).weights, strict=True)
    ]
    assert len(ratios) == 18
    assert ratios == pytest.approx([ratios[0]] * len(ratios), rel=1e-3)
