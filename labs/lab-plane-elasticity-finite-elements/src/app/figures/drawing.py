"""Figures: the pieces of the element drawings, with z pointing down.

Used by the stress element, the mapping, the Gauss points, the patch and
the locking figures. These show coordinates, so their axis is inverted:
a larger z (or xi_2) is drawn lower on the page, as in the lab's
convention. Data are rounded before plotting, so bytes do not depend on
the last bit of a float.
"""

from __future__ import annotations

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Polygon

from app.figures.frame import tidy
from app.figures.parts import GREY, INK, arrow, canvas, label

type Point = tuple[float, float]

NODE_POINTS = 8


def down_canvas(
    width_inches: float, units_wide: float, units_high: float
) -> tuple[Figure, Axes]:
    """Returns a canvas whose vertical axis points down, like z."""
    figure, axis = canvas(width_inches, units_wide, units_high)
    axis.set_ylim(units_high, 0)
    return figure, axis


def rounded(points: Sequence[Point]) -> list[Point]:
    """Returns `points` with every coordinate rounded for plotting."""
    return [
        (x, z)
        for x, z in zip(
            tidy(p[0] for p in points), tidy(p[1] for p in points), strict=True
        )
    ]


def outline(
    axis: Axes,
    points: Sequence[Point],
    gid: str,
    *,
    edge: str = INK,
    fill: str | None = None,
    width: float = 1.8,
    dashed: bool = False,
) -> None:
    """Draws the closed polygon through `points` under the id `gid`."""
    axis.add_patch(
        Polygon(
            rounded(points),
            closed=True,
            facecolor=fill if fill else "none",
            edgecolor=edge,
            linewidth=width,
            linestyle="--" if dashed else "-",
            gid=gid,
        )
    )


def path(
    axis: Axes,
    points: Sequence[Point],
    gid: str,
    *,
    colour: str = INK,
    width: float = 2.0,
    dashed: bool = False,
) -> None:
    """Draws the open line through `points` under the id `gid`."""
    shown = rounded(points)
    axis.plot(
        [p[0] for p in shown],
        [p[1] for p in shown],
        color=colour,
        linewidth=width,
        linestyle="--" if dashed else "-",
        gid=gid,
    )


def dots(axis: Axes, points: Sequence[Point], gid: str, *, colour: str = INK) -> None:
    """Draws a filled dot at every one of `points` under the id `gid`."""
    shown = rounded(points)
    axis.plot(
        [p[0] for p in shown],
        [p[1] for p in shown],
        color=colour,
        linestyle="none",
        marker="o",
        markersize=NODE_POINTS,
        gid=gid,
    )


def away(centre: Point, point: Point, distance: float) -> Point:
    """Returns the point `distance` beyond `point`, seen from `centre`."""
    dx, dz = point[0] - centre[0], point[1] - centre[1]
    length = (dx * dx + dz * dz) ** 0.5
    return point[0] + distance * dx / length, point[1] + distance * dz / length


def axes_note(axis: Axes, x: float, z: float, *, arm: float = 1.0) -> None:
    """Draws the x and z axes from (x, z), z pointing down, and names them."""
    arrow(axis, (x, z), (x + arm, z), colour=GREY, gid="axis-x")
    arrow(axis, (x, z), (x, z + arm), colour=GREY, gid="axis-z")
    label(axis, x + arm + 0.25, z, "$x$", gid="axis-x-name")
    label(axis, x + 0.25, z + arm + 0.2, "$z$ (down)", ha="left", gid="axis-z-name")
