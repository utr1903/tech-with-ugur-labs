"""Lecture steps 1, 2 and 5: one load case in three panels, from its exact solution.

Top, the structure with its supports and load. Middle, the internal
forces: N for a bar; V and M for a beam. Positive values of V are
drawn up the page and positive values of M down, on the side of the
fibre M stretches (z points down, so a sagging M is drawn below the
line); where a value is drawn says nothing about which way the force
on a face points. Bottom, the deformed shape: a bar's u, positive
along +x, its positive values drawn up; a beam's w in both theories,
drawn downward along z, to scale in x and magnified in w. Every curve
is sampled from the answer key with the reference section.
"""

from __future__ import annotations

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.cases.model import Case
from app.figures.case_structure import draw_structure, load_kind
from app.figures.curves import Curve, largest, magnification, sample
from app.figures.diagrams import LINE, Scale, Series, draw_series, extent, write_values
from app.figures.layout import SPAN, Limits, panels, stack
from app.figures.parts import BLUE, ORANGE, SMALL_POINTS, label
from app.reference.section import REFERENCE

THEORIES = (("EB", "euler-bernoulli", BLUE, False), ("T", "timoshenko", ORANGE, True))
# The largest value of a force diagram is drawn this high, in drawing units.
DIAGRAM_HIGH = 1.0
_HEADING_POINTS = 12
# Samples along the member: L/2 and 5L/8 fall on the grid, and a jump in
# V (the midspan force) is drawn over L/200, which reads as vertical.
POINTS = 201


def _heading(axis: Axes, y: float, text: str, gid: str) -> None:
    """Writes a panel's or a diagram's heading at the left edge."""
    label(axis, 0.3, y, text, gid=gid, points=_HEADING_POINTS, ha="left")


def _theories(case: Case, field: str) -> list[Series]:
    """Both theories' curves of a beam field, or one if they are the same."""
    # A force at midspan makes V jump there; sample both sides of it.
    jump = field == "V" and load_kind(case) == "midspan"
    at = REFERENCE.length / 2 if jump else None
    curves = [
        sample(case.name, theory, field, points=POINTS, jump_at=at)
        for _, theory, _, _ in THEORIES
    ]
    tolerance = 1e-6 * largest(curves)
    same = all(
        abs(a - b) <= tolerance for a, b in zip(curves[0].ys, curves[1].ys, strict=True)
    )
    if same:
        return [Series("", curves[0], BLUE, dashed=False)]
    return [
        Series(tag, curve, colour, dashed)
        for (tag, _, colour, dashed), curve in zip(THEORIES, curves, strict=True)
    ]


def _block(
    axis: Axes,
    top: float,
    heading: tuple[str, str],
    series: Sequence[Series],
    shown: tuple[float, str, bool],
) -> float:
    """Draws one diagram under its heading below `top`; returns its bottom."""
    text, gid = heading
    factor, unit, downward = shown
    _heading(axis, top - 0.4, text, f"{gid}-heading")
    units = DIAGRAM_HIGH / largest([s.curve for s in series])
    up, down = extent(series, Scale(0.0, units, downward, factor, unit))
    room = 0.45 + LINE * (len(series) - 1)
    scale = Scale(top - 0.7 - room - up, units, downward, factor, unit)
    draw_series(axis, series, scale, gid=gid, fill=True)
    write_values(axis, series, scale, gid=gid, only_largest=False)
    return scale.baseline - down - room - 0.1


def _forces(axis: Axes, case: Case) -> Limits:
    """Draws N, or V and M; returns the panel's y limits."""
    if case.structure == "bar":
        normal = [
            Series("", sample(case.name, "bar", "N", points=POINTS), BLUE, dashed=False)
        ]
        heading = (
            "Normal force $N$ in kN, tension positive, positive values drawn up",
            "N",
        )
        return _block(axis, 0.0, heading, normal, (1e-3, "kN", False)), 0.0
    shear, moment = _theories(case, "V"), _theories(case, "M")
    if len(shear) == len(moment) == 1:
        note = "Internal forces: the same in both theories"
    else:
        note = "Internal forces: Euler-Bernoulli (EB) and Timoshenko (T) differ"
    _heading(axis, -0.4, note, "forces-heading")
    v_heading = ("Shear force $V$ in kN, positive values drawn up", "V")
    bottom = _block(axis, -0.6, v_heading, shear, (1e-3, "kN", False))
    m_heading = (
        "Bending moment $M$ in kNm, positive values drawn down (tension side)",
        "M",
    )
    return _block(axis, bottom, m_heading, moment, (1e-3, "kNm", True)), 0.0


def _legend(axis: Axes, y: float) -> None:
    """Names the two theories by their line: solid EB, dashed T."""
    for (tag, theory, colour, dashed), x in zip(THEORIES, (0.6, 6.6), strict=True):
        axis.plot(
            [x, x + 0.8],
            [y, y],
            color=colour,
            lw=1.8,
            ls="--" if dashed else "-",
            gid=f"legend-{tag}",
        )
        name = "Euler-Bernoulli" if theory == "euler-bernoulli" else "Timoshenko"
        label(
            axis,
            x + 1.0,
            y,
            f"{name} ({tag})",
            gid=f"legend-{tag}-label",
            points=SMALL_POINTS,
            ha="left",
        )


def _deflection(axis: Axes, case: Case) -> Limits:
    """Draws w of both theories, downward and magnified; returns y limits."""
    curves: list[Curve] = [
        sample(case.name, t, "w", points=POINTS) for _, t, _, _ in THEORIES
    ]
    factor = magnification(curves, REFERENCE.length)
    _heading(
        axis,
        -0.4,
        f"Deflection $w$, drawn downward, magnified ×{factor:g}",
        "deformed-heading",
    )
    series = [
        Series(tag, curve, colour, dashed)
        for (tag, _, colour, dashed), curve in zip(THEORIES, curves, strict=True)
    ]
    # To scale in x: L on the page is SPAN units; w is the same scale times N.
    scale = Scale(-1.2, factor * SPAN / REFERENCE.length, True, 1e3, "mm")
    draw_series(axis, series, scale, gid="w", fill=False, zero_style=":")
    write_values(axis, series, scale, gid="w", only_largest=True)
    _, down = extent(series, scale)
    legend_y = scale.baseline - down - 0.55 - 2 * LINE
    _legend(axis, legend_y)
    return legend_y - 0.45, 0.0


def _displacement(axis: Axes, case: Case) -> Limits:
    """Draws a bar's u (positive along +x, drawn up); returns the y limits."""
    curve = sample(case.name, "bar", "u", points=POINTS)
    heading = (
        "Axial displacement $u$ in mm, positive along $+x$, positive values drawn up",
        "u",
    )
    series = [Series("", curve, BLUE, dashed=False)]
    return _block(axis, 0.0, heading, series, (1e3, "mm", False)), 0.0


def draw_case(case: Case) -> Figure:
    """Draws the structure, internal forces and deformed shape of `case`."""
    figure, axes = panels(3)
    limits = [
        draw_structure(axes[0], case),
        _forces(axes[1], case),
        (_displacement if case.structure == "bar" else _deflection)(axes[2], case),
    ]
    stack(figure, axes, limits)
    return figure
