"""Lecture: convergence rates: the study of errors and energy on meshes of 1 to 64.

Every case is solved at both degrees on the ladder 1, 2, 4, ... 64
elements; the slopes between the last two meshes are the measured rates.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cache

from app.cases import CASES, BarCase
from app.logging_setup import Logger, get_logger
from app.numeric.energy import strain_energy
from app.numeric.norms import Errors, relative_errors
from app.numeric.solve import FeSolution, solve_case

MESH_SEQUENCE = (1, 2, 4, 8, 16, 32, 64)
ORDERS = (1, 2)


@dataclass(frozen=True)
class MeshResult:
    """One mesh of a study: its errors, its energy and the solution itself."""

    elements: int
    errors: Errors
    strain_energy: float
    solution: FeSolution


@dataclass(frozen=True)
class Study:
    """One case at one degree over the whole mesh ladder."""

    case: BarCase
    order: int
    results: tuple[MeshResult, ...]
    contained: bool  # u lies in the element space, so errors are rounding


def is_contained(case: BarCase, order: int) -> bool:
    """True when the exact u is a polynomial of degree at most `order`."""
    if case.stiffness.degree != 0:
        return False
    # u' = N / EA: a load q of degree m gives u of degree m + 2, none gives 1.
    silent = all(c == 0.0 for c in case.load.coefficients)
    u_degree = 1 if silent else case.load.degree + 2
    return u_degree <= order


def run_study(case: BarCase, order: int, *, log: Logger) -> Study:
    """Solves `case` at degree `order` on every mesh of the ladder."""
    results = []
    for elements in MESH_SEQUENCE:
        solution = solve_case(case, elements=elements, order=order, log=log)
        results.append(
            MeshResult(
                elements=elements,
                errors=relative_errors(solution),
                strain_energy=strain_energy(solution),
                solution=solution,
            )
        )
    return Study(
        case=case,
        order=order,
        results=tuple(results),
        contained=is_contained(case, order),
    )


def slope(coarse: float, fine: float) -> float:
    """The rate log2(coarse / fine) between a mesh and its halved mesh."""
    return math.log2(coarse / fine)


@cache
def studies() -> tuple[Study, ...]:
    """All eight studies, computed once per process, in lecture order."""
    log = get_logger()
    return tuple(
        run_study(case, order, log=log) for case in CASES.values() for order in ORDERS
    )
