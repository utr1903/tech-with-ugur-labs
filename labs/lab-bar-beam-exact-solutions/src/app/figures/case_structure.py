"""Lecture steps 1 and 2: the structure of a load case, as the first panel shows it.

The member runs from x = 0 (left) to x = L (right) with its two
supports and its load. A beam's load acts along z, which points down
the page, so its arrows point down onto the member; a bar's load acts
along x, so its arrows point right, along the member. The tapered bar
is drawn narrowing to (1 - alpha) of its depth at x = L, as its area
A(x) = A_0 (1 - alpha x / L) does.
"""

from __future__ import annotations

import sympy as sp
from matplotlib.axes import Axes
from matplotlib.patches import Polygon

from app.cases.model import Case
from app.errors import FigureError
from app.figures.layout import LEFT, RIGHT, Limits
from app.figures.loads import distributed_load, point_load
from app.figures.parts import BLUE, INK, arrow, dimension, label
from app.figures.structure import member, support
from app.reference.section import TAPER
from app.symbols import ALPHA, Q0, Q

AXIS_Y = 2.3
DEPTH = 0.4
# The tapered bar is drawn deeper at x = 0 so its narrowing shows.
TAPER_DEPTH = 0.6
# A point force on a beam stands tallest; a bar's loads stay lower.
HEIGHT = 5.1
BAR_HEIGHT = 4.2
_MIDDLE = (LEFT + RIGHT) / 2
_TOP = AXIS_Y + DEPTH / 2
_ARROWS = 8
_RAMP_ARROWS = 5
_WALL_GAP = 0.15


def load_kind(case: Case) -> str:
    """Names the case's load: uniform, ramp, midspan or tip (a force at L)."""
    load: sp.Expr = case.load
    if load.has(sp.SingularityFunction):
        return "midspan"
    if load.has(Q0):
        return "ramp"
    if load == Q:
        return "uniform"
    if load == 0:
        return "tip"
    raise FigureError(f"no drawing for the load {load} of {case.name!r}")


def _tapered(axis: Axes) -> None:
    """Draws the tapered bar, TAPER_DEPTH deep at x = 0, (1 - alpha) of it at L."""
    near, far = TAPER_DEPTH / 2, TAPER_DEPTH * (1 - TAPER) / 2
    corners = [
        (LEFT, AXIS_Y - near),
        (RIGHT, AXIS_Y - far),
        (RIGHT, AXIS_Y + far),
        (LEFT, AXIS_Y + near),
    ]
    axis.add_patch(
        Polygon(
            corners, closed=True, facecolor="white", edgecolor=INK, lw=1.4, gid="member"
        )
    )
    label(axis, _MIDDLE, AXIS_Y + 0.75, r"$A = A_0\,(1 - \alpha x/L)$", gid="taper")


def _bar_load(axis: Axes, kind: str) -> None:
    """Draws a bar's load: axial arrows along the member, or P at its free end."""
    if kind == "tip":
        # The tip force pulls the free end along +x.
        arrow(
            axis, (RIGHT, AXIS_Y), (RIGHT + 0.9, AXIS_Y), gid="point-load", colour=BLUE
        )
        label(axis, RIGHT + 0.45, AXIS_Y + 0.45, "$P$", gid="point-load-label")
        return
    # Uniform (own weight), or rising linearly to the right like q_0 x / L;
    # the ramp has fewer, longer arrows so even its first one shows a shaft.
    if kind == "uniform":
        heights = [1.0] * _ARROWS
    else:
        heights = [(i + 1) / _RAMP_ARROWS for i in range(_RAMP_ARROWS)]
    y = _TOP + 0.35
    distributed_load(axis, LEFT, RIGHT, y, heights, direction="right")
    text = r"$q = \rho g A$" if kind == "uniform" else r"$q = q_0\,x/L$"
    label(axis, _MIDDLE, y + 0.5, text, gid="load-label")


def _beam_load(axis: Axes, kind: str, supports: tuple[str, str]) -> None:
    """Draws a beam's load: arrows down onto the member, or P down at a point."""
    if kind == "uniform":
        # Clear of a clamping wall, whose top rises above the member.
        start = LEFT + (_WALL_GAP if supports[0] == "clamped" else 0.0)
        end = RIGHT - (_WALL_GAP if supports[1] == "clamped" else 0.0)
        distributed_load(axis, start, end, _TOP, [0.8] * 11, direction="down")
        label(axis, _MIDDLE, _TOP + 1.15, "$q$", gid="load-label")
    elif kind in ("tip", "midspan"):
        at = RIGHT if kind == "tip" else _MIDDLE
        point_load(axis, at, _TOP, "$P$", direction="down")
    else:
        raise FigureError(f"no drawing for a {kind!r} load on a beam")


def draw_structure(axis: Axes, case: Case) -> Limits:
    """Draws the title, member, supports, load and length L; returns y limits."""
    height = BAR_HEIGHT if case.structure == "bar" else HEIGHT
    label(axis, 0.3, height - 0.4, case.title, gid="title", ha="left")
    if case.stiffness.has(ALPHA):
        _tapered(axis)
    else:
        member(axis, LEFT, RIGHT, AXIS_Y, depth=DEPTH)
    start, end = case.supports
    support(axis, start, LEFT, AXIS_Y, side="left", depth=DEPTH, prefix="start-")
    support(axis, end, RIGHT, AXIS_Y, side="right", depth=DEPTH, prefix="end-")
    kind = load_kind(case)
    if case.structure == "bar":
        _bar_load(axis, kind)
    else:
        _beam_load(axis, kind, case.supports)
    dimension(axis, (LEFT, 0.95), (RIGHT, 0.95), "$L$", gid="length")
    return 0.0, height
