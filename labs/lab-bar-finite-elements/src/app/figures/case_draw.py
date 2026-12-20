"""Lecture: the checks: u_h and N_h over the exact u and N, a solve against the key.

One figure per case, on 4 linear elements. The top panel shows the
displacement in mm: the nodal values u_h joined by straight lines, over
the exact u in grey. For constant EA the nodes are exact (31), so every
marker sits on the grey curve; for the taper they are not, and the markers
leave it. The bottom panel shows the normal force in kN: N_h = EA u_h'
(32) is one piece per element, over the exact N in grey.
"""

from __future__ import annotations

import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from app.cases import BarCase, case_named
from app.figures.frame import Frame, baseline, curve, padded, tidy
from app.figures.graph import axes_lines, value_text, x_tick, y_tick
from app.figures.parts import BLUE, GREY, INK, SMALL_POINTS, canvas, label
from app.key import exact_n, exact_u
from app.numeric.recover import force_at
from app.numeric.solve import FeSolution
from app.study.converge import studies

WIDTH_INCHES = 8.0
WIDE = 14.0
HIGH = 11.3
ELEMENTS = 4
ORDER = 1
SAMPLES = 101
LEFT, WIDTH = 2.8, 10.2
U_BOTTOM, N_BOTTOM, PANEL_HEIGHT = 6.5, 1.4, 3.0
# Metres to millimetres and newtons to kilonewtons.
MM, KN = 1e3, 1e-3
# Decimals kept: displacements in mm can be 1e-4, so six would blur them.
DIGITS = 12


def solution_of(name: str) -> FeSolution:
    """Returns the solve of case `name` on 4 linear elements, from the study."""
    study = next(s for s in studies() if s.case.name == name and s.order == ORDER)
    return next(r for r in study.results if r.elements == ELEMENTS).solution


def _curve_xs(case: BarCase) -> list[float]:
    """Returns the sample positions along the whole bar."""
    return [float(x) for x in np.linspace(0.0, case.length, SAMPLES)]


def frames_for(case: BarCase) -> tuple[Frame, Frame]:
    """Returns the frames of the displacement panel and the force panel."""
    xs = _curve_xs(case)
    u, n = exact_u(case), exact_n(case)
    solution = solution_of(case.name)
    u_values = [u(x) * MM for x in xs] + [d * MM for d in solution.displacements]
    n_values = [n(x) * KN for x in xs]
    x_range = (0.0, case.length)
    return (
        Frame(LEFT, U_BOTTOM, WIDTH, PANEL_HEIGHT, x_range, padded(u_values)),
        Frame(LEFT, N_BOTTOM, WIDTH, PANEL_HEIGHT, x_range, padded(n_values)),
    )


def _y_ticks(axis: Axes, frame: Frame, values: list[float]) -> None:
    """Writes 0 and the largest and smallest of `values` on the left edge."""
    for y in sorted({0.0, max(values), min(values)}):
        y_tick(axis, frame, float(tidy([y])[0]), "$0$" if y == 0 else value_text(y))


def _legend(axis: Axes, y: float) -> None:
    """Names the grey curve and the blue one in a row at height `y`."""
    entries = ((GREY, 3.2, "exact"), (BLUE, 5.8, "finite element, 4 linear elements"))
    for colour, x, text in entries:
        axis.plot([x, x + 0.9], [y, y], color=colour, lw=2.6, gid=f"legend-{x}")
        label(axis, x + 1.1, y, text, points=SMALL_POINTS, ha="left")


def _displacement(axis: Axes, case: BarCase, frame: Frame) -> None:
    """Draws the exact u in mm and the nodal u_h joined by lines."""
    xs, u = _curve_xs(case), exact_u(case)
    solution = solution_of(case.name)
    axes_lines(axis, frame, gid="axes-u")
    baseline(axis, frame, gid="baseline-u")
    curve(
        axis,
        frame,
        xs,
        [u(x) * MM for x in xs],
        gid="exact-u",
        colour=GREY,
        width=4.0,
        digits=DIGITS,
    )
    nodes = [float(x) for x in solution.mesh.nodes]
    curve(
        axis,
        frame,
        nodes,
        [d * MM for d in solution.displacements],
        gid="fe-u",
        marker="o",
        digits=DIGITS,
    )
    _y_ticks(axis, frame, [u(x) * MM for x in xs])
    for i, x in enumerate(nodes):
        x_tick(axis, frame, x, f"${x:g}$")
        label(
            axis,
            frame.px(x),
            frame.bottom - 0.95,
            f"${i + 1}$",
            points=SMALL_POINTS,
            colour=GREY,
        )
    label(
        axis,
        frame.left - 0.3,
        frame.bottom - 0.95,
        "node",
        points=SMALL_POINTS,
        colour=GREY,
        ha="right",
    )
    label(
        axis,
        frame.left - 0.3,
        frame.bottom - 0.45,
        r"$x$ in m",
        points=SMALL_POINTS,
        ha="right",
    )


def _force(axis: Axes, case: BarCase, frame: Frame) -> None:
    """Draws the exact N in kN and N_h as one piece per element."""
    xs, n = _curve_xs(case), exact_n(case)
    solution = solution_of(case.name)
    mesh, d = solution.mesh, solution.displacements
    axes_lines(axis, frame, gid="axes-n")
    baseline(axis, frame, gid="baseline-n")
    curve(
        axis,
        frame,
        xs,
        [n(x) * KN for x in xs],
        gid="exact-n",
        colour=GREY,
        width=4.0,
        digits=DIGITS,
    )
    for e, connectivity in enumerate(mesh.elements):
        ends = [float(mesh.nodes[connectivity[0]]), float(mesh.nodes[connectivity[-1]])]
        # (32) N_h = EA u_h' at the two ends of the element
        forces = [force_at(mesh, d, e, xi, case.stiffness) * KN for xi in (-1.0, 1.0)]
        curve(axis, frame, ends, forces, gid=f"step-{e}", digits=DIGITS)
    _y_ticks(axis, frame, [n(x) * KN for x in xs])
    for x in [float(v) for v in mesh.nodes]:
        x_tick(axis, frame, x, f"${x:g}$")
    label(
        axis,
        frame.left - 0.3,
        frame.bottom - 0.45,
        r"$x$ in m",
        points=SMALL_POINTS,
        ha="right",
    )


def draw_case(name: str) -> Figure:
    """Draws case `name`: u_h over u above, N_h over N below."""
    case = case_named(name)
    figure, axis = canvas(WIDTH_INCHES, WIDE, HIGH)
    u_frame, n_frame = frames_for(case)
    label(axis, WIDE / 2, 10.85, case.title, gid="title", colour=INK)
    _legend(axis, 10.25)
    label(axis, LEFT, 9.8, r"displacement $u$ in mm", gid="heading-u", ha="left")
    _displacement(axis, case, u_frame)
    label(axis, LEFT, 5.1, r"normal force $N$ in kN", gid="heading-n", ha="left")
    _force(axis, case, n_frame)
    return figure
