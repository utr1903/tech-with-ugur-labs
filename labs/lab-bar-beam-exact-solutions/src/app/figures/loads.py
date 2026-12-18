"""Figures: the loads on a member, spread along it or at one point.

Used by the beam slice of the derivation and by every load case of the
lecture. Ids start with a caller's prefix so two loads on one figure
stay apart.
"""

from __future__ import annotations

from collections.abc import Sequence

from matplotlib.axes import Axes

from app.errors import FigureError
from app.figures.parts import BLUE, arrow, label

# Unit steps for the four load directions, on the page.
_STEPS = {"down": (0, -1), "up": (0, 1), "right": (1, 0), "left": (-1, 0)}
_POINT_LENGTH = 1.2


def _step(direction: str) -> tuple[int, int]:
    """Returns the unit step of `direction`, or fails on an unknown one."""
    if direction not in _STEPS:
        raise FigureError(f"unknown load direction {direction!r}")
    return _STEPS[direction]


def _transverse(
    axis: Axes,
    xs: Sequence[float],
    y: float,
    heights: Sequence[float],
    dy: int,
    prefix: str,
) -> None:
    """Draws arrows across the member ending on y, a line joining the tails."""
    tails = []
    for i, (x, height) in enumerate(zip(xs, heights, strict=True)):
        tail = (x, y - dy * height)
        if height > 0:
            arrow(axis, tail, (x, y), gid=f"{prefix}load-{i}", colour=BLUE, width=1.3)
        tails.append(tail)
    axis.plot(*zip(*tails, strict=True), color=BLUE, lw=1.3, gid=f"{prefix}load-line")


def _axial(
    axis: Axes,
    x0: float,
    x1: float,
    y: float,
    heights: Sequence[float],
    dx: int,
    prefix: str,
) -> None:
    """Draws arrows along y, one centred in each equal slot of [x0, x1]."""
    largest = max(heights)
    if largest <= 0:
        raise FigureError("an axial load needs at least one positive height")
    slot = (x1 - x0) / len(heights)
    for i, height in enumerate(heights):
        # The largest load fills 80 % of its slot; the rest scale with it,
        # so arrows never touch and never leave [x0, x1].
        half = 0.4 * slot * height / largest
        centre = x0 + slot * (i + 0.5)
        if height > 0:
            arrow(
                axis,
                (centre - dx * half, y),
                (centre + dx * half, y),
                gid=f"{prefix}load-{i}",
                colour=BLUE,
                width=1.3,
            )


def distributed_load(
    axis: Axes,
    x0: float,
    x1: float,
    y: float,
    heights: Sequence[float],
    *,
    direction: str,
    prefix: str = "",
) -> None:
    """Draws a distributed load between x0 and x1 as a row of arrows.

    Down or up (a load across a beam): arrows evenly spaced from x0 to
    x1, each ending on y (the member's top for down, its underside for
    up) and as long as its height, with a line joining the tails, so
    rising heights draw a ramp. Right or left (a load along a bar): the
    span is cut into one equal slot per height and an arrow is centred
    in each slot, its length proportional to its height, the largest
    filling 80 % of a slot; pass y beside the member, not on it. Either
    way the arrows stay inside [x0, x1], and a height of 0 draws no
    arrow.
    """
    dx, dy = _step(direction)
    count = len(heights)
    if count < 2:
        raise FigureError(f"a distributed load needs two arrows, got {count}")
    if min(heights) < 0:
        raise FigureError("load heights are lengths and cannot be negative")
    if dy:
        xs = [x0 + (x1 - x0) * i / (count - 1) for i in range(count)]
        _transverse(axis, xs, y, heights, dy, prefix)
    else:
        _axial(axis, x0, x1, y, heights, dx, prefix)


def point_load(
    axis: Axes,
    x: float,
    y: float,
    text: str,
    *,
    direction: str,
    gid: str = "point-load",
) -> None:
    """Draws a force arrow ending at (x, y) with `text` beyond its tail."""
    dx, dy = _step(direction)
    tail = (x - dx * _POINT_LENGTH, y - dy * _POINT_LENGTH)
    arrow(axis, tail, (x, y), gid=gid, colour=BLUE)
    label(axis, tail[0] - dx * 0.35, tail[1] - dy * 0.35, text, gid=f"{gid}-label")
