"""Lecture: one strain field in the three notations, side by side.

The same small field is written as index components, as a tensor and
as a Voigt column. The Voigt column's last entry is the engineering
shear strain gamma_xz = 2 eps_xz, twice the tensor's off-diagonal
entry; the factor is boxed. The stress column has no such factor.
"""

from __future__ import annotations

import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from app.figures.drawing import path
from app.figures.parts import (
    INK,
    ORANGE,
    SLICE_FILL,
    SMALL_POINTS,
    canvas,
    label,
)
from app.numeric.tensors import strain_from_gradient, strain_to_voigt

WIDTH_INCHES = 8.0
WIDE = 14.0
HIGH = 7.0
CENTRES = (2.4, 7.0, 11.6)
HALF_COLUMN = 2.2
TOP, BOTTOM = 6.8, 1.9

# The displacement gradient u_{i,j}, in units of 10^-3.
GRADIENT = np.array([[2.0, 1.0], [5.0, -1.0]])


def _number(value: float) -> str:
    """Writes `value` as an integer, as every number of the field is one."""
    return f"{round(float(value))}"


def _bracket(
    axis: Axes, left: float, right: float, top: float, bottom: float, gid: str
) -> None:
    """Draws square brackets from `left` to `right`, `top` to `bottom`."""
    serif = 0.15
    path(
        axis,
        [(left + serif, top), (left, top), (left, bottom), (left + serif, bottom)],
        f"{gid}-left",
        width=1.6,
    )
    path(
        axis,
        [(right - serif, top), (right, top), (right, bottom), (right - serif, bottom)],
        f"{gid}-right",
        width=1.6,
    )


def _columns(axis: Axes) -> None:
    """Shades the three columns and writes their headings."""
    heads = (
        ("index (1 = x, 2 = z)", r"$\varepsilon_{ij}$"),
        ("tensor", r"$\mathbf{\varepsilon}$"),
        ("Voigt", r"$\mathbf{\varepsilon}_V$"),
    )
    for k, (centre, (name, symbol)) in enumerate(zip(CENTRES, heads, strict=True), 1):
        axis.add_patch(
            Rectangle(
                (centre - HALF_COLUMN, BOTTOM),
                2 * HALF_COLUMN,
                TOP - BOTTOM,
                facecolor=SLICE_FILL,
                edgecolor="none",
                gid=f"column-{k}",
            )
        )
        label(axis, centre, 6.35, name)
        label(axis, centre, 5.8, symbol)


def draw_notations() -> Figure:
    """Draws the strain field as components, as a matrix and as a column."""
    figure, axis = canvas(WIDTH_INCHES, WIDE, HIGH)
    _columns(axis)
    eps = strain_from_gradient(GRADIENT)
    voigt = strain_to_voigt(eps)
    first, second, third = CENTRES

    # Column 1: the four components, the off-diagonal ones highlighted.
    for row, (i, j) in enumerate(((1, 1), (1, 2), (2, 1), (2, 2))):
        label(
            axis,
            first,
            5.2 - 0.7 * row,
            rf"$\varepsilon_{{{i}{j}}} = {_number(eps[i - 1, j - 1])}$",
            gid=f"index-{i}{j}",
            colour=ORANGE if i != j else INK,
        )
    label(
        axis,
        first,
        2.35,
        r"$\varepsilon_{ij} = \frac{1}{2}(u_{i,j} + u_{j,i})$",
        points=SMALL_POINTS,
    )

    # Column 2: the matrix.
    _bracket(axis, second - 1.5, second + 1.5, 5.3, 3.1, "tensor-bracket")
    for i in (1, 2):
        for j in (1, 2):
            label(
                axis,
                second + (-0.8 if j == 1 else 0.8),
                4.7 if i == 1 else 3.7,
                f"${_number(eps[i - 1, j - 1])}$",
                gid=f"tensor-{i}{j}",
                colour=ORANGE if i != j else INK,
            )
    label(
        axis,
        second,
        2.35,
        r"$\varepsilon_{12} = \varepsilon_{21}$",
        points=SMALL_POINTS,
    )

    # Column 3: the Voigt column and its names.
    _bracket(axis, third - 1.0, third + 0.2, 5.4, 2.85, "voigt-bracket")
    for k, (name, symbol) in enumerate(
        (
            ("xx", r"\varepsilon_{xx}"),
            ("zz", r"\varepsilon_{zz}"),
            ("xz", r"\gamma_{xz}"),
        )
    ):
        y = 5.0 - 0.85 * k
        colour = ORANGE if name == "xz" else INK
        label(
            axis,
            third - 0.4,
            y,
            f"${_number(voigt[k])}$",
            gid=f"voigt-{name}",
            colour=colour,
        )
        label(axis, third + 0.5, y, f"${symbol}$", ha="left", colour=colour)
    axis.add_patch(
        Rectangle(
            (third - 1.3, 3.3 - 0.3),
            3.4,
            0.6,
            facecolor="none",
            edgecolor=ORANGE,
            linewidth=2.0,
            gid="factor-box",
        )
    )
    label(
        axis,
        third,
        2.35,
        r"$\gamma_{xz} = 2\varepsilon_{xz} = 2 \cdot 3$",
        points=SMALL_POINTS,
        colour=ORANGE,
    )

    gradient = ",\\ ".join(
        rf"u_{{{i + 1},{j + 1}}} = {_number(GRADIENT[i, j])}"
        for i in (0, 1)
        for j in (0, 1)
    )
    label(
        axis,
        WIDE / 2,
        1.3,
        rf"from ${gradient}$ (all $\times 10^{{-3}}$)",
        points=SMALL_POINTS,
    )
    label(
        axis,
        WIDE / 2,
        0.7,
        r"the stress column $[\sigma_{xx}, \sigma_{zz}, \sigma_{xz}]^{\mathsf{T}}$"
        " has no factor 2",
        points=SMALL_POINTS,
    )
    return figure
