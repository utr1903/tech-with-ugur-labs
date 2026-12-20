"""Lecture: convergence rates: errors on nested meshes and the slopes between them."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache

from app import reference as ref
from app.cases import build_problem
from app.key import LENGTHS
from app.logging_setup import Logger, get_logger
from app.numeric.energy import strain_energy
from app.numeric.norms import Errors, exact_energy, relative_errors
from app.numeric.solve import FeSolution, Problem, solve_problem

RATE_MESHES = ((2, 2), (4, 4), (8, 8), (16, 16))
MOMENT_MESHES = ((10, 1), (20, 2), (40, 4))
ELEMENTS = ("q4", "t3")

type Solver = Callable[..., FeSolution]


@dataclass(frozen=True)
class MeshResult:
    """What one mesh of a study produced."""

    mesh: tuple[int, int]
    unknowns: int
    errors: Errors
    strain_energy: float
    exact_energy: float


@dataclass(frozen=True)
class Study:
    """One case and element solved on a sequence of meshes."""

    case: str
    element: str
    results: tuple[MeshResult, ...]


def largest_diameter(case: str, mesh: tuple[int, int]) -> float:
    """The longest element diagonal of an nx x nz grid of `case`."""
    nx, nz = mesh
    return math.hypot(LENGTHS[case] / nx, ref.HEIGHT / nz)


def run_study(
    case: str,
    element: str,
    meshes: tuple[tuple[int, int], ...],
    *,
    log: Logger,
    solver: Solver = solve_problem,
) -> Study:
    """Solves `case` on every mesh and measures its errors and energies.

    `solver(problem, log=log)` defaults to the lab's solve; a command may pass
    one that times it, so this module never reads a clock.
    """
    try:
        log.info("Running the study...", case=case, element=element, meshes=meshes)
        results = tuple(
            _measure(build_problem(case, element, mesh), mesh, solver, log)
            for mesh in meshes
        )
    except Exception:
        log.exception("Running the study failed.", case=case, element=element)
        raise
    else:
        log.info("Running the study succeeded.", meshes=len(results))
        return Study(case, element, results)


def _measure(
    problem: Problem, mesh: tuple[int, int], solver: Solver, log: Logger
) -> MeshResult:
    """Solves one problem and measures its errors and both energies."""
    solution = solver(problem, log=log)
    return MeshResult(
        mesh=mesh,
        unknowns=len(solution.free),
        errors=relative_errors(solution),
        strain_energy=strain_energy(solution),
        exact_energy=exact_energy(solution),
    )


def slopes(study: Study) -> tuple[tuple[float, float], ...]:
    """(L2, energy) slope per consecutive pair: log of the error ratio over log of l."""
    pairs = zip(study.results, study.results[1:], strict=False)
    found = []
    for coarse, fine in pairs:
        ratio = largest_diameter(study.case, coarse.mesh) / largest_diameter(
            study.case, fine.mesh
        )
        found.append(
            (
                math.log(coarse.errors.l2 / fine.errors.l2) / math.log(ratio),
                math.log(coarse.errors.energy / fine.errors.energy) / math.log(ratio),
            )
        )
    return tuple(found)  # (57)


@cache
def rate_studies() -> tuple[Study, ...]:
    """The end-shear cantilever on the rate meshes, Q4 then T3."""
    log = get_logger()
    return tuple(
        run_study("cantilever-end-shear", e, RATE_MESHES, log=log) for e in ELEMENTS
    )


@cache
def moment_studies() -> tuple[Study, ...]:
    """The end-moment cantilever on the moment meshes, Q4 then T3."""
    log = get_logger()
    return tuple(
        run_study("cantilever-end-moment", e, MOMENT_MESHES, log=log) for e in ELEMENTS
    )
