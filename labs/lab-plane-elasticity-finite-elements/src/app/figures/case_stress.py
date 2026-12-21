"""Lecture: one case against its exact solution: the stress it is coloured by.

One stress component per case at the element centroids, from the finite
element solution and from the exact field at the same points, in MPa,
and the one colour scale both panels share: blue for -limit, white for
zero, orange for +limit.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache

from matplotlib.colors import LinearSegmentedColormap, to_hex

from app.figures.case_layout import solution_of
from app.figures.frame import tidy
from app.figures.parts import BLUE, ORANGE
from app.key import exact_for
from app.numeric.recover import centroid, point_at, stress_at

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
