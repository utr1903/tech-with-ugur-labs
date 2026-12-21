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

from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from app.figures.case_layout import WIDE, Layout, layout_of, magnification, solution_of
from app.figures.case_stress import (
    CASE_COMPONENT,
    stress_colour,
    stress_limit,
    stresses,
)
from app.figures.drawing import axes_note, down_canvas, outline
from app.figures.graph import value_text
from app.figures.parts import BLUE, GREY, INK, SMALL_POINTS, WIDTH_INCHES, label

STEPS = 64
BAR_LEFT, BAR_RIGHT, BAR_HEIGHT = 4.2, 10.2, 0.35
# Page distance between two caption lines under the scale.
NOTE_STEP = 0.6


TITLES = ("mesh and deformed mesh", "finite element", "exact")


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


def _captions(case: str) -> list[tuple[str, str]]:
    """The caption lines under the scale, with their ids.

    A stress of one sign uses one half of the scale only; the third line
    says so, so the empty half does not read as missing data.
    """
    symbol = CASE_COMPONENT[case].symbol
    lines = [
        (
            "caption",
            f"Deformed mesh magnified {magnification(case)} times; grey is undeformed.",
        ),
        (
            "scale-note",
            f"${symbol}$ at the element centroids, one colour scale for both panels.",
        ),
    ]
    if min(min(values) for values in stresses(case)) >= 0:
        lines.append(
            (
                "sign-note",
                rf"${symbol} \geq 0$ here, so only the upper half of the scale "
                "is used.",
            )
        )
    return lines


def draw_case(case: str) -> Figure:
    """Draws `case`: deformed mesh, then finite element and exact stress."""
    layout = layout_of(case)
    captions = _captions(case)
    # the layout leaves room for two caption lines; a third adds one step
    height = layout.height + NOTE_STEP * (len(captions) - 2)
    figure, axis = down_canvas(WIDTH_INCHES, WIDE, height)
    _meshes(axis, case, layout)
    _stress_panels(axis, case, layout)
    _bar(axis, case, layout)
    for (x, z), title in zip(layout.titles, TITLES, strict=True):
        label(axis, x, z, title, points=SMALL_POINTS, ha="left")
    axes_note(axis, 0.5, layout.origins[0][1] - 0.2, arm=0.8)
    for k, (gid, line) in enumerate(captions):
        label(
            axis,
            WIDE / 2,
            layout.bar_z + 1.7 + NOTE_STEP * k,
            line,
            points=SMALL_POINTS,
            gid=gid,
        )
    return figure
