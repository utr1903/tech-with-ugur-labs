"""Figures: the page a load case is drawn on, three panels on one x scale.

Used by every case figure of the lecture (step 3, solving a case).
Each panel is drawn in the same drawing units, 14 across the page,
and the member always runs from LEFT to RIGHT, so the structure, its
internal forces and its deformed shape line up under each other. Units
are square: one unit up the page is as long as one unit across.
"""

from __future__ import annotations

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.figures.svg import new_figure

WIDTH_INCHES = 8.0
WIDE = 14.0
UNITS_PER_INCH = WIDE / WIDTH_INCHES
# The member, x = 0 to x = L, runs from LEFT to RIGHT in drawing units;
# the room either side holds the end supports and the end values.
LEFT = 2.5
RIGHT = 11.5
SPAN = RIGHT - LEFT

type Limits = tuple[float, float]


def page_x(x: float, length: float) -> float:
    """Where position x of a member of `length` lies on the page."""
    return LEFT + SPAN * x / length


def panels(count: int) -> tuple[Figure, list[Axes]]:
    """Returns a figure with `count` empty panels, to be placed by `stack`."""
    figure = new_figure(WIDTH_INCHES, float(count))
    axes = [figure.add_axes((0.0, i / count, 1.0, 1 / count)) for i in range(count)]
    return figure, axes


def stack(figure: Figure, axes: Sequence[Axes], limits: Sequence[Limits]) -> None:
    """Stacks the panels top to bottom, each as high as its y `limits`.

    The figure's height follows, so a unit is the same length in every
    panel and in both directions.
    """
    heights = [high - low for low, high in limits]
    total = sum(heights)
    figure.set_size_inches(WIDTH_INCHES, total / UNITS_PER_INCH)
    top = total
    for axis, (low, high), height in zip(axes, limits, heights, strict=True):
        top -= height
        axis.set_position((0.0, top / total, 1.0, height / total))
        axis.set_xlim(0, WIDE)
        axis.set_ylim(low, high)
        axis.set_axis_off()
