"""Lecture: the stress components on a square element, z pointing down.

Tension is positive, so a normal stress is an arrow out of its face
(the outward normal m times sigma). The shear arrows follow the lab's
sign convention: sigma_xz on the +x face points to +z, which is down,
and the opposite face carries the opposite direction; sigma_zx on the
+z face points to +x.
"""

from __future__ import annotations

from matplotlib.figure import Figure

from app.figures.drawing import axes_note, down_canvas, outline
from app.figures.parts import (
    BLUE,
    GREEN,
    ORANGE,
    SLICE_FILL,
    SMALL_POINTS,
    arrow,
    label,
)

WIDTH_INCHES = 8.0
WIDE = 10.0
HIGH = 8.0
LEFT, RIGHT, UPPER, LOWER = 3.5, 6.5, 2.5, 5.5
MIDDLE_X, MIDDLE_Z = (LEFT + RIGHT) / 2, (UPPER + LOWER) / 2
NORMAL = 1.1
SHEAR = 0.85
OFFSET = 0.12


def draw_stress_element() -> Figure:
    """Draws the element with sigma_xx, sigma_zz and sigma_xz on every face."""
    figure, axis = down_canvas(WIDTH_INCHES, WIDE, HIGH)
    outline(
        axis,
        [(LEFT, UPPER), (RIGHT, UPPER), (RIGHT, LOWER), (LEFT, LOWER)],
        "element",
        fill=SLICE_FILL,
    )

    # Normal stresses, tension positive: out of the face.
    arrow(
        axis,
        (RIGHT, MIDDLE_Z),
        (RIGHT + NORMAL, MIDDLE_Z),
        colour=BLUE,
        gid="normal-px",
    )
    arrow(
        axis, (LEFT, MIDDLE_Z), (LEFT - NORMAL, MIDDLE_Z), colour=BLUE, gid="normal-mx"
    )
    arrow(
        axis,
        (MIDDLE_X, LOWER),
        (MIDDLE_X, LOWER + NORMAL),
        colour=GREEN,
        gid="normal-pz",
    )
    arrow(
        axis,
        (MIDDLE_X, UPPER),
        (MIDDLE_X, UPPER - NORMAL),
        colour=GREEN,
        gid="normal-mz",
    )

    # Shear stresses, alongside the faces, upper or left part.
    top, left = UPPER + 0.25, LEFT + 0.25
    arrow(
        axis,
        (RIGHT + OFFSET, top),
        (RIGHT + OFFSET, top + SHEAR),
        colour=ORANGE,
        gid="shear-px",
    )
    arrow(
        axis,
        (LEFT - OFFSET, top + SHEAR),
        (LEFT - OFFSET, top),
        colour=ORANGE,
        gid="shear-mx",
    )
    arrow(
        axis,
        (left, LOWER + OFFSET),
        (left + SHEAR, LOWER + OFFSET),
        colour=ORANGE,
        gid="shear-pz",
    )
    arrow(
        axis,
        (left + SHEAR, UPPER - OFFSET),
        (left, UPPER - OFFSET),
        colour=ORANGE,
        gid="shear-mz",
    )

    label(
        axis, RIGHT + NORMAL + 0.2, MIDDLE_Z, r"$\sigma_{xx}$", ha="left", colour=BLUE
    )
    label(
        axis, LEFT - NORMAL - 0.2, MIDDLE_Z, r"$\sigma_{xx}$", ha="right", colour=BLUE
    )
    label(axis, MIDDLE_X, LOWER + NORMAL + 0.35, r"$\sigma_{zz}$", colour=GREEN)
    label(axis, MIDDLE_X, UPPER - NORMAL - 0.35, r"$\sigma_{zz}$", colour=GREEN)
    label(
        axis,
        RIGHT + OFFSET + 0.2,
        top + SHEAR / 2,
        r"$\sigma_{xz}$",
        ha="left",
        colour=ORANGE,
    )
    label(
        axis,
        LEFT - OFFSET - 0.2,
        top + SHEAR / 2,
        r"$\sigma_{xz}$",
        ha="right",
        colour=ORANGE,
    )
    label(
        axis,
        left - 0.2,
        LOWER + OFFSET,
        r"$\sigma_{zx}$",
        ha="right",
        colour=ORANGE,
    )
    label(
        axis,
        left - 0.2,
        UPPER - OFFSET,
        r"$\sigma_{zx}$",
        ha="right",
        colour=ORANGE,
    )
    label(axis, MIDDLE_X, MIDDLE_Z, "element", colour="#555555")

    axes_note(axis, 0.9, 0.9)
    label(
        axis,
        WIDE / 2,
        7.6,
        r"tension positive; $\sigma_{xz}$ on the $+x$ face points along $+z$ (down)",
        points=SMALL_POINTS,
    )
    return figure
