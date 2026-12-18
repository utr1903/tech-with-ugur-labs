"""Figures: the member, its supports and its loads, as a structure is drawn.

Used by the slices of the derivation and by every load case. A pin is
a triangle, a roller a triangle on the line it rolls on, a clamp a
hatched wall; a free end draws nothing.
"""

from __future__ import annotations

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.patches import Polygon, Rectangle

from app.errors import FigureError
from app.figures.parts import BLUE, INK, arrow, label

# Sizes of the support symbols, in drawing units.
_TRIANGLE = 0.45
_WALL_WIDE = 0.25
_WALL_HIGH = 1.4
_HATCHES = 6

# Unit steps for the four load directions, on the page.
_STEPS = {"down": (0, -1), "up": (0, 1), "right": (1, 0), "left": (-1, 0)}
_POINT_LENGTH = 1.2


def _step(direction: str) -> tuple[int, int]:
    """Returns the unit step of `direction`, or fails on an unknown one."""
    if direction not in _STEPS:
        raise FigureError(f"unknown load direction {direction!r}")
    return _STEPS[direction]


def member(axis: Axes, x0: float, x1: float, y: float, *, depth: float) -> None:
    """Draws the member from x0 to x1 as a band of `depth` centred on y."""
    axis.add_patch(
        Rectangle(
            (x0, y - depth / 2),
            x1 - x0,
            depth,
            facecolor="white",
            edgecolor=INK,
            linewidth=1.4,
            gid="member",
        )
    )


def _wall(axis: Axes, x: float, y: float, side: str) -> None:
    """Draws a hatched wall touching x, on `side` of it, centred on y."""
    left = x - _WALL_WIDE if side == "left" else x
    bottom = y - _WALL_HIGH / 2
    axis.add_patch(
        Rectangle(
            (left, bottom),
            _WALL_WIDE,
            _WALL_HIGH,
            facecolor="white",
            edgecolor=INK,
            linewidth=1.2,
            gid="wall",
        )
    )
    # Hatching drawn as lines, not a fill pattern, so the bytes never vary.
    rise = _WALL_HIGH / _HATCHES
    for i in range(_HATCHES):
        y0 = bottom + i * rise
        axis.plot([left, left + _WALL_WIDE], [y0, y0 + rise], color=INK, lw=0.8)


def _triangle(axis: Axes, x: float, y: float) -> None:
    """Draws a support triangle with its tip at (x, y)."""
    corners = [
        (x, y),
        (x - _TRIANGLE / 2, y - _TRIANGLE),
        (x + _TRIANGLE / 2, y - _TRIANGLE),
    ]
    axis.add_patch(
        Polygon(corners, closed=True, facecolor="white", edgecolor=INK, gid="support")
    )


def support(axis: Axes, kind: str, x: float, y: float, *, side: str) -> None:
    """Draws the support `kind` where the member meets it at (x, y).

    `side` says which side of x a wall stands on; triangles hang below y.
    """
    if kind in ("fixed", "clamped"):
        _wall(axis, x, y, side)
    elif kind in ("pinned", "roller"):
        _triangle(axis, x, y)
        if kind == "roller":
            base = y - _TRIANGLE - 0.1
            axis.plot(
                [x - _TRIANGLE, x + _TRIANGLE],
                [base, base],
                color=INK,
                lw=1.2,
                gid="roller-line",
            )
    elif kind != "free":
        raise FigureError(f"unknown support {kind!r}")


def distributed_load(
    axis: Axes,
    x0: float,
    x1: float,
    y: float,
    heights: Sequence[float],
    *,
    direction: str,
) -> None:
    """Draws a distributed load as arrows evenly spaced from x0 to x1.

    Down or up: each arrow ends on y and is as long as its height, so a
    ramp is drawn by rising heights; a line joins the tails. Right or
    left: arrows of that length lie along y.
    """
    dx, dy = _step(direction)
    count = len(heights)
    if count < 2:
        raise FigureError(f"a distributed load needs two arrows, got {count}")
    tails = []
    for i, height in enumerate(heights):
        x = x0 + (x1 - x0) * i / (count - 1)
        tip = (x, y) if dy else (x + dx * height / 2, y)
        tail = (tip[0] - dx * height, tip[1] - dy * height)
        arrow(axis, tail, tip, gid=f"load-{i}", colour=BLUE, width=1.3)
        tails.append(tail)
    if dy:
        axis.plot(*zip(*tails, strict=True), color=BLUE, lw=1.3, gid="load-line")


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
