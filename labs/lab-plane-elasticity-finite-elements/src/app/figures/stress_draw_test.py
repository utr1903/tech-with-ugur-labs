"""Checks for the stress-element figure: which way each arrow points."""

from __future__ import annotations

import pytest

from app.figures.conftest import LayoutCheck, arrow_ends
from app.figures.stress_draw import draw_stress_element

TOLERANCE = 0.1


def _delta(gid: str) -> tuple[float, float]:
    """Returns the step from the tail to the tip of the arrow `gid`."""
    (x0, z0), (x1, z1) = arrow_ends(draw_stress_element(), gid)
    return x1 - x0, z1 - z0


@pytest.mark.parametrize(
    ("face", "direction"),
    [("px", (1, 0)), ("mx", (-1, 0)), ("pz", (0, 1)), ("mz", (0, -1))],
)
def test_normal_stress_arrows_point_out_of_every_face(
    face: str, direction: tuple[int, int]
) -> None:
    # Property: a tensile normal stress is the outward normal m times
    # sigma; z is drawn down, so the +z face is the lower one.
    dx, dz = _delta(f"normal-{face}")
    assert dx * direction[0] > TOLERANCE or dz * direction[1] > TOLERANCE
    assert abs(dx * direction[1]) < TOLERANCE
    assert abs(dz * direction[0]) < TOLERANCE


@pytest.mark.parametrize(
    ("face", "direction"),
    [("px", (0, 1)), ("mx", (0, -1)), ("pz", (1, 0)), ("mz", (-1, 0))],
)
def test_shear_arrows_follow_the_sign_convention(
    face: str, direction: tuple[int, int]
) -> None:
    # Property: sigma_xz on the +x face points to +z; sigma_zx on the +z
    # face points to +x; the opposite faces carry the opposite sign.
    dx, dz = _delta(f"shear-{face}")
    assert dx * direction[0] + dz * direction[1] > TOLERANCE
    assert abs(dx * direction[1] + dz * direction[0]) < TOLERANCE


def test_z_points_down() -> None:
    # Property: the vertical axis is inverted and the z axis arrow runs
    # to larger z, which lies lower on the page.
    figure = draw_stress_element()
    assert figure.axes[0].yaxis_inverted()
    (_, z0), (_, z1) = arrow_ends(figure, "axis-z")
    assert z1 > z0


def test_the_figure_keeps_its_margins(check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_stress_element())
