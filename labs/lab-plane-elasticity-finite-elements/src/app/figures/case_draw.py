"""Lecture: one case against its exact solution: deformed mesh and stress.

Each figure solves its case on the default Q4 mesh and shows three
panels: the undeformed mesh (grey) under the deformed one, magnified by
a round number chosen so the largest displacement draws as about a tenth
of the body's length; then one stress component at the element
centroids, once from the finite element solution and once from the exact
field at the same points. The two stress panels are two views of one
colour scale, so equal colours mean equal stresses. Positions are the
mesh's own, z downwards.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cache

from matplotlib.axes import Axes
from matplotlib.colors import LinearSegmentedColormap, to_hex
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from app.cases import build_problem
from app.figures.drawing import axes_note, down_canvas, outline
from app.figures.frame import tidy
from app.figures.graph import value_text
from app.figures.parts import BLUE, GREY, INK, ORANGE, SMALL_POINTS, label
from app.key import exact_for
from app.logging_setup import get_logger
from app.numeric.recover import centroid, point_at, stress_at
from app.numeric.solve import FeSolution, solve_problem

WIDTH_INCHES = 8.0
WIDE = 14.0
LEFT, RIGHT, GAP = 2.6, 0.4, 0.5
# Width of the long cantilever's panels, in page units.
STACK_WIDTH = 11.0
STEPS = 64
BAR_LEFT, BAR_RIGHT, BAR_HEIGHT = 4.2, 10.2, 0.35
PASCALS_PER_MPA = 1e6
DIGITS = 4
SCALE_MAP = LinearSegmentedColormap.from_list("stress", [BLUE, "#FFFFFF", ORANGE])


@dataclass(frozen=True)
class Component:
    """One stress component: its name, its index in (xx, zz, xz) and its symbol."""

    name: str
    index: int
    symbol: str


XX = Component("xx", 0, r"\sigma_{xx}")
XZ = Component("xz", 2, r"\sigma_{xz}")
CASE_COMPONENT = {
    "patch": XX,
    "cantilever-end-moment": XX,
    "cantilever-end-shear": XZ,
}
TITLES = ("mesh and deformed mesh", "finite element", "exact")


@dataclass(frozen=True)
class Layout:
    """Where the three panels, their titles and the colour bar sit on the page."""

    scale: float  # page units per metre
    origins: tuple[tuple[float, float], ...]  # page position of each body's corner
    titles: tuple[tuple[float, float], ...]
    bar_z: float
    height: float
    corner: tuple[float, float]  # the body's smallest (x, z), in metres


@cache
def solution_of(case: str) -> FeSolution:
    """The case on its default Q4 mesh, solved once per process."""
    return solve_problem(build_problem(case, "q4", None), log=get_logger())


def _extent(case: str) -> tuple[float, float, float, float]:
    """Returns (x_min, z_min, length, height) of the case's body, in metres."""
    nodes = solution_of(case).problem.mesh.nodes
    low, high = nodes.min(axis=0), nodes.max(axis=0)
    return (
        float(low[0]),
        float(low[1]),
        float(high[0] - low[0]),
        float(high[1] - low[1]),
    )


def magnification(case: str) -> int:
    """The 1, 2 or 5 times a power of ten that draws the largest displacement
    closest to a tenth of the body's length."""
    length = _extent(case)[2]
    largest = float(abs(solution_of(case).displacements).max())
    target = 0.1 * length / largest
    rounds = [m * 10**k for k in range(9) for m in (1, 2, 5)]
    return int(min(rounds, key=lambda r: abs(math.log(r / target))))


def _reserve(case: str, scale: float) -> tuple[float, float]:
    """Page room the deformed mesh needs above and below the body, plus a margin."""
    solution = solution_of(case)
    nodes = solution.problem.mesh.nodes
    moved = nodes[:, 1] + magnification(case) * solution.displacements[1::2]
    above = max(0.0, float(nodes[:, 1].min() - moved.min()))
    below = max(0.0, float(moved.max() - nodes[:, 1].max()))
    return above * scale + 0.4, below * scale + 0.4


def layout_of(case: str) -> Layout:
    """Side by side for a body of aspect up to 2.5, stacked for a long one."""
    x0, z0, length, height = _extent(case)
    if length / height > 2.5:
        scale = STACK_WIDTH / length
    else:
        scale = (WIDE - LEFT - RIGHT - 2 * GAP) / 3 / length
    body_h = height * scale
    above, below = _reserve(case, scale)
    if length / height > 2.5:
        top = [0.7, 0.0, 0.0]
        body_z = [top[0] + 0.6 + above]
        top[1] = body_z[0] + body_h + below + 0.4
        body_z.append(top[1] + 0.6)
        top[2] = body_z[1] + body_h + 0.6
        body_z.append(top[2] + 0.6)
        bar_z = body_z[2] + body_h + 0.8
        origins = tuple((LEFT, z) for z in body_z)
        titles = tuple((LEFT, t) for t in top)
    else:
        body_z0 = 0.7 + 0.6 + above
        step = scale * length + GAP
        origins = tuple((LEFT + k * step, body_z0) for k in range(3))
        titles = tuple((o[0], 0.7) for o in origins)
        bar_z = body_z0 + body_h + below + 0.5
    return Layout(scale, origins, titles, bar_z, bar_z + 2.9, (x0, z0))


