"""Lecture: one case against its exact solution: where its panels sit.

The case is solved once on its default Q4 mesh; the magnification is the
round number that draws its largest displacement as about a tenth of
the body's length, and the layout puts the three panels side by side,
or stacked for a long body, with room for the deformed mesh.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cache

from app.cases import build_problem
from app.logging_setup import get_logger
from app.numeric.solve import FeSolution, solve_problem

WIDE = 14.0
LEFT, RIGHT, GAP = 2.6, 0.4, 0.5
# Width of the long cantilever's panels, in page units.
STACK_WIDTH = 11.0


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
