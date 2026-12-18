"""Lecture steps 2 and 3: how a cross-section turns in the two beam theories.

Left, Euler-Bernoulli: the section stays perpendicular to the deformed
axis, so its rotation equals the slope, phi = w'. Right, Timoshenko:
the section turns by its own phi, less than the slope w', and the gap
between the section and the normal to the axis is the shear strain
gamma = w' - phi. Rotation is positive when u_x = -z phi: with z down
the page, a positive phi tips the top of the section towards +x.
"""

from __future__ import annotations

import math

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.figures.parts import BLUE, GREY, INK, ORANGE, arrow, canvas, label

type Point = tuple[float, float]

WIDTH_INCHES = 8.0
# The angles drawn, in degrees on the page: exaggerated so they can be
# seen, with gamma = w' - phi.
SLOPE_DEG = 30.0
PHI_DEG = 14.0
GAMMA_DEG = SLOPE_DEG - PHI_DEG

_PANEL_WIDE = 7.5
_AXIS_Y = 5.2
_SPAN = 5.6
_SECTION_AT = 3.6
# w = c (x - a)^2 has slope 2 c (x - a), which is tan(w') at the section.
_CURVATURE = math.tan(math.radians(SLOPE_DEG)) / (2 * _SECTION_AT)
_HALF = 1.3


def _towards(origin: Point, degrees: float, length: float) -> Point:
    """Returns the point `length` from `origin` at `degrees` on the page."""
    angle = math.radians(degrees)
    return origin[0] + length * math.cos(angle), origin[1] + length * math.sin(angle)


def _segment(axis: Axes, start: Point, end: Point, style: str, gid: str) -> None:
    """Draws a line from `start` to `end`: the section, or a thin guide."""
    colour, width, dashes = (
        (ORANGE, 3.0, "-") if style == "section" else (GREY, 1.0, style)
    )
    axis.plot(
        [start[0], end[0]],
        [start[1], end[1]],
        color=colour,
        lw=width,
        ls=dashes,
        gid=gid,
    )


def _angle(axis: Axes, centre: Point, radius: float, start: float, end: float) -> None:
    """Marks the angle from `start` to `end` degrees with a thin arc."""
    points = [
        _towards(centre, start + (end - start) * i / 24, radius) for i in range(25)
    ]
    axis.plot([p[0] for p in points], [p[1] for p in points], color=INK, lw=1.0)


def _frame(axis: Axes, left: float, name: str) -> None:
    """Draws the frame of one panel: x to the right, z down the page."""
    origin = (left + 0.6, 2.6)
    arrow(axis, origin, (origin[0] + 1.2, origin[1]), gid=f"arrow-x-{name}")
    label(axis, origin[0] + 1.5, origin[1], "$x$", gid=f"axis-x-{name}")
    arrow(axis, origin, (origin[0], origin[1] - 1.2), gid=f"arrow-z-{name}")
    label(axis, origin[0] + 0.3, origin[1] - 1.1, "$z$", gid=f"axis-z-{name}")


def _panel(axis: Axes, left: float, name: str, phi: float) -> Point:
    """Draws one panel's axes, the section turned by `phi`; returns its centre."""
    a = left + 0.6
    # The straight axis before loading, then the deformed axis w(x), which
    # lies below it because w is positive along z, down the page.
    _segment(axis, (a, _AXIS_Y), (a + _SPAN, _AXIS_Y), "--", f"straight-{name}")
    xs = [a + _SPAN * i / 60 for i in range(61)]
    ys = [_AXIS_Y - _CURVATURE * (x - a) ** 2 for x in xs]
    axis.plot(xs, ys, color=BLUE, lw=2.2, gid=f"deformed-{name}")
    end = (xs[-1], ys[-1])
    arrow(axis, (end[0], _AXIS_Y), end, gid=f"arrow-w-{name}", colour=BLUE)
    label(axis, end[0] + 0.3, (2 * _AXIS_Y + end[1]) / 3, "$w$", gid=f"w-{name}")
    centre = (a + _SECTION_AT, _AXIS_Y - _CURVATURE * _SECTION_AT**2)
    # The tangent falls at w' below the horizontal; the slope is marked
    # between the two.
    tangent = (
        _towards(centre, 180 - SLOPE_DEG, 1.4),
        _towards(centre, -SLOPE_DEG, 1.4),
    )
    _segment(axis, *tangent, "--", f"tangent-{name}")
    _segment(axis, centre, (centre[0] + 1.4, centre[1]), ":", f"horizontal-{name}")
    _angle(axis, centre, 0.9, -SLOPE_DEG, 0)
    label(
        axis,
        *_towards(centre, -SLOPE_DEG / 2, 1.2),
        "$w'$",
        gid=f"slope-{name}",
        ha="left",
    )
    # Where the section stood: vertical. Where it is: turned by phi, its
    # top towards +x.
    _segment(
        axis, centre, (centre[0], centre[1] + _HALF + 0.2), ":", f"vertical-{name}"
    )
    section = (_towards(centre, 270 - phi, _HALF), _towards(centre, 90 - phi, _HALF))
    _segment(axis, *section, "section", f"section-{name}")
    _angle(axis, centre, 0.85, 90 - phi, 90)
    _frame(axis, left, name)
    return section[1]


def draw_beam_kinematics() -> Figure:
    """Draws the Euler-Bernoulli section beside the Timoshenko section."""
    figure, axis = canvas(WIDTH_INCHES, 2 * _PANEL_WIDE, 7.5)
    axis.plot([_PANEL_WIDE, _PANEL_WIDE], [0.4, 7.1], color=GREY, lw=0.8)

    label(axis, _PANEL_WIDE / 2, 7.0, "Euler-Bernoulli", gid="title-eb")
    top = _panel(axis, 0.0, "eb", SLOPE_DEG)
    # phi = w': the section stays normal to the deformed axis.
    label(axis, top[0] + 0.2, top[1] + 0.15, r"$\varphi = w'$", gid="phi-eb", ha="left")

    label(axis, 1.5 * _PANEL_WIDE, 7.0, "Timoshenko", gid="title-t")
    top = _panel(axis, _PANEL_WIDE, "t", PHI_DEG)
    label(axis, top[0] + 0.2, top[1] + 0.15, r"$\varphi$", gid="phi-t", ha="left")
    # gamma, below the axis: from the normal to the deformed axis (where
    # an Euler-Bernoulli section would stand) to the section itself.
    centre = (_PANEL_WIDE + 0.6 + _SECTION_AT, _AXIS_Y - _CURVATURE * _SECTION_AT**2)
    _segment(axis, _towards(centre, 270 - SLOPE_DEG, _HALF), centre, "--", "normal-t")
    _angle(axis, centre, 1.0, 270 - SLOPE_DEG, 270 - PHI_DEG)
    corner = _towards(centre, 270 - SLOPE_DEG, 1.0)
    label(
        axis,
        corner[0] - 0.3,
        corner[1] - 0.1,
        r"$\gamma = w' - \varphi$",
        gid="gamma-t",
        ha="right",
    )
    return figure
