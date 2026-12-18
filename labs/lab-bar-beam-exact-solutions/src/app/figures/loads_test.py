"""Checks for the drawn loads: spread along a member or at one point."""

from __future__ import annotations

import pytest

from app.errors import FigureError
from app.figures.conftest import Point, arrow_ends, text_position
from app.figures.loads import distributed_load, point_load
from app.figures.parts import canvas

_RAMP = (1.0, 2.0, 3.0, 4.0)


def _behind(point: Point, step: tuple[int, int]) -> float:
    """Returns how far `point` lies behind (6, 4), against the force `step`."""
    return -step[0] * (point[0] - 6) - step[1] * (point[1] - 4)


@pytest.mark.parametrize(("direction", "sign"), [("down", -1), ("up", 1)])
def test_a_transverse_load_ends_on_y_and_is_as_long_as_its_heights(
    direction: str, sign: int
) -> None:
    # Property: across the member, arrow i stands at x0 + i (x1 - x0)/(n-1),
    # ends on y, points `direction` and is heights[i] long.
    figure, axis = canvas(6, 12, 12)
    distributed_load(axis, 1, 7, 6, _RAMP, direction=direction)
    for i, height in enumerate(_RAMP):
        tail, tip = arrow_ends(figure, f"load-{i}")
        assert tip == pytest.approx((1 + 2 * i, 6), abs=0.05)
        assert tail == pytest.approx((1 + 2 * i, 6 - sign * height))


@pytest.mark.parametrize(("direction", "sign"), [("right", 1), ("left", -1)])
def test_an_axial_load_stays_inside_its_span_and_grows_with_its_heights(
    direction: str, sign: int
) -> None:
    # Property: along the member, every arrow lies on y inside [x0, x1],
    # points `direction`, and its length is proportional to its height.
    figure, axis = canvas(6, 12, 4)
    distributed_load(axis, 2, 10, 3, _RAMP, direction=direction)
    lengths = []
    for i in range(len(_RAMP)):
        tail, tip = arrow_ends(figure, f"load-{i}")
        assert tail[1] == pytest.approx(3) and tip[1] == pytest.approx(3)
        assert min(tail[0], tip[0]) >= 2 and max(tail[0], tip[0]) <= 10
        assert sign * (tip[0] - tail[0]) > 0
        lengths.append(abs(tip[0] - tail[0]))
    # The head is drawn a line width short, so compare ratios loosely.
    for length, height in zip(lengths, _RAMP, strict=True):
        assert length / lengths[-1] == pytest.approx(height / _RAMP[-1], abs=0.03)


def test_a_zero_height_draws_no_arrow() -> None:
    # Property: a ramp starting at 0 has no arrow at its zero end.
    figure, axis = canvas(6, 12, 6)
    distributed_load(axis, 1, 7, 2, (0.0, 1.0, 2.0), direction="down")
    gids = {p.get_gid() for p in axis.patches}
    assert gids == {"load-1", "load-2"}
    distributed_load(axis, 1, 7, 4, (0.0, 1.0), direction="right", prefix="ax-")
    assert "ax-load-0" not in {p.get_gid() for p in axis.patches}
    arrow_ends(figure, "ax-load-1")


def test_a_prefix_keeps_two_loads_apart() -> None:
    # Property: every id a load writes starts with its prefix.
    _, axis = canvas(6, 12, 6)
    distributed_load(axis, 1, 7, 2, (1.0, 1.0), direction="down", prefix="q-")
    ids = {a.get_gid() for a in [*axis.patches, *axis.lines] if a.get_gid()}
    assert ids == {"q-load-0", "q-load-1", "q-load-line"}


@pytest.mark.parametrize(
    "heights", [(1.0,), (1.0, -1.0)], ids=["one arrow", "negative height"]
)
def test_an_unusable_load_fails(heights: tuple[float, ...]) -> None:
    # Property: fewer than two arrows, or a negative length, is an error.
    _, axis = canvas(6, 12, 6)
    with pytest.raises(FigureError):
        distributed_load(axis, 1, 7, 2, heights, direction="down")


def test_an_axial_load_of_zeros_fails() -> None:
    # Property: an axial row needs a positive height to scale against.
    _, axis = canvas(6, 12, 6)
    with pytest.raises(FigureError, match="positive"):
        distributed_load(axis, 1, 7, 2, (0.0, 0.0), direction="left")


@pytest.mark.parametrize(
    ("direction", "step"),
    [("down", (0, -1)), ("up", (0, 1)), ("right", (1, 0)), ("left", (-1, 0))],
)
def test_a_point_load_points_at_its_spot_with_its_label_beyond_the_tail(
    direction: str, step: tuple[int, int]
) -> None:
    # Property: the head is on (x, y), the tail lies on the side the force
    # comes from, and the label is farther out than the tail.
    figure, axis = canvas(6, 12, 8)
    point_load(axis, 6, 4, "$P$", direction=direction)
    tail, tip = arrow_ends(figure, "point-load")
    assert tip == pytest.approx((6, 4), abs=0.05)
    assert _behind(tail, step) > 0
    assert _behind(text_position(figure, "point-load-label"), step) > _behind(
        tail, step
    )


def test_an_unknown_load_direction_fails() -> None:
    # Property: a direction outside the four is an error, not a guess.
    _, axis = canvas(6, 12, 6)
    with pytest.raises(FigureError, match="sideways"):
        point_load(axis, 4, 2, "$P$", direction="sideways")
