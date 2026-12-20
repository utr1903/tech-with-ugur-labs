"""Figures: a graph's own units laid onto the page.

Used by every figure that plots a function (steps 5 and 6 of the
lecture). A figure here is one drawing-unit canvas; a `Frame` is a
rectangle of that canvas with its own x and y range, and `curve` draws
data through it. Nothing is drawn around the frame: the curves and a
baseline are all there is.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

import numpy as np
from matplotlib.axes import Axes

from app.figures.parts import BLUE, GREY

# Digits kept before plotting: the bytes of a figure must not depend on
# the last bit of a float.
DIGITS = 6


@dataclass(frozen=True)
class Frame:
    """A rectangle of the page showing data over `x_range` and `y_range`."""

    left: float
    bottom: float
    width: float
    height: float
    x_range: tuple[float, float]
    y_range: tuple[float, float]

    def px(self, x: float) -> float:
        """Returns where data position `x` lies across the page."""
        low, high = self.x_range
        return self.left + self.width * (x - low) / (high - low)

    def py(self, y: float) -> float:
        """Returns where data value `y` lies up the page."""
        low, high = self.y_range
        return self.bottom + self.height * (y - low) / (high - low)


def tidy(values: Iterable[float]) -> list[float]:
    """Rounds `values` to a fixed number of digits; -0.0 becomes 0.0."""
    return [float(v) + 0.0 for v in np.round(list(values), DIGITS)]


def padded(values: Sequence[float], share: float = 0.2) -> tuple[float, float]:
    """Returns a range holding 0 and `values`, with `share` of room each end."""
    low, high = min(0.0, *values), max(0.0, *values)
    room = share * (high - low)
    return low - room, high + room


def curve(
    axis: Axes,
    frame: Frame,
    xs: Iterable[float],
    ys: Iterable[float],
    *,
    gid: str,
    colour: str = BLUE,
    width: float = 2.2,
) -> None:
    """Draws the data (xs, ys) through `frame` as a line with id `gid`."""
    axis.plot(
        [frame.px(x) for x in tidy(xs)],
        [frame.py(y) for y in tidy(ys)],
        color=colour,
        linewidth=width,
        gid=gid,
    )


def baseline(axis: Axes, frame: Frame, *, gid: str, y: float = 0.0) -> None:
    """Draws the grey line y = `y` across the whole frame."""
    axis.plot(
        [frame.left, frame.left + frame.width],
        [frame.py(y)] * 2,
        color=GREY,
        linewidth=1.0,
        gid=gid,
    )
