"""Lecture: convergence rates: relative error against the largest element diameter.

Two panels for the end-shear cantilever on its nested meshes, the L2
error on the left and the energy error on the right, both elements,
log-log against the largest element diameter. Equation (57) turns the
error ratio between meshes into a slope; a slope triangle in each panel
shows the theory's (2 for L2, 1 for energy). Smaller elements are to the
left, so the lines fall to the left.
"""

from __future__ import annotations

import math

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.figures.frame import Frame, curve, tidy
from app.figures.graph import axes_lines, x_tick, y_tick
from app.figures.parts import (
    BLUE,
    GRID,
    INK,
    ORANGE,
    SMALL_POINTS,
    WIDTH_INCHES,
    canvas,
    label,
)
from app.study.rates import Study, largest_diameter, rate_studies, slopes

# 0.6 units to the right of the right panel's x label, so it is not cut.
WIDE = 14.6
HIGH = 7.6
BOTTOM, HEIGHT, WIDTH = 2.0, 4.2, 4.6
LEFTS = {"l2": 2.0, "energy": 8.8}
METRICS = ("l2", "energy")
HEADINGS = {"l2": "relative $L^2$ error", "energy": "relative energy error"}
THEORY = {"l2": 2, "energy": 1}
MM = 1000.0  # diameters are plotted in millimetres
X_RANGE = (0.8, 2.0)
COLOURS = {"q4": BLUE, "t3": ORANGE}
NAMES = {"q4": "Q4", "t3": "T3"}
# The triangle's legs in decades, and where it stands above the bottom.
TRIANGLE_RUN = 0.3
TRIANGLE_X = 1.5
TRIANGLE_FLOOR = 0.55
KEY_ROOM = 0.8
DIGITS = 6


def _errors(metric: str) -> list[float]:
    """Returns every plotted error of `metric`."""
    return [float(getattr(r.errors, metric)) for s in rate_studies() for r in s.results]


def frame_of(metric: str) -> Frame:
    """Returns the log-log frame of panel `metric`: decades of mm and of error."""
    logs = [math.log10(e) for e in _errors(metric)]
    low = math.floor((min(logs) - 0.1) * 2) / 2
    # Headroom above the data, where the key stands.
    high = math.ceil((max(logs) + KEY_ROOM) * 2) / 2
    return Frame(LEFTS[metric], BOTTOM, WIDTH, HEIGHT, X_RANGE, (low, high))


def _diameter(study: Study, index: int) -> float:
    """The largest element diameter of mesh `index` of `study`, in mm."""
    return largest_diameter(study.case, study.results[index].mesh) * MM


def _ticks(axis: Axes, frame: Frame) -> None:
    """Writes a tick and a grid line at every decade of error, a tick at each mesh."""
    low, high = frame.y_range
    # Errors are fractions: no tick above 1.
    for k in range(math.ceil(low), min(math.floor(high), 0) + 1):
        y_tick(axis, frame, float(k), "$1$" if k == 0 else rf"$10^{{{k}}}$")
        axis.plot(
            [frame.left, frame.left + frame.width],
            [frame.py(k)] * 2,
            color=GRID,
            lw=0.8,
            zorder=0,
        )
    for result in rate_studies()[0].results:
        d = largest_diameter(rate_studies()[0].case, result.mesh) * MM
        x_tick(axis, frame, math.log10(d), f"${d:.3g}$")


def _triangle(axis: Axes, frame: Frame, metric: str) -> None:
    """Draws the slope triangle of the theory, rising `order` per decade."""
    order = THEORY[metric]
    x0, x1 = TRIANGLE_X, TRIANGLE_X + TRIANGLE_RUN
    y0 = frame.y_range[0] + TRIANGLE_FLOOR
    y1 = y0 + order * TRIANGLE_RUN
    xs = tidy([frame.px(v) for v in (x0, x1, x1, x0)], DIGITS)
    ys = tidy([frame.py(v) for v in (y0, y0, y1, y0)], DIGITS)
    axis.plot(xs, ys, color=INK, lw=1.4, gid=f"triangle-{metric}")
    label(
        axis,
        frame.px((x0 + x1) / 2),
        frame.py(y0) - 0.4,
        f"slope {order}",
        points=SMALL_POINTS,
        gid=f"slope-{metric}",
    )


def _key(axis: Axes, frame: Frame, metric: str) -> None:
    """Names each line with the slope its last two meshes measured."""
    top = frame.bottom + frame.height
    for row, study in enumerate(rate_studies()):
        measured = slopes(study)[-1][METRICS.index(metric)]
        y = top - 0.5 - 0.55 * row
        x = frame.left + 0.3
        axis.plot(
            [x, x + 0.9],
            [y, y],
            color=COLOURS[study.element],
            lw=2.0,
            ls="--" if study.element == "t3" else "-",
            marker="s" if study.element == "t3" else "o",
            gid=f"key-line-{metric}-{study.element}",
        )
        text = f"{NAMES[study.element]}, slope {measured:.2f}"
        label(
            axis,
            x + 1.15,
            y,
            text,
            points=SMALL_POINTS,
            ha="left",
            gid=f"key-{metric}-{study.element}",
        )


def _panel(axis: Axes, metric: str) -> None:
    """Draws one panel: axes, both elements' lines, triangle, key, labels."""
    frame = frame_of(metric)
    _ticks(axis, frame)
    axes_lines(axis, frame, gid=f"axes-{metric}")
    for study in rate_studies():
        curve(
            axis,
            frame,
            [math.log10(_diameter(study, i)) for i in range(len(study.results))],
            [math.log10(float(getattr(r.errors, metric))) for r in study.results],
            gid=f"{metric}-{study.element}",
            colour=COLOURS[study.element],
            width=2.0,
            marker="s" if study.element == "t3" else "o",
            dashed=study.element == "t3",
            digits=DIGITS,
        )
    _triangle(axis, frame, metric)
    _key(axis, frame, metric)
    middle = frame.left + frame.width / 2
    label(axis, middle, BOTTOM + HEIGHT + 0.6, HEADINGS[metric], gid=f"title-{metric}")
    label(
        axis,
        middle,
        0.6,
        r"largest element diameter $\ell_{\max}$ (mm)",
        gid=f"x-{metric}",
    )


def draw_convergence() -> Figure:
    """Draws both panels of the end-shear cantilever's convergence."""
    figure, axis = canvas(WIDTH_INCHES, WIDE, HIGH)
    for metric in METRICS:
        _panel(axis, metric)
    return figure
