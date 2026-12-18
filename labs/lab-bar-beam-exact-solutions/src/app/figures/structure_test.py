"""Checks for the drawn member and its supports."""

from __future__ import annotations

import numpy as np
import pytest
from matplotlib.patches import Polygon, Rectangle

from app.errors import FigureError
from app.figures.parts import canvas
from app.figures.structure import member, support


def test_a_member_is_centred_on_its_axis() -> None:
    # Property: the member's rectangle spans x0..x1 and half the depth
    # either side of y.
    figure, axis = canvas(6, 12, 4)
    member(axis, 1, 9, 2, depth=0.4)
    (box,) = [p for p in figure.findobj(Rectangle) if p.get_gid() == "member"]
    assert (box.get_x(), box.get_y()) == pytest.approx((1, 1.8))
    assert (box.get_width(), box.get_height()) == pytest.approx((8, 0.4))


@pytest.mark.parametrize("kind", ["pinned", "roller"])
def test_a_pin_or_roller_hangs_from_the_members_underside(kind: str) -> None:
    # Property: with the member's depth given, the triangle's tip touches
    # the underside and the whole support lies below it, so the member's
    # lower edge is never painted over.
    figure, axis = canvas(6, 12, 4)
    member(axis, 2, 8, 2, depth=0.4)
    support(axis, kind, 2, 2, side="left", depth=0.4)
    (triangle,) = [p for p in figure.findobj(Polygon) if p.get_gid() == "support"]
    ys = [float(y) for _, y in triangle.get_xy()]
    assert max(ys) == pytest.approx(1.8)
    assert min(ys) < 1.8
    for line in axis.lines:
        assert float(np.asarray(line.get_xydata(), dtype=float)[:, 1].max()) < 1.8


def test_without_a_depth_the_tip_is_on_the_axis() -> None:
    # Property: depth 0 (the default) puts the tip on y itself.
    figure, axis = canvas(6, 12, 4)
    support(axis, "pinned", 2, 2, side="left")
    (triangle,) = [p for p in figure.findobj(Polygon) if p.get_gid() == "support"]
    assert max(float(y) for _, y in triangle.get_xy()) == pytest.approx(2)


def test_a_roller_adds_a_line_under_its_triangle() -> None:
    # Property: a roller is told from a pin by the line it rolls on.
    _, axis = canvas(6, 12, 4)
    support(axis, "roller", 2, 2, side="left")
    support(axis, "pinned", 6, 2, side="left")
    rolled = [line for line in axis.lines if line.get_gid() == "roller-line"]
    assert len(rolled) == 1


def test_a_clamped_wall_sits_on_the_named_side() -> None:
    # Property: a wall on the left lies left of x, on the right right of x.
    figure, axis = canvas(6, 12, 4)
    support(axis, "clamped", 2, 2, side="left")
    support(axis, "fixed", 10, 2, side="right", prefix="b-")
    (left,) = [p for p in figure.findobj(Rectangle) if p.get_gid() == "wall"]
    (right,) = [p for p in figure.findobj(Rectangle) if p.get_gid() == "b-wall"]
    assert left.get_x() + left.get_width() == pytest.approx(2)
    assert right.get_x() == pytest.approx(10)


def test_a_prefix_keeps_two_supports_apart() -> None:
    # Property: every id a support writes starts with its prefix.
    figure, axis = canvas(6, 12, 4)
    member(axis, 2, 8, 2, depth=0.4, prefix="a-")
    support(axis, "roller", 2, 2, side="left", prefix="a-")
    support(axis, "roller", 8, 2, side="right", prefix="b-")
    ids = {a.get_gid() for a in [*axis.patches, *axis.lines] if a.get_gid()}
    assert ids == {
        "a-member",
        "a-support",
        "a-roller-line",
        "b-support",
        "b-roller-line",
    }


def test_a_free_end_draws_nothing_and_an_unknown_kind_fails() -> None:
    # Property: "free" is a valid support with no symbol; a typo is an error.
    _, axis = canvas(6, 12, 4)
    support(axis, "free", 2, 2, side="left")
    assert not axis.patches and not axis.lines
    with pytest.raises(FigureError, match="hinge"):
        support(axis, "hinge", 2, 2, side="left")
