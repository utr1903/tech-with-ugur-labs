"""Lecture: the reference triangle and square mapped to physical elements.

x_i = sum_a x_i^a psi_a(xi) carries each reference element onto a
distorted physical one. At one marked point the two columns of the
Jacobian J_ij = dx_i/dxi_j are drawn as arrows from the image point:
column j is where a unit step in xi_j goes. The same unit steps are
drawn on the reference element, in the same colours. Both xi_2 and z
point down, so the node order looks clockwise on the page.
"""

from __future__ import annotations

import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.figures.drawing import Point, away, dots, down_canvas, outline
from app.figures.parts import (
    BLUE,
    GREEN,
    GREY,
    ORANGE,
    SLICE_FILL,
    SMALL_POINTS,
    arrow,
    label,
)
from app.numeric.mapping import jacobian
from app.numeric.shape import Q4_NODES, shape_gradients, shape_values

WIDTH_INCHES = 8.0
WIDE = 14.0
HIGH = 11.0
# Where each reference element sits and how large a unit of xi is.
TRIANGLE_ORIGIN = (1.6, 1.8)
TRIANGLE_SCALE = 2.2
SQUARE_CENTRE = (2.9, 8.0)
SQUARE_SCALE = 1.3

REFERENCE: dict[str, list[Point]] = {
    "t3": [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)],
    "q4": [(s, t) for s, t in Q4_NODES],
}
# Physical nodes in page units, counter-clockwise in (x, z).
PHYSICAL: dict[str, list[Point]] = {
    "t3": [(8.6, 1.6), (11.9, 2.1), (9.5, 4.0)],
    "q4": [(8.3, 6.7), (11.7, 7.2), (11.2, 9.6), (8.6, 9.0)],
}
# The marked point, in reference coordinates.
POINTS: dict[str, Point] = {"t3": (1 / 3, 1 / 3), "q4": (0.4, -0.3)}


def _reference_page(element: str, xi: tuple[float, float]) -> tuple[float, float]:
    """Returns where reference point `xi` lies on the page."""
    if element == "t3":
        return (
            TRIANGLE_ORIGIN[0] + TRIANGLE_SCALE * xi[0],
            TRIANGLE_ORIGIN[1] + TRIANGLE_SCALE * xi[1],
        )
    return (
        SQUARE_CENTRE[0] + SQUARE_SCALE * xi[0],
        SQUARE_CENTRE[1] + SQUARE_SCALE * xi[1],
    )


def _scale(element: str) -> float:
    """Returns the page length of one unit of xi."""
    return TRIANGLE_SCALE if element == "t3" else SQUARE_SCALE


def _number_nodes(axis: Axes, points: list[Point], gid: str) -> None:
    """Writes the node numbers just outside the corners of an element."""
    centre = (
        sum(p[0] for p in points) / len(points),
        sum(p[1] for p in points) / len(points),
    )
    for number, point in enumerate(points, start=1):
        x, z = away(centre, point, 0.4)
        label(axis, x, z, f"${number}$", points=SMALL_POINTS, gid=f"{gid}-{number}")


def draw_mapping() -> Figure:
    """Draws both reference elements, both physical ones and the Jacobians."""
    figure, axis = down_canvas(WIDTH_INCHES, WIDE, HIGH)
    for element in ("t3", "q4"):
        reference = [_reference_page(element, p) for p in REFERENCE[element]]
        outline(axis, reference, f"reference-{element}", fill=SLICE_FILL)
        outline(axis, PHYSICAL[element], f"physical-{element}", fill=SLICE_FILL)
        dots(axis, reference, f"reference-nodes-{element}")
        dots(axis, PHYSICAL[element], f"nodes-{element}")
        _number_nodes(axis, reference, f"reference-number-{element}")
        _number_nodes(axis, PHYSICAL[element], f"number-{element}")

        xi = POINTS[element]
        coords = np.array(PHYSICAL[element])
        j = jacobian(coords, shape_gradients(element, xi))
        image = np.array(shape_values(element, xi)) @ coords
        start = _reference_page(element, xi)
        for k, colour in enumerate((BLUE, GREEN)):
            step = np.zeros(2)
            step[k] = _scale(element)
            arrow(
                axis,
                start,
                (start[0] + step[0], start[1] + step[1]),
                colour=colour,
                gid=f"unit-{element}-{k + 1}",
            )
            tip = (float(image[0] + j[0, k]), float(image[1] + j[1, k]))
            arrow(
                axis,
                (float(image[0]), float(image[1])),
                tip,
                colour=colour,
                gid=f"jacobian-{element}-{k + 1}",
            )
        row = 3.0 if element == "t3" else 8.0
        arrow(axis, (5.6, row), (7.0, row), colour=GREY, gid=f"map-{element}")
        label(axis, 6.3, row - 0.35, r"$\mathbf{x}(\xi)$", points=SMALL_POINTS)

    label(axis, 2.9, 0.7, "reference element")
    label(axis, 10.0, 0.7, "physical element")
    label(axis, 2.9, 5.5, r"$\xi_1$ (blue), $\xi_2$ (green, down)", points=SMALL_POINTS)
    label(
        axis,
        10.0,
        5.5,
        r"columns of $\mathbf{J}$: $J_{i1}$ (blue), $J_{i2}$ (green)",
        points=SMALL_POINTS,
        colour=ORANGE,
    )
    label(
        axis,
        WIDE / 2,
        10.6,
        r"$x_i = \sum_a x_i^a \psi_a(\xi)$; $z$ and $\xi_2$ point down",
        points=SMALL_POINTS,
    )
    return figure
