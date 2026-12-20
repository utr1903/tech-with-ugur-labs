"""Lecture: assembly: two element matrices added into one 3 x 3 stiffness matrix.

Equation (24) places the entries of each k_e in the rows and columns of
its two nodes. Two linear elements share node 2, so their blocks
overlap in the centre cell, where the entries add. Element 1 is blue,
element 2 orange, the shared cell a third colour.
"""

from __future__ import annotations

import dataclasses

import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from app.cases import CASES
from app.figures.parts import GREY, INK, SMALL_POINTS, arrow, canvas, label
from app.numeric.assembly import assemble
from app.numeric.element import element_stiffness
from app.numeric.mesh import uniform_mesh
from app.numeric.poly import Poly
from app.numeric.quadrature import RULES

WIDTH_INCHES = 8.0
WIDE = 14.0
HIGH = 6.8
ELEMENT_1 = "#bfd9ee"
ELEMENT_2 = "#f6cda8"
BOTH = "#c9b8e0"
NONE = "#ffffff"
CELL = 1.5
SMALL_CELL = 1.0
K_LEFT, K_TOP = 6.4, 5.6
_CASE = dataclasses.replace(
    CASES["bar-tip-force"],
    length=2.0,
    stiffness=Poly((1.0,)),
    load=Poly((0.0,)),
    end_force=0.0,
)
_MESH = uniform_mesh(2.0, 2, 1)
_RULE = RULES[1]


def stiffness() -> np.ndarray:
    """Returns K of two linear elements of length 1, EA = 1, from the assembly."""
    k, _ = assemble(_MESH, _CASE, _RULE)
    return k


def _element_matrix(e: int) -> np.ndarray:
    """Returns k_e of element `e` (1 or 2), EA = 1."""
    left, right = float(_MESH.nodes[e - 1]), float(_MESH.nodes[e])
    return element_stiffness(left, right, 1, _CASE.stiffness, _RULE)


def _entry(value: float) -> str:
    """Writes a matrix entry as maths: whole numbers without a point."""
    return f"${value:g}$"


def _cell(axis: Axes, x: float, y: float, size: float, colour: str, gid: str) -> None:
    """Draws one square cell with its lower-left corner at (x, y)."""
    axis.add_patch(
        Rectangle(
            (x, y), size, size, facecolor=colour, edgecolor=INK, linewidth=1.0, gid=gid
        )
    )


def _blocks(axis: Axes) -> None:
    """Draws the two small element matrices with their arrows to K."""
    for e, colour, top in ((1, ELEMENT_1, 5.3), (2, ELEMENT_2, 2.6)):
        k_e = _element_matrix(e)
        label(
            axis,
            0.9,
            top + SMALL_CELL * 0.0 + 0.35,
            rf"$\mathbf{{k}}_{e}$, nodes ${e}, {e + 1}$",
            ha="left",
            points=SMALL_POINTS,
        )
        for a in range(2):
            for b in range(2):
                x, y = 0.9 + b * SMALL_CELL, top - (a + 1) * SMALL_CELL
                _cell(axis, x, y, SMALL_CELL, colour, f"k{e}-{a + 1}-{b + 1}")
                label(
                    axis,
                    x + SMALL_CELL / 2,
                    y + SMALL_CELL / 2,
                    _entry(float(k_e[a, b])),
                    points=SMALL_POINTS,
                )
        arrow(
            axis,
            (3.2, top - SMALL_CELL),
            (5.3, top - SMALL_CELL),
            gid=f"to-K-{e}",
            colour=GREY,
        )


def _matrix(axis: Axes) -> None:
    """Draws the 3 x 3 K, each cell shaded by the elements that reach it."""
    k, k_1, k_2 = stiffness(), _element_matrix(1), _element_matrix(2)
    for row in range(1, 4):
        for column in range(1, 4):
            reached = [e for e in (1, 2) if e <= row <= e + 1 and e <= column <= e + 1]
            colour = {(): NONE, (1,): ELEMENT_1, (2,): ELEMENT_2, (1, 2): BOTH}[
                tuple(reached)
            ]
            x, y = K_LEFT + (column - 1) * CELL, K_TOP - row * CELL
            _cell(axis, x, y, CELL, colour, f"cell-{row}-{column}")
            value = float(k[row - 1, column - 1])
            if len(reached) == 2:
                text = f"${k_1[1, 1]:g} + {k_2[0, 0]:g} = {value:g}$"
            else:
                text = _entry(value)
            label(
                axis,
                x + CELL / 2,
                y + CELL / 2,
                text,
                gid=f"value-{row}-{column}",
                points=SMALL_POINTS,
            )


def draw_assembly() -> Figure:
    """Draws k_1 and k_2 landing in K, with a legend for the shading."""
    figure, axis = canvas(WIDTH_INCHES, WIDE, HIGH)
    _blocks(axis)
    _matrix(axis)
    label(
        axis,
        K_LEFT + 1.5 * CELL,
        6.4,
        r"$\mathbf{K} = \sum_e \mathbf{Z}_e^{\mathsf{T}}\mathbf{k}_e\mathbf{Z}_e$",
    )
    for n in (1, 2, 3):
        label(
            axis, K_LEFT + (n - 0.5) * CELL, K_TOP + 0.3, f"${n}$", points=SMALL_POINTS
        )
        label(
            axis,
            K_LEFT - 0.3,
            K_TOP - (n - 0.5) * CELL,
            f"${n}$",
            points=SMALL_POINTS,
            ha="right",
        )
    for left, colour, text, gid in (
        (4.2, ELEMENT_1, "element 1", "legend-1"),
        (7.2, ELEMENT_2, "element 2", "legend-2"),
        (10.0, BOTH, "both: entries add", "legend-both"),
    ):
        _cell(axis, left, 0.3, 0.4, colour, f"swatch-{gid}")
        label(axis, left + 0.55, 0.5, text, ha="left", points=SMALL_POINTS, gid=gid)
    return figure
