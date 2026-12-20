"""Lecture: the reference element and shape functions: the mapping x(xi) onto one
element.

The reference element -1 <= xi <= 1 carries the local nodes 1 and 2.
Equation (18) carries it onto the element of the bar between x_1 and
x_2: a shift and a stretch by the length l_e, with dx/dxi = l_e/2.
Dashed connectors show where xi = -1, 0, 1 land.
"""

from __future__ import annotations

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.figures.frame import Frame
from app.figures.parts import (
    BLUE,
    GREY,
    INK,
    ORANGE,
    SMALL_POINTS,
    canvas,
    dimension,
    label,
)
from app.numeric.shape import shape_values

WIDTH_INCHES = 8.0
WIDE = 14.0
HIGH = 6.5
UPPER, LOWER = 5.0, 2.7
# An element that does not start at 0 and is not 1 long, so the mapping
# shows both its shift and its stretch.
X_LEFT, X_RIGHT = 0.3, 1.0
# The reference line, in xi, and the bar, in x, both on the page.
REFERENCE = Frame(4.5, UPPER, 5.0, 0.0, (-1.0, 1.0), (0.0, 1.0))
PHYSICAL = Frame(1.5, LOWER, 9.5, 0.0, (0.0, 1.0), (0.0, 1.0))


def _x_of(xi: float) -> float:
    """Returns x(xi) = sum_a psi_a(xi) x_a for the element."""
    # (18) x(xi) = psi_1(xi) x_1 + psi_2(xi) x_2
    first, second = shape_values(1, xi)
    return first * X_LEFT + second * X_RIGHT


def _line(
    axis: Axes, frame: Frame, y: float, ends: tuple[float, float], gid: str
) -> None:
    """Draws an element as a thick line with a filled dot at each end."""
    xs = [frame.px(e) for e in ends]
    axis.plot(xs, [y, y], color=BLUE, linewidth=4.0, gid=gid)
    axis.plot(
        xs,
        [y, y],
        color=INK,
        linestyle="none",
        marker="o",
        markersize=9,
        gid=f"{gid}-nodes",
    )


def draw_reference_element() -> Figure:
    """Draws the reference element, the element it maps to and the mapping."""
    figure, axis = canvas(WIDTH_INCHES, WIDE, HIGH)
    _line(axis, REFERENCE, UPPER, (-1.0, 1.0), "reference")
    _line(axis, PHYSICAL, LOWER, (X_LEFT, X_RIGHT), "physical")
    for name, xi in (("left", -1.0), ("middle", 0.0), ("right", 1.0)):
        axis.plot(
            [REFERENCE.px(xi), PHYSICAL.px(_x_of(xi))],
            [UPPER, LOWER],
            color=GREY,
            linestyle="--",
            linewidth=1.2,
            gid=f"map-{name}",
        )
    label(axis, 0.4, UPPER + 0.2, "reference", ha="left")
    label(
        axis, 0.4, UPPER - 0.3, r"$-1 \leq \xi \leq 1$", ha="left", points=SMALL_POINTS
    )
    label(axis, 0.4, LOWER + 0.2, "element $e$", ha="left")
    label(axis, 0.4, LOWER - 0.3, "in the bar", ha="left", points=SMALL_POINTS)
    for number, xi in ((1, -1.0), (2, 1.0)):
        label(
            axis,
            REFERENCE.px(xi),
            UPPER + 0.6,
            f"local ${number}$",
            gid=f"local-{number}",
            points=SMALL_POINTS,
        )
    label(axis, REFERENCE.px(0.0), UPPER + 0.6, r"$\xi = 0$", points=SMALL_POINTS)
    for number, x, global_node in ((1, X_LEFT, 2), (2, X_RIGHT, 3)):
        label(
            axis, PHYSICAL.px(x), LOWER - 0.55, f"$x_{number} = {x}$", gid=f"x-{number}"
        )
        label(
            axis,
            PHYSICAL.px(x),
            LOWER - 1.05,
            f"global ${global_node}$",
            gid=f"global-{number}",
            points=SMALL_POINTS,
        )
    dimension(
        axis,
        (PHYSICAL.px(X_LEFT), 0.6),
        (PHYSICAL.px(X_RIGHT), 0.6),
        r"$\ell_e$",
        gid="length",
    )
    label(
        axis,
        12.3,
        4.2,
        r"$x(\xi) = \sum_a \psi_a(\xi)\,x_a$",
        points=SMALL_POINTS,
        colour=ORANGE,
    )
    label(
        axis,
        12.3,
        3.6,
        r"$\mathrm{d}x/\mathrm{d}\xi = \ell_e/2$",
        points=SMALL_POINTS,
        colour=ORANGE,
    )
    return figure
