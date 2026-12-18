"""Checks for the drawn members, supports and loads."""

from __future__ import annotations

import pytest
from matplotlib.patches import Polygon, Rectangle

from app.errors import FigureError
from app.figures.conftest import arrow_ends, text_position
from app.figures.parts import canvas
from app.figures.structure import distributed_load, member, point_load, support


def test_a_member_is_centred_on_its_axis() -> None:
    # Property: the member's rectangle spans x0..x1 and half the depth
    # either side of y.
    figure, axis = canvas(6, 12, 4)
    member(axis, 1, 9, 2, depth=0.4)
    (box,) = [p for p in figure.findobj(Rectangle) if p.get_gid() == "member"]
    assert (box.get_x(), box.get_y()) == pytest.approx((1, 1.8))
    assert (box.get_width(), box.get_height()) == pytest.approx((8, 0.4))


def test_a_pinned_support_is_a_triangle_under_the_point() -> None:
    # Property: the triangle's tip touches the member, its base is below.
    figure, axis = canvas(6, 12, 4)
    support(axis, "pinned", 2, 2, side="left")
    (triangle,) = [p for p in figure.findobj(Polygon) if p.get_gid() == "support"]
    xy = triangle.get_xy()
    assert max(y for _, y in xy) == pytest.approx(2)
    assert min(y for _, y in xy) < 2


def test_a_roller_adds_a_line_under_its_triangle() -> None:
    # Property: a roller is told from a pin by the line it rolls on.
    figure, axis = canvas(6, 12, 4)
    support(axis, "roller", 2, 2, side="left")
    support(axis, "pinned", 6, 2, side="left")
    rolled = [line for line in axis.lines if line.get_gid() == "roller-line"]
    assert len(rolled) == 1


def test_a_clamped_wall_sits_on_the_named_side() -> None:
    # Property: a wall on the left lies left of x, on the right right of x.
    figure, axis = canvas(6, 12, 4)
    support(axis, "clamped", 2, 2, side="left")
    support(axis, "fixed", 10, 2, side="right")
    walls = [p for p in figure.findobj(Rectangle) if p.get_gid() == "wall"]
    assert walls[0].get_x() + walls[0].get_width() == pytest.approx(2)
    assert walls[1].get_x() == pytest.approx(10)


def test_a_free_end_draws_nothing_and_an_unknown_kind_fails() -> None:
    # Property: "free" is a valid support with no symbol; a typo is an error.
    figure, axis = canvas(6, 12, 4)
    support(axis, "free", 2, 2, side="left")
    assert not axis.patches and not axis.lines
    with pytest.raises(FigureError, match="hinge"):
        support(axis, "hinge", 2, 2, side="left")


def test_a_downward_load_ends_on_the_member() -> None:
    # Property: every arrow of a load pointing down ends at y and starts
    # its own height above.
    figure, axis = canvas(6, 12, 6)
    distributed_load(axis, 1, 5, 2, (1.0, 1.5, 2.0), direction="down")
    for i, height in enumerate((1.0, 1.5, 2.0)):
        tail, tip = arrow_ends(figure, f"load-{i}")
        assert tip == pytest.approx((1 + 2 * i, 2), abs=0.05)
        assert tail == pytest.approx((1 + 2 * i, 2 + height))


def test_a_point_load_points_at_its_spot_with_its_label_at_the_tail() -> None:
    # Property: the head is on (x, y); the label is beyond the tail.
    figure, axis = canvas(6, 12, 6)
    point_load(axis, 4, 2, "$P$", direction="down")
    tail, tip = arrow_ends(figure, "point-load")
    assert tip == pytest.approx((4, 2), abs=0.05) and tail[1] > 2
    assert text_position(figure, "point-load-label")[1] > tail[1]


def test_an_unknown_load_direction_fails() -> None:
    # Property: a direction outside the four is an error, not a guess.
    _, axis = canvas(6, 12, 6)
    with pytest.raises(FigureError, match="sideways"):
        point_load(axis, 4, 2, "$P$", direction="sideways")
