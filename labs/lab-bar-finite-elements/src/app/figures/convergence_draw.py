"""Lecture: convergence rates: relative error against element length.

Equation (30) bounds the energy error by c l^p and the L2 error by
c l^(p+1). On log-log axes that is a straight line of slope p (energy)
or p + 1 (L2). One figure per norm, one line per study whose exact u is
not in the element space, and a slope triangle for each degree with the
theory's slope beside it. Smaller elements are to the left.
"""

from __future__ import annotations

import math

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.figures.frame import Frame, curve, tidy
from app.figures.graph import axes_lines, x_tick, y_tick
from app.figures.parts import (
    BLUE,
    GREEN,
    INK,
    ORANGE,
    SMALL_POINTS,
    canvas,
    label,
)
from app.study.converge import MESH_SEQUENCE, Study, studies

WIDTH_INCHES = 8.0
WIDE = 14.0
HIGH = 11.0
LEFT, BOTTOM, WIDTH, HEIGHT = 2.6, 1.8, 10.6, 6.6
METRICS = ("l2", "energy")
# The measure of each figure, its heading and the extra order over p.
HEADINGS = {
    "l2": r"relative error $\|u - u_h\|_{L^2} / \|u\|_{L^2}$ (theory: slope $p + 1$)",
    "energy": r"relative error $\|u - u_h\|_a / \|u\|_a$ (theory: slope $p$)",
}
EXTRA_ORDER = {"l2": 1, "energy": 0}
CASE_COLOURS = {
    "bar-own-weight": GREEN,
    "bar-fixed-fixed-ramp": BLUE,
    "bar-taper-tip-force": ORANGE,
}
CASE_NAMES = {
    "bar-own-weight": "own weight",
    "bar-fixed-fixed-ramp": "ramp",
    "bar-taper-tip-force": "taper",
}
# Triangle legs: this many decades along x, at these left corners.
TRIANGLE_RUN = 0.35
TRIANGLE_X = {1: -1.1, 2: -0.5}
# Decades of error between the bottom of the graph and the triangles.
TRIANGLE_FLOOR = 0.8
DIGITS = 12


def plotted() -> list[Study]:
    """Returns the studies that really converge, in the study's order."""
    return [s for s in studies() if not s.contained]


def _error(study: Study, metric: str, index: int) -> float:
    """Returns the relative error of mesh `index` of `study` in norm `metric`."""
    return float(getattr(study.results[index].errors, metric))


def frame_for(metric: str) -> Frame:
    """Returns the log-log frame: decades of l_e / L and of the error."""
    errors = [_error(s, metric, i) for s in plotted() for i in range(len(s.results))]
    low = math.floor(math.log10(min(errors)))
    high = math.ceil(math.log10(max(errors))) + 0.5
    return Frame(
        LEFT,
        BOTTOM,
        WIDTH,
        HEIGHT,
        (-math.log10(MESH_SEQUENCE[-1]) - 0.2, 0.2),
        (float(low), float(high)),
    )


def _ticks(axis: Axes, frame: Frame) -> None:
    """Writes a tick at every decade of the error and at every mesh size."""
    low, high = frame.y_range
    for k in range(int(low), math.floor(high) + 1):
        y_tick(axis, frame, float(k), "$1$" if k == 0 else rf"$10^{{{k}}}$")
        axis.plot(
            [frame.left, frame.left + frame.width],
            [frame.py(k)] * 2,
            color="#E4E4E4",
            lw=0.8,
            zorder=0,
        )
    for n in MESH_SEQUENCE:
        x_tick(axis, frame, -math.log10(n), "$1$" if n == 1 else f"$1/{n}$")


def _triangle(axis: Axes, frame: Frame, p: int, order: int) -> None:
    """Draws the slope triangle for degree `p`, rising `order` per decade."""
    x0 = TRIANGLE_X[p]
    x1 = x0 + TRIANGLE_RUN
    y0 = frame.y_range[0] + TRIANGLE_FLOOR
    y1 = y0 + order * TRIANGLE_RUN
    # Corners: bottom left, bottom right, top right, back to the start.
    xs = tidy([frame.px(v) for v in (x0, x1, x1, x0)], DIGITS)
    ys = tidy([frame.py(v) for v in (y0, y0, y1, y0)], DIGITS)
    axis.plot(xs, ys, color=INK, lw=1.4, gid=f"triangle-{p}")
    label(
        axis,
        frame.px((x0 + x1) / 2),
        frame.py(y0) - 0.35,
        rf"$p = {p}$: slope ${order}$",
        points=SMALL_POINTS,
        gid=f"slope-{p}",
    )


def _key(axis: Axes, frame: Frame, studies_: list[Study]) -> None:
    """Names each plotted line: colour is the case, dashed squares are p = 2."""
    rows = {1: 0, 2: 0}
    for study in studies_:
        row = rows[study.order]
        rows[study.order] += 1
        y = frame.bottom + frame.height + 1.4 - 0.5 * row
        x = frame.left + 0.4 + 5.0 * (study.order - 1)
        axis.plot(
            [x, x + 1.0],
            [y, y],
            color=CASE_COLOURS[study.case.name],
            lw=2.2,
            ls="--" if study.order == 2 else "-",
            marker="s" if study.order == 2 else "o",
            gid=f"key-{study.case.name}-p{study.order}",
        )
        text = f"{CASE_NAMES[study.case.name]}, $p = {study.order}$"
        label(axis, x + 1.3, y, text, points=SMALL_POINTS, ha="left")


def draw_convergence(metric: str) -> Figure:
    """Draws the log-log error of every converging study in norm `metric`."""
    frame = frame_for(metric)
    figure, axis = canvas(WIDTH_INCHES, WIDE, HIGH)
    _ticks(axis, frame)
    axes_lines(axis, frame, gid="axes")
    for study in plotted():
        curve(
            axis,
            frame,
            [-math.log10(r.elements) for r in study.results],
            [math.log10(_error(study, metric, i)) for i in range(len(study.results))],
            gid=f"error-{study.case.name}-p{study.order}",
            colour=CASE_COLOURS[study.case.name],
            width=2.0,
            marker="s" if study.order == 2 else "o",
            dashed=study.order == 2,
            digits=DIGITS,
        )
    for p in (1, 2):
        _triangle(axis, frame, p, p + EXTRA_ORDER[metric])
    _key(axis, frame, plotted())
    label(axis, WIDE / 2, 10.6, HEADINGS[metric], gid="title", colour=INK)
    label(
        axis,
        frame.left + frame.width / 2,
        0.55,
        r"element length $\ell_e / L$",
        gid="x-label",
    )
    return figure
