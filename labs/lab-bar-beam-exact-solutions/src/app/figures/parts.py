"""Figures: the pieces every drawing is built from.

Used by every figure of the lecture: a canvas, labels, straight and
curved arrows, and a dimension line. A figure is a single axis without
frame or ticks, in drawing units scaled so the drawing fills the
figure's width; the height follows, so units stay square and an angle
drawn is the angle meant.
"""

from __future__ import annotations

import math

from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch
from matplotlib.path import Path

from app.figures.svg import new_figure

# Okabe-Ito colours, readable by every kind of colour vision.
BLUE = "#0072B2"
ORANGE = "#D55E00"
GREEN = "#009E73"
PINK = "#CC79A7"
GREY = "#999999"
INK = "#222222"
# A light fill for the cut-out slice, so arrows and labels stay readable.
SLICE_FILL = "#E8F1F8"
# How each beam theory is drawn in every figure that shows both:
# (tag, theory, colour, dashed).
THEORIES = (("EB", "euler-bernoulli", BLUE, False), ("T", "timoshenko", ORANGE, True))

# Named on every text, so no matplotlibrc or default can swap the glyphs.
TEXT_FONT = "DejaVu Sans"
MATH_FONTS = "dejavusans"

LABEL_POINTS = 13
SMALL_POINTS = 11

# Points along an arc: enough that it reads as a circle at any size.
_ARC_STEPS = 48


def canvas(
    width_inches: float, units_wide: float, units_high: float
) -> tuple[Figure, Axes]:
    """Returns a new figure and an axis spanning it, `units_wide` across."""
    height_inches = width_inches * units_high / units_wide
    figure = new_figure(width_inches, height_inches)
    axis = figure.add_axes((0.0, 0.0, 1.0, 1.0))
    axis.set_xlim(0, units_wide)
    axis.set_ylim(0, units_high)
    axis.set_axis_off()
    return figure, axis


def label(
    axis: Axes,
    x: float,
    y: float,
    text: str,
    *,
    gid: str | None = None,
    points: int = LABEL_POINTS,
    ha: str = "center",
    colour: str = INK,
) -> None:
    """Writes a label centred vertically at (x, y)."""
    axis.text(
        x,
        y,
        text,
        ha=ha,
        va="center",
        fontsize=points,
        color=colour,
        gid=gid,
        family=TEXT_FONT,
        math_fontfamily=MATH_FONTS,
    )


def _add_arrow(axis: Axes, arrow_patch: FancyArrowPatch, gid: str | None) -> None:
    """Adds an arrow patch to `axis` under the id `gid`."""
    arrow_patch.set_gid(gid)
    axis.add_patch(arrow_patch)


def arrow(
    axis: Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    *,
    gid: str | None = None,
    colour: str = INK,
    style: str = "-|>",
    width: float = 1.6,
) -> None:
    """Draws a straight arrow from `start` to `end`, the head at `end`."""
    patch = FancyArrowPatch(
        start,
        end,
        arrowstyle=style,
        mutation_scale=16,
        linewidth=width,
        color=colour,
        shrinkA=0,
        shrinkB=0,
    )
    _add_arrow(axis, patch, gid)


def curved_arrow(
    axis: Axes,
    centre: tuple[float, float],
    radius: float,
    start_deg: float,
    end_deg: float,
    *,
    gid: str | None = None,
    colour: str = INK,
) -> None:
    """Draws an arc about `centre` from `start_deg` to `end_deg`, head at the end.

    Angles are on the page, counter-clockwise from +x; an end angle larger
    than the start turns counter-clockwise, a smaller one clockwise.
    """
    cx, cy = centre
    points = []
    for step in range(_ARC_STEPS + 1):
        angle = math.radians(start_deg + (end_deg - start_deg) * step / _ARC_STEPS)
        points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    patch = FancyArrowPatch(
        path=Path(points),
        arrowstyle="-|>",
        mutation_scale=16,
        linewidth=1.6,
        color=colour,
        shrinkA=0,
        shrinkB=0,
    )
    _add_arrow(axis, patch, gid)


def dimension(
    axis: Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    text: str,
    *,
    gid: str | None = None,
) -> None:
    """Draws a horizontal dimension line with end ticks and its text below."""
    (x0, y), (x1, _) = start, end
    arrow(axis, (x0, y), (x1, y), style="<|-|>", width=1.0, colour=GREY)
    for x in (x0, x1):
        axis.plot([x, x], [y - 0.2, y + 0.2], color=GREY, linewidth=1.0)
    label(axis, (x0 + x1) / 2, y - 0.4, text, gid=gid)
