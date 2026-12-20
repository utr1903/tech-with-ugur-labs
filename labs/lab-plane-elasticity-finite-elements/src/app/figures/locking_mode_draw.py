"""Lecture: why a Q4 locks under bending: its edges cannot curve.

Pure bending of a Q4 of half width a and half height c, centred on the
origin, z down. The exact field is u = chi x z, w = -chi x^2 / 2 - nu
chi z^2 / 2 (plus a rigid motion). Its nodal values are those of the
bilinear element, whose w is therefore the same at all four nodes: the
element keeps its top and bottom edges straight and level, while the
exact edges sag by chi (a^2 - x^2) / 2. The element's vertical fibre at
x tilts by u_{,z} = chi x but its horizontal fibre does not turn, so a
shear gamma_xz = chi x appears where the exact field has none. The
drawing is magnified: one unit of drawing is not one unit of length.
"""

from __future__ import annotations

import math

import numpy as np
from matplotlib.figure import Figure

from app.figures.drawing import axes_note, dots, down_canvas, outline, path
from app.figures.parts import BLUE, GREY, INK, ORANGE, SMALL_POINTS, WIDTH_INCHES, label

WIDE = 14.0
HIGH = 8.4
CENTRE = (7.0, 4.2)
HALF_WIDTH, HALF_HEIGHT = 3.4, 1.7
# Curvature chi in drawing units, magnified; Poisson ratio nu.
CHI = 0.12
NU = 0.3
FIBRES = (-0.5, 0.0, 0.5)
WEDGE_RADIUS = 1.2
SAMPLES = 41


def _exact(x: float, z: float) -> tuple[float, float]:
    """Returns the page position of the exact field's image of (x, z)."""
    # u = chi x z; w measured from the corner nodes' common value.
    u = CHI * x * z
    w = CHI * (HALF_WIDTH**2 - x**2) / 2 + NU * CHI * (HALF_HEIGHT**2 - z**2) / 2
    return CENTRE[0] + x + u, CENTRE[1] + z + w


def _element(x: float, z: float) -> tuple[float, float]:
    """Returns the page position of the bilinear element's image of (x, z)."""
    # The nodal w are all equal, so w is zero throughout; u = chi x z.
    return CENTRE[0] + x + CHI * x * z, CENTRE[1] + z


def _wedge(x0: float) -> list[tuple[float, float]]:
    """Returns the sector between the true vertical and the tilted fibre."""
    apex = _element(x0, 0.0)
    tilted = math.atan2(1.0, CHI * x0)
    angles = np.linspace(math.pi / 2, tilted, 9)
    points = [
        (apex[0] + WEDGE_RADIUS * math.cos(t), apex[1] + WEDGE_RADIUS * math.sin(t))
        for t in angles
    ]
    return [apex, *points, apex]


def draw_locking_mode() -> Figure:
    """Draws the undeformed element, the bilinear shape and the exact shape."""
    figure, axis = down_canvas(WIDTH_INCHES, WIDE, HIGH)
    a, c = HALF_WIDTH, HALF_HEIGHT
    corners = [(-a, -c), (a, -c), (a, c), (-a, c)]
    outline(
        axis,
        [(CENTRE[0] + x, CENTRE[1] + z) for x, z in corners],
        "undeformed",
        edge=GREY,
        dashed=True,
        width=1.4,
    )
    outline(
        axis, [_element(x, z) for x, z in corners], "element", edge=ORANGE, width=2.4
    )

    xs = np.linspace(-a, a, SAMPLES)
    zs = np.linspace(-c, c, SAMPLES)
    path(axis, [_exact(x, -c) for x in xs], "exact-top", colour=BLUE, width=2.4)
    path(axis, [_exact(x, c) for x in xs], "exact-bottom", colour=BLUE, width=2.4)
    path(axis, [_exact(-a, z) for z in zs], "exact-left", colour=BLUE, width=2.4)
    path(axis, [_exact(a, z) for z in zs], "exact-right", colour=BLUE, width=2.4)
    path(
        axis,
        [_exact(x, 0.0) for x in xs],
        "exact-mid",
        colour=BLUE,
        width=1.4,
        dashed=True,
    )
    path(
        axis,
        [_element(x, 0.0) for x in (-a, a)],
        "element-mid",
        colour=ORANGE,
        width=1.4,
        dashed=True,
    )

    # The element's vertical fibres tilt away from the mid-line.
    for k, fraction in enumerate(FIBRES, start=1):
        x0 = fraction * a
        path(
            axis,
            [_element(x0, -c), _element(x0, c)],
            f"fibre-{k}",
            colour=ORANGE,
            width=1.4,
        )
    for gid, fraction in (("shear-left", FIBRES[0]), ("shear-right", FIBRES[2])):
        outline(axis, _wedge(fraction * a), gid, edge=ORANGE, fill="#F6D9C7", width=1.0)
    dots(axis, [_element(x, z) for x, z in corners], "nodes", colour=INK)

    label(
        axis,
        CENTRE[0] + FIBRES[0] * a + 0.1,
        CENTRE[1] + 1.35,
        r"$\gamma_{xz}$",
        points=SMALL_POINTS,
        colour=ORANGE,
        gid="shear-name-left",
    )
    label(
        axis,
        CENTRE[0] + FIBRES[2] * a - 0.1,
        CENTRE[1] + 1.35,
        r"$\gamma_{xz}$",
        points=SMALL_POINTS,
        colour=ORANGE,
        gid="shear-name-right",
    )

    label(
        axis,
        1.6,
        0.7,
        "exact field (curved edges)",
        ha="left",
        colour=BLUE,
        gid="name-exact",
    )
    label(
        axis,
        1.6,
        1.3,
        "bilinear element (straight edges)",
        ha="left",
        colour=ORANGE,
        gid="name-element",
    )
    label(
        axis,
        1.6,
        1.9,
        "undeformed (displacements magnified)",
        ha="left",
        colour=GREY,
        gid="name-undeformed",
    )
    for z, colour, gid in (
        (0.7, BLUE, "swatch-exact"),
        (1.3, ORANGE, "swatch-element"),
        (1.9, GREY, "swatch-undeformed"),
    ):
        path(axis, [(0.6, z), (1.4, z)], gid, colour=colour, width=2.4)
    axes_note(axis, 11.5, 0.8)

    label(
        axis,
        WIDE / 2,
        7.2,
        r"exact: $\gamma_{xz} = u_{,z} + w_{,x} = 0$ everywhere",
        colour=BLUE,
        points=SMALL_POINTS,
    )
    label(
        axis,
        WIDE / 2,
        7.8,
        r"element: $\gamma_{xz} = \chi x \neq 0$ off the centre line $x = 0$, "
        "so it stores shear",
        colour=ORANGE,
        points=SMALL_POINTS,
    )
    return figure
