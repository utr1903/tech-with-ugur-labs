"""Lecture: the 3 x 8 strain-displacement matrix B of the four-node square.

Rows are eps_xx, eps_zz, gamma_xz; columns are the element's degrees of
freedom d_ai in node order, two per node. Each node owns two columns,
shaded in its own colour. Row 3 holds both derivatives of the node's
shape function, swapped, because gamma_xz = u_{,z} + w_{,x}.
"""

from __future__ import annotations

from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from app.figures.drawing import path
from app.figures.parts import (
    GREY,
    INK,
    ORANGE,
    SMALL_POINTS,
    WIDTH_INCHES,
    canvas,
    label,
)

WIDE = 14.0
HIGH = 6.6
LEFT = 3.2
CELL_WIDTH, CELL_HEIGHT = 1.3, 0.95
TOP = 4.8
# One light colour per node block (Okabe-Ito tints).
BLOCK_FILLS = ("#CFE4F3", "#F6D9C7", "#CDEBE2", "#F0DCE8")


def _entry(row: int, col: int) -> str:
    """Returns the maths of the entry of B at zero-based (row, col)."""
    node, component = col // 2 + 1, col % 2
    if row == 0:
        return rf"$\psi_{{{node},1}}$" if component == 0 else "$0$"
    if row == 1:
        return "$0$" if component == 0 else rf"$\psi_{{{node},2}}$"
    return rf"$\psi_{{{node},{2 - component}}}$"  # (43) 2 eps_12


def draw_b_matrix() -> Figure:
    """Draws B with its four node blocks shaded and every entry written."""
    figure, axis = canvas(WIDTH_INCHES, WIDE, HIGH)
    bottom = TOP - 3 * CELL_HEIGHT
    for a in range(4):
        axis.add_patch(
            Rectangle(
                (LEFT + 2 * a * CELL_WIDTH, bottom),
                2 * CELL_WIDTH,
                3 * CELL_HEIGHT,
                facecolor=BLOCK_FILLS[a],
                edgecolor="none",
                gid=f"block-{a + 1}",
            )
        )
        centre = LEFT + (2 * a + 1) * CELL_WIDTH
        label(axis, centre, TOP + 1.25, f"node ${a + 1}$")
        for component in (0, 1):
            label(
                axis,
                LEFT + (2 * a + component + 0.5) * CELL_WIDTH,
                TOP + 0.5,
                rf"$d_{{{a + 1}{component + 1}}}$",
                points=SMALL_POINTS,
            )
    right = LEFT + 8 * CELL_WIDTH
    for side, x, serif in (("left", LEFT - 0.1, 0.2), ("right", right + 0.1, -0.2)):
        path(
            axis,
            [
                (x + serif, TOP + 0.1),
                (x, TOP + 0.1),
                (x, bottom - 0.1),
                (x + serif, bottom - 0.1),
            ],
            f"bracket-{side}",
            width=1.8,
        )
    for row in range(3):
        for col in range(8):
            zero = _entry(row, col) == "$0$"
            label(
                axis,
                LEFT + (col + 0.5) * CELL_WIDTH,
                TOP - (row + 0.5) * CELL_HEIGHT,
                _entry(row, col),
                gid=f"entry-{row + 1}-{col + 1}",
                colour=GREY if zero else INK,
            )
    for row, name in enumerate(
        (r"\varepsilon_{xx}", r"\varepsilon_{zz}", r"\gamma_{xz}")
    ):
        label(
            axis,
            LEFT - 0.5,
            TOP - (row + 0.5) * CELL_HEIGHT,
            f"${name}$",
            ha="right",
            colour=ORANGE if row == 2 else INK,
        )
    label(
        axis,
        WIDE / 2,
        1.5,
        r"$\mathbf{\varepsilon}_V = \mathbf{B}\,\mathbf{d}_e$",
        points=15,
    )
    label(
        axis,
        WIDE / 2,
        0.8,
        r"$\psi_{a,i} = \partial \psi_a / \partial x_i$; the third row is "
        r"$\gamma_{xz} = u_{,z} + w_{,x}$ (the factor 2 of $\varepsilon_{xz}$)",
        points=SMALL_POINTS,
    )
    return figure
