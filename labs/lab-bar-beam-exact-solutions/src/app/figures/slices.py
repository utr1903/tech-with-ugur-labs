"""Lecture steps 1 and 2: the cut-out slices of the bar and the beam.

A slice of length dx is cut from the member and every force on it is
drawn in its positive sense, so these are also the figures that fix the
sign conventions. On the face whose outward normal is +x, N points +x,
V points +z (down the page, since z points down) and a positive M
stretches the fibre at z > 0. On the face with outward normal -x every
force points the other way. Summing forces gives N' + q = 0 and
V' = -q; summing moments gives M' = V.
"""

from __future__ import annotations

from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from app.figures.loads import distributed_load
from app.figures.parts import (
    BLUE,
    INK,
    ORANGE,
    SLICE_FILL,
    SMALL_POINTS,
    arrow,
    canvas,
    curved_arrow,
    dimension,
    label,
)

WIDTH_INCHES = 7.0
# The slice runs from x = 5 to x = 9 in drawing units in both figures.
_LEFT, _RIGHT = 5.0, 9.0
_WIDE = 14.0
CAPTION = "positive as drawn"


def _slice(axis: Axes, bottom: float, depth: float) -> None:
    """Draws the cut-out slice as a lightly filled box."""
    axis.add_patch(
        Rectangle(
            (_LEFT, bottom),
            _RIGHT - _LEFT,
            depth,
            facecolor=SLICE_FILL,
            edgecolor=INK,
            linewidth=1.4,
            gid="slice",
        )
    )


def _caption(axis: Axes) -> None:
    """Writes the reminder that every arrow shows the positive sense."""
    label(
        axis, _WIDE - 0.3, 0.45, CAPTION, gid="caption", points=SMALL_POINTS, ha="right"
    )


def draw_bar_slice() -> Figure:
    """Draws the bar slice: N, N + dN and q dx, all positive along x."""
    figure, axis = canvas(WIDTH_INCHES, _WIDE, 5.0)
    y = 2.6
    _slice(axis, y - 0.7, 1.4)
    # N acts on the face with outward normal -x, so positive N points -x.
    arrow(axis, (_LEFT, y), (_LEFT - 2.0, y), gid="arrow-N-left", colour=ORANGE)
    label(axis, _LEFT - 2.4, y, "$N$", gid="N-left")
    # N + dN acts on the face with outward normal +x: positive is +x.
    arrow(axis, (_RIGHT, y), (_RIGHT + 2.0, y), gid="arrow-N-right", colour=ORANGE)
    label(axis, _RIGHT + 2.2, y, r"$N + \mathrm{d}N$", gid="N-right", ha="left")
    # q is positive along x; over the slice it adds up to q dx.
    arrow(axis, (6.4, y - 0.3), (7.6, y - 0.3), gid="arrow-q", colour=BLUE)
    label(axis, 7.0, y + 0.3, r"$q\,\mathrm{d}x$", gid="q")
    dimension(axis, (_LEFT, 1.3), (_RIGHT, 1.3), r"$\mathrm{d}x$", gid="dx")
    # The axis and the displacement it measures, both positive to the right.
    arrow(axis, (0.5, 4.4), (2.0, 4.4), gid="arrow-x")
    label(axis, 2.35, 4.4, "$x$", gid="axis-x")
    arrow(axis, (0.5, 3.7), (1.5, 3.7), gid="arrow-u", colour=ORANGE)
    label(axis, 1.85, 3.7, "$u$", gid="axis-u")
    _caption(axis)
    return figure


def _beam_axes(axis: Axes) -> None:
    """Draws x to the right, z down the page and w along z."""
    origin = (0.7, 6.7)
    arrow(axis, origin, (2.2, 6.7), gid="arrow-x")
    label(axis, 2.55, 6.7, "$x$", gid="axis-x")
    # z points down, so its head is below its tail on the page.
    arrow(axis, origin, (0.7, 5.2), gid="arrow-z")
    label(axis, 0.7, 4.85, "$z$", gid="axis-z")
    # w is positive along z.
    arrow(axis, (1.7, 6.2), (1.7, 5.2), gid="arrow-w", colour=ORANGE)
    label(axis, 2.05, 5.6, "$w$", gid="axis-w")


def draw_beam_slice() -> Figure:
    """Draws the beam slice: V, M on the left face, V + dV, M + dM on the right."""
    figure, axis = canvas(WIDTH_INCHES, _WIDE, 7.5)
    y, depth = 3.2, 1.2
    _slice(axis, y - depth / 2, depth)
    # q is positive along z (down); over the slice it adds up to q dx.
    distributed_load(axis, 5.4, 8.6, y + depth / 2, (0.9,) * 4, direction="down")
    label(axis, 7.0, y + depth / 2 + 1.25, r"$q\,\mathrm{d}x$", gid="q")
    # Left face, outward normal -x: positive V points -z, up the page.
    arrow(
        axis,
        (_LEFT - 0.45, y - 0.8),
        (_LEFT - 0.45, y + 0.8),
        gid="arrow-V-left",
        colour=ORANGE,
    )
    label(axis, _LEFT - 0.45, y - 1.15, "$V$", gid="V-left")
    # Right face, outward normal +x: positive V points +z, down the page.
    arrow(
        axis,
        (_RIGHT + 0.45, y + 0.8),
        (_RIGHT + 0.45, y - 0.8),
        gid="arrow-V-right",
        colour=ORANGE,
    )
    label(axis, _RIGHT + 0.45, y - 1.15, r"$V + \mathrm{d}V$", gid="V-right")
    # Positive M stretches the fibre at z > 0 (the bottom). On the right
    # face that pulls the bottom to +x and pushes the top to -x:
    # counter-clockwise on the page. On the left face it is clockwise.
    curved_arrow(axis, (_LEFT, y), 1.1, 215, 145, gid="arrow-M-left", colour=ORANGE)
    label(axis, _LEFT - 1.5, y, "$M$", gid="M-left")
    curved_arrow(axis, (_RIGHT, y), 1.1, -35, 35, gid="arrow-M-right", colour=ORANGE)
    label(axis, _RIGHT + 1.35, y, r"$M + \mathrm{d}M$", gid="M-right", ha="left")
    dimension(axis, (_LEFT, 1.4), (_RIGHT, 1.4), r"$\mathrm{d}x$", gid="dx")
    _beam_axes(axis)
    _caption(axis)
    return figure
