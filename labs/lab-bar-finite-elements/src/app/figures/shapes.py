"""Lecture: the reference element and shape functions: hats on a mesh, three parabolas
on the reference element.

On a mesh of linear elements the global function psi_i is 1 at node i,
0 at every other node and linear between: a hat. Each hat is assembled
from the local functions (19) of the elements that share node i. On
the reference element the quadratic functions (20) are 1 at their own
node and 0 at the other two.
"""

from __future__ import annotations

import numpy as np
from matplotlib.figure import Figure

from app.figures.frame import Frame, baseline, curve
from app.figures.parts import (
    BLUE,
    GREEN,
    GREY,
    ORANGE,
    PINK,
    SMALL_POINTS,
    canvas,
    label,
)
from app.numeric.mesh import uniform_mesh
from app.numeric.shape import shape_values

WIDTH_INCHES = 8.0
WIDE = 14.0
HIGH = 5.4
ELEMENTS = 4
BOTTOM, HEIGHT = 1.3, 3.0
_Y_RANGE = (-0.3, 1.4)
HAT_FRAME = Frame(0.9, BOTTOM, 6.6, HEIGHT, (0.0, 1.0), _Y_RANGE)
QUADRATIC_FRAME = Frame(9.4, BOTTOM, 3.6, HEIGHT, (-1.0, 1.0), _Y_RANGE)
# Okabe-Ito colours, one per hat.
_SKY = "#56B4E9"
HAT_COLOURS = (BLUE, ORANGE, GREEN, PINK, _SKY)
_ENDS = (-1.0, 1.0)


def hat_values() -> list[list[float]]:
    """Returns, per node, the hat's value at every node of the mesh."""
    mesh = uniform_mesh(1.0, ELEMENTS, 1)
    values = [[0.0] * len(mesh.nodes) for _ in mesh.nodes]
    for connectivity in mesh.elements:
        for end, xi in enumerate(_ENDS):
            # (19) the hat of node g is the local function a on each element
            for a, psi in enumerate(shape_values(1, xi)):
                values[connectivity[a]][connectivity[end]] = psi
    return values


def _hats(figure: Figure) -> None:
    """Draws the hats, their node numbers and their peak labels."""
    (axis,) = figure.axes
    mesh = uniform_mesh(1.0, ELEMENTS, 1)
    nodes = [float(x) for x in mesh.nodes]
    baseline(axis, HAT_FRAME, gid="baseline-hats")
    for i, values in enumerate(hat_values(), start=1):
        colour = HAT_COLOURS[i - 1]
        # A hat lives on the elements around its node: draw only those.
        support = slice(max(0, i - 2), i + 1)
        curve(
            axis,
            HAT_FRAME,
            nodes[support],
            values[support],
            gid=f"hat-{i}",
            colour=colour,
        )
        x = HAT_FRAME.px(nodes[i - 1])
        label(
            axis,
            x,
            HAT_FRAME.py(1.17),
            rf"$\psi_{i}$",
            colour=colour,
            gid=f"hat-label-{i}",
        )
        label(axis, x, BOTTOM - 0.45, f"${i}$", points=SMALL_POINTS)
    label(
        axis,
        HAT_FRAME.px(0.5),
        5.0,
        r"hat functions $\psi_i$ on 4 elements",
        gid="title-hats",
    )


def _quadratics(figure: Figure) -> None:
    """Draws the three quadratic shape functions of the reference element."""
    (axis,) = figure.axes
    xis = [float(v) for v in np.linspace(-1.0, 1.0, 41)]
    baseline(axis, QUADRATIC_FRAME, gid="baseline-quadratic")
    for a, colour in enumerate((BLUE, ORANGE, GREEN), start=1):
        ys = [shape_values(2, xi)[a - 1] for xi in xis]
        curve(axis, QUADRATIC_FRAME, xis, ys, gid=f"quadratic-{a}", colour=colour)
        x = QUADRATIC_FRAME.px(-1.0 + (a - 1))
        label(axis, x, QUADRATIC_FRAME.py(1.17), rf"$\psi_{a}$", colour=colour)
    for xi in (-1, 0, 1):
        label(
            axis, QUADRATIC_FRAME.px(xi), BOTTOM - 0.45, f"${xi}$", points=SMALL_POINTS
        )
    label(
        axis,
        QUADRATIC_FRAME.px(1.0) + 0.45,
        BOTTOM - 0.45,
        r"$\xi$",
        points=SMALL_POINTS,
        colour=GREY,
    )
    label(
        axis,
        QUADRATIC_FRAME.px(0.0),
        5.0,
        r"quadratic $\psi_a(\xi)$",
        gid="title-quadratic",
    )


def draw_shape_functions() -> Figure:
    """Draws the hat functions and the quadratic shape functions."""
    figure, _ = canvas(WIDTH_INCHES, WIDE, HIGH)
    _hats(figure)
    _quadratics(figure)
    return figure
