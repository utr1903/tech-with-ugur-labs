"""The pieces every figure is built from: a canvas, cells, labels, arrows.

One drawing unit is one cell. A figure is a single axis without frame
or ticks whose units are cells, scaled so the whole drawing fills the
figure's width; the height follows from the drawing, so cells stay
square.
"""

from __future__ import annotations

from matplotlib.axes import Axes
from matplotlib.colors import to_rgba
from matplotlib.figure import Figure
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle

from app.figures.svg import new_figure

# The palette of the report's plot, so the lab's figures look alike.
BLUE = "#0072B2"
ORANGE = "#D55E00"
GREEN = "#009E73"
PINK = "#CC79A7"
GREY = "#999999"
# Two more Okabe-Ito colours, so a key of five letters gets five tints.
SKY = "#56B4E9"
AMBER = "#E69F00"
INK = "#222222"
# A coloured cell is filled with a light tint, so its bit stays readable.
TINT = 0.22
# One tint per key position i mod L, for keys of up to five letters.
KEY_COLOURS = (BLUE, ORANGE, GREEN, PINK, AMBER)

# Named on every text, so no matplotlibrc or default can swap the glyphs.
TEXT_FONT = "DejaVu Sans"
MONO_FONT = "DejaVu Sans Mono"
MATH_FONTS = "dejavusans"

BIT_POINTS = 14
LABEL_POINTS = 12
SMALL_POINTS = 10


def canvas(
    width_inches: float, units_wide: float, units_high: float
) -> tuple[Figure, Axes]:
    """Returns a new figure and an axis spanning it, `units_wide` cells across."""
    height_inches = width_inches * units_high / units_wide
    figure = new_figure(width_inches, height_inches)
    axis = figure.add_axes((0.0, 0.0, 1.0, 1.0))
    axis.set_xlim(0, units_wide)
    axis.set_ylim(0, units_high)
    axis.set_axis_off()
    return figure, axis


def cell(
    axis: Axes,
    x: float,
    y: float,
    text: str,
    gid: str,
    *,
    colour: str | None = None,
    width: float = 1.0,
    points: int = BIT_POINTS,
) -> None:
    """Draws a square cell with its lower-left corner at (x, y) and a value."""
    axis.add_patch(
        Rectangle(
            (x, y),
            width,
            1.0,
            # A tint, not the full colour: the edge and the bit stay dark.
            facecolor="white" if colour is None else to_rgba(colour, TINT),
            edgecolor=INK,
            linewidth=1.2,
            # The box carries the text's id too, so a test can read its fill.
            gid=f"{gid}-box",
        )
    )
    axis.text(
        x + width / 2,
        y + 0.5,
        text,
        ha="center",
        va="center",
        family=MONO_FONT,
        fontsize=points,
        color=INK,
        gid=gid,
    )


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


def arrow(
    axis: Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    *,
    head: bool = True,
) -> None:
    """Draws a line from `start` to `end`, with an arrowhead at `end`."""
    axis.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>" if head else "-",
            mutation_scale=14,
            linewidth=1.3,
            color=INK,
            shrinkA=0,
            shrinkB=0,
        )
    )


def xor_node(axis: Axes, x: float, y: float) -> None:
    """Draws the XOR sign as a circled plus centred at (x, y)."""
    axis.add_patch(
        Circle((x, y), 0.28, facecolor="white", edgecolor=INK, linewidth=1.3)
    )
    arrow(axis, (x - 0.28, y), (x + 0.28, y), head=False)
    arrow(axis, (x, y - 0.28), (x, y + 0.28), head=False)
