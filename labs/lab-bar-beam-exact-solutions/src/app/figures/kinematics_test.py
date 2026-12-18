"""Checks that the two beam kinematics show their rotations as defined."""

from __future__ import annotations

import math

import pytest

from app.figures.conftest import (
    LayoutCheck,
    Point,
    TextsById,
    arrow_ends,
    line_points,
)
from app.figures.kinematics import GAMMA_DEG, PHI_DEG, SLOPE_DEG, draw_beam_kinematics


def _direction_deg(points: list[Point]) -> float:
    """Returns the angle on the page of the line from first to last point."""
    (x0, y0), (x1, y1) = points[0], points[-1]
    return math.degrees(math.atan2(y1 - y0, x1 - x0))


def test_the_labels_use_the_notation(texts_by_id: TextsById) -> None:
    # Property: both panels name their angles in the README's symbols.
    found = texts_by_id(draw_beam_kinematics())
    assert found["title-eb"] == "Euler-Bernoulli"
    assert found["title-t"] == "Timoshenko"
    assert found["phi-eb"] == r"$\varphi = w'$"
    assert found["phi-t"] == r"$\varphi$"
    assert found["slope-t"] == found["slope-eb"] == r"$w'$"
    assert found["gamma-t"] == r"$\gamma = w' - \varphi$"
    for panel in ("eb", "t"):
        assert found[f"axis-x-{panel}"] == "$x$"
        assert found[f"axis-z-{panel}"] == "$z$"
        assert found[f"w-{panel}"] == "$w$"


def test_the_angles_satisfy_gamma_equals_slope_minus_rotation() -> None:
    # Property: the drawn shear angle is the slope minus the rotation.
    assert GAMMA_DEG == SLOPE_DEG - PHI_DEG
    assert 0 < PHI_DEG < SLOPE_DEG


def test_the_deflection_goes_down_the_page() -> None:
    # Property: w is positive along z, which points down, so the deformed
    # axis lies below the straight one and the w and z arrows point down.
    figure = draw_beam_kinematics()
    for panel in ("eb", "t"):
        curve = line_points(figure, f"deformed-{panel}")
        assert curve[-1][1] < curve[0][1]
        for gid in (f"arrow-w-{panel}", f"arrow-z-{panel}"):
            tail, tip = arrow_ends(figure, gid)
            assert tip[1] < tail[1] and tip[0] == pytest.approx(tail[0])


@pytest.mark.parametrize("panel", ["eb", "t"])
def test_the_drawn_tangent_touches_the_drawn_curve(panel: str) -> None:
    # Property: the tangent line passes through the curve at the section
    # and its slope is the curve's own there, -tan(w') on the page.
    figure = draw_beam_kinematics()
    curve = line_points(figure, f"deformed-{panel}")
    start, end = line_points(figure, f"tangent-{panel}")
    centre = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    # The curve's neighbours either side of the section, by x.
    left = max((p for p in curve if p[0] < centre[0] - 1e-9), key=lambda p: p[0])
    right = min((p for p in curve if p[0] > centre[0] + 1e-9), key=lambda p: p[0])
    slope = (right[1] - left[1]) / (right[0] - left[0])
    # The chord of the 61-point polyline is off the true slope by ~0.2 %;
    # a tangent drawn 1 degree wrong would be off by ~3.5 %.
    assert slope == pytest.approx(-math.tan(math.radians(SLOPE_DEG)), rel=0.01)
    on_curve = left[1] + slope * (centre[0] - left[0])
    assert centre[1] == pytest.approx(on_curve, abs=1e-3)


def test_the_euler_bernoulli_section_stays_normal_to_the_axis() -> None:
    # Property: phi = w', so the section is perpendicular to the tangent,
    # and its top tilts towards +x (u_x = -z phi with phi > 0).
    figure = draw_beam_kinematics()
    tangent = _direction_deg(line_points(figure, "tangent-eb"))
    section = _direction_deg(line_points(figure, "section-eb"))
    assert section - tangent == pytest.approx(90)
    assert section == pytest.approx(90 - SLOPE_DEG)


def test_the_timoshenko_section_turns_less_than_the_axis() -> None:
    # Property: the section is turned by phi from the vertical, the axis by
    # w' from the horizontal, and the gap to the normal is gamma.
    figure = draw_beam_kinematics()
    tangent = _direction_deg(line_points(figure, "tangent-t"))
    section = _direction_deg(line_points(figure, "section-t"))
    normal = _direction_deg(line_points(figure, "normal-t"))
    assert tangent == pytest.approx(-SLOPE_DEG)
    assert section == pytest.approx(90 - PHI_DEG)
    assert normal - tangent == pytest.approx(90)
    assert section - normal == pytest.approx(GAMMA_DEG)


def test_the_figure_fits_the_page(check_layout: LayoutCheck) -> None:
    # Property: width, text size and margins are within the figure rules.
    check_layout(draw_beam_kinematics())
