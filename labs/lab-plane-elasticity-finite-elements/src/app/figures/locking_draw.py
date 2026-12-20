"""Lecture: shear locking: the tip deflection ratio against the aspect ratio.

One row of Q4 or T3 elements in pure bending: zeta is the element tip
deflection over the exact one, r = l_x / l_z the aspect ratio. Equation
(55) predicts the Q4 curve; its measured points lie on it. The T3 points
are the same meshes cut along one diagonal, and no closed form is
claimed for them. The curve starts at 1 - nu^2 for slender elements
(r -> 0), the plane stress value, and falls as the elements lengthen.
"""

from __future__ import annotations

import math

import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app import reference as ref
from app.figures.frame import Frame, curve
from app.figures.graph import axes_lines, value_text, x_tick, y_tick
from app.figures.parts import (
    BLUE,
    GREY,
    GRID,
    INK,
    ORANGE,
    SMALL_POINTS,
    WIDTH_INCHES,
    canvas,
    label,
)
from app.logging_setup import get_logger
from app.study.locking import locking_table, predicted_ratio

WIDE = 14.0
HIGH = 7.6
LEFT, BOTTOM, WIDTH, HEIGHT = 2.0, 2.0, 11.4, 4.2
X_RANGE = (-1.0, 1.15)
Y_RANGE = (0.0, 1.05)
SAMPLES = 61
Y_TICKS = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)


def frame_of() -> Frame:
    """Returns the frame: decades of r across, zeta up."""
    return Frame(LEFT, BOTTOM, WIDTH, HEIGHT, X_RANGE, Y_RANGE)


def _key(axis: Axes, frame: Frame) -> None:
    """Names the three lines in the empty upper right of the graph."""
    entries = (
        ("predicted", INK, "-", "", r"predicted $\zeta$ (Q4)"),
        ("measured-q4", BLUE, "none", "o", "Q4 measured"),
        ("measured-t3", ORANGE, "none", "s", "T3 measured"),
    )
    top = frame.bottom + frame.height
    x = frame.left + 0.62 * frame.width
    for row, (gid, colour, style, marker, text) in enumerate(entries):
        y = top - 0.9 - 0.55 * row
        # A line is drawn through the key; a measured point is a single mark.
        xs = [x, x + 0.9] if style != "none" else [x + 0.45]
        axis.plot(
            xs,
            [y] * len(xs),
            color=colour,
            lw=2.0,
            ls=style,
            marker=marker,
            markersize=7,
            gid=f"key-line-{gid}",
        )
        label(
            axis,
            x + 1.15,
            y,
            text,
            points=SMALL_POINTS,
            ha="left",
            gid=f"key-{gid}",
        )


def draw_locking() -> Figure:
    """Draws zeta against r: the predicted curve, Q4 points, T3 points."""
    frame = frame_of()
    figure, axis = canvas(WIDTH_INCHES, WIDE, HIGH)
    rows = locking_table(log=get_logger())
    for y in Y_TICKS:
        y_tick(axis, frame, y, value_text(y))
        axis.plot(
            [frame.left, frame.left + frame.width],
            [frame.py(y)] * 2,
            color=GRID,
            lw=0.8,
            zorder=0,
        )
    for row in rows:
        x_tick(axis, frame, math.log10(row.ratio), f"${row.ratio:.3g}$")
    axes_lines(axis, frame, gid="axes")
    # The plane stress limit of slender elements.
    limit = 1 - ref.POISSON**2
    axis.plot(
        [frame.left, frame.left + frame.width],
        [frame.py(limit)] * 2,
        color=GREY,
        lw=1.0,
        ls="--",
        gid="limit",
    )
    label(
        axis,
        frame.left + 0.3,
        frame.py(limit) + 0.3,
        r"$r \to 0$: $\zeta = 1 - \nu^2$",
        points=SMALL_POINTS,
        ha="left",
        gid="limit-name",
    )
    logs = np.linspace(X_RANGE[0] + 0.0, math.log10(12), SAMPLES)
    curve(
        axis,
        frame,
        logs,
        [predicted_ratio(10**v) for v in logs],
        gid="predicted",
        colour=INK,
        width=1.8,
    )
    # T3 first, so the Q4 dots it would hide are drawn on top of its squares.
    for element, colour, marker in (("t3", ORANGE, "s"), ("q4", BLUE, "o")):
        curve(
            axis,
            frame,
            [math.log10(r.ratio) for r in rows],
            [getattr(r, element) for r in rows],
            gid=f"measured-{element}",
            colour=colour,
            width=0.0,
            marker=marker,
        )
    _key(axis, frame)
    middle = frame.left + frame.width / 2
    label(
        axis,
        middle,
        BOTTOM + HEIGHT + 0.6,
        r"locking ratio $\zeta$: tip deflection over the exact one",
        gid="title",
    )
    label(
        axis,
        middle,
        0.6,
        r"aspect ratio $r = \ell_x / \ell_z$ of one row of elements (log scale)",
        gid="x-label",
    )
    return figure
