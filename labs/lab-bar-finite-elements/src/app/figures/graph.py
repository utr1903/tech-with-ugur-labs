"""Figures: the axes, ticks and number text of a graph drawn through a `Frame`.

Used by the case figures (step 11, a solve against the key) and the
convergence figures (step 12). A graph here has a left and a bottom
line, short ticks with their values and nothing else around it.
"""

from __future__ import annotations

from matplotlib.axes import Axes

from app.figures.frame import Frame
from app.figures.parts import GREY, SMALL_POINTS, label

TICK = 0.15


def value_text(value: float) -> str:
    """Writes `value` in maths with three significant digits."""
    text = f"{value:.3g}"
    if "e" not in text:
        return f"${text}$"
    mantissa, exponent = text.split("e")
    return rf"${mantissa} \times 10^{{{int(exponent)}}}$"


def axes_lines(axis: Axes, frame: Frame, *, gid: str) -> None:
    """Draws the frame's left and bottom edges."""
    right, top = frame.left + frame.width, frame.bottom + frame.height
    axis.plot(
        [frame.left, frame.left],
        [frame.bottom, top],
        color=GREY,
        lw=1.2,
        gid=f"{gid}-y",
    )
    axis.plot(
        [frame.left, right], [frame.bottom] * 2, color=GREY, lw=1.2, gid=f"{gid}-x"
    )


def y_tick(axis: Axes, frame: Frame, y: float, text: str) -> None:
    """Marks data value `y` on the left edge with `text` beside it."""
    page = frame.py(y)
    axis.plot([frame.left - TICK, frame.left], [page, page], color=GREY, lw=1.2)
    label(axis, frame.left - TICK - 0.1, page, text, points=SMALL_POINTS, ha="right")


def x_tick(axis: Axes, frame: Frame, x: float, text: str) -> None:
    """Marks data position `x` on the bottom edge with `text` below it."""
    page = frame.px(x)
    axis.plot([page, page], [frame.bottom - TICK, frame.bottom], color=GREY, lw=1.2)
    label(axis, page, frame.bottom - TICK - 0.3, text, points=SMALL_POINTS)