def _mpa(values: list[float]) -> list[float]:
    """Pascals as megapascals, rounded before they are coloured."""
    return tidy([v / PASCALS_PER_MPA for v in values], DIGITS)


@cache
def stresses(case: str) -> tuple[list[float], list[float]]:
    """The stress component at every centroid, in MPa: (finite element, exact)."""
    solution = solution_of(case)
    index = CASE_COMPONENT[case].index
    exact = exact_for(solution.problem)
    field = (exact.sigma_xx, exact.sigma_zz, exact.sigma_xz)[index]
    xi = centroid(solution.problem.mesh.element)
    count = len(solution.problem.mesh.elements)
    fe = [stress_at(solution, k, xi)[index] for k in range(count)]
    true = [field(*point_at(solution, k, xi)) for k in range(count)]
    return _mpa(fe), _mpa(true)


def stress_limit(case: str) -> float:
    """The largest stress magnitude of either panel: the scale's end."""
    fe, exact = stresses(case)
    return max(abs(v) for v in (*fe, *exact))


def stress_colour(value: float, limit: float) -> str:
    """The colour of `value` on the scale from -limit (blue) to +limit (orange)."""
    return str(to_hex(SCALE_MAP(0.5 + 0.5 * value / limit)))


def _page(layout: Layout, panel: int, x: float, z: float) -> tuple[float, float]:
    """Returns the page position of the body point (x, z) in panel `panel`."""
    ox, oz = layout.origins[panel]
    return (
        ox + layout.scale * (x - layout.corner[0]),
        oz + layout.scale * (z - layout.corner[1]),
    )


def _meshes(axis: Axes, case: str, layout: Layout) -> None:
    """Draws the undeformed mesh, grey, under the deformed one, blue."""
    solution = solution_of(case)
    factor = magnification(case)
    nodes = solution.problem.mesh.nodes
    moved = nodes + factor * solution.displacements.reshape(-1, 2)
    for k, cell in enumerate(solution.problem.mesh.elements, start=1):
        grey = [_page(layout, 0, *nodes[a]) for a in cell]
        blue = [_page(layout, 0, *moved[a]) for a in cell]
        outline(axis, grey, f"undeformed-{k}", edge=GREY, width=1.0)
        outline(axis, blue, f"deformed-{k}", edge=BLUE, width=1.6)


def _stress_panels(axis: Axes, case: str, layout: Layout) -> None:
    """Fills every element with its centroid stress, finite element then exact."""
    solution = solution_of(case)
    nodes = solution.problem.mesh.nodes
    limit = stress_limit(case)
    for panel, (kind, values) in enumerate(
        zip(("fe", "exact"), stresses(case), strict=True), start=1
    ):
        for k, cell in enumerate(solution.problem.mesh.elements, start=1):
            corners = [_page(layout, panel, *nodes[a]) for a in cell]
            outline(
                axis,
                corners,
                f"{kind}-{k}",
                edge=INK,
                fill=stress_colour(values[k - 1], limit),
                width=0.8,
            )


def _bar(axis: Axes, case: str, layout: Layout) -> None:
    """Draws the colour scale, its three values and its name."""
    limit = stress_limit(case)
    width = (BAR_RIGHT - BAR_LEFT) / STEPS
    for s in range(STEPS):
        value = limit * (2 * (s + 0.5) / STEPS - 1)
        axis.add_patch(
            Rectangle(
                (BAR_LEFT + s * width, layout.bar_z),
                width * 1.02,
                BAR_HEIGHT,
                facecolor=stress_colour(value, limit),
                edgecolor="none",
                gid=f"bar-{s}",
            )
        )
    below = layout.bar_z + BAR_HEIGHT + 0.35
    for fraction, value in ((0.0, -limit), (0.5, 0.0), (1.0, limit)):
        x = BAR_LEFT + fraction * (BAR_RIGHT - BAR_LEFT)
        label(axis, x, below, value_text(value), points=SMALL_POINTS)
    symbol = CASE_COMPONENT[case].symbol
    label(
        axis,
        BAR_LEFT - 0.3,
        layout.bar_z + BAR_HEIGHT / 2,
        rf"${symbol}$ (MPa)",
        points=SMALL_POINTS,
        ha="right",
        gid="bar-name",
    )


def draw_case(case: str) -> Figure:
    """Draws `case`: deformed mesh, then finite element and exact stress."""
    layout = layout_of(case)
    figure, axis = down_canvas(WIDTH_INCHES, WIDE, layout.height)
    _meshes(axis, case, layout)
    _stress_panels(axis, case, layout)
    _bar(axis, case, layout)
    for (x, z), title in zip(layout.titles, TITLES, strict=True):
        label(axis, x, z, title, points=SMALL_POINTS, ha="left")
    axes_note(axis, 0.5, layout.origins[0][1] - 0.2, arm=0.8)
    symbol = CASE_COMPONENT[case].symbol
    lines = (
        f"Deformed mesh magnified {magnification(case)} times; grey is undeformed.",
        f"${symbol}$ at the element centroids, one colour scale for both panels.",
    )
    for k, (gid, line) in enumerate(zip(("caption", "scale-note"), lines, strict=True)):
        label(
            axis,
            WIDE / 2,
            layout.bar_z + 1.7 + 0.6 * k,
            line,
            points=SMALL_POINTS,
            gid=gid,
        )
    return figure
