"""Lecture: the checks, together: all eight, in the order of the lecture.

`case_checks` is what one solve on its default mesh can be held to; the
tour prints it per case and element. `run_checks` adds the studies: the
rates, the energy ladders, the locking table and the link to part 1.
"""

from __future__ import annotations

from app.cases import CASE_NAMES, build_problem
from app.checks.energy import check_energy
from app.checks.equilibrium import check_equilibrium
from app.checks.link import check_link
from app.checks.locking import check_locking
from app.checks.model import CheckResult, held_count
from app.checks.notations import check_notations
from app.checks.patch import check_patch
from app.checks.rates import check_rates
from app.checks.solver import check_solver
from app.logging_setup import Logger
from app.numeric.solve import FeSolution, solve_problem
from app.study.locking import locking_table
from app.study.rates import ELEMENTS, moment_studies, rate_studies

ORDER = (
    "solver",
    "notations",
    "patch",
    "rates",
    "energy",
    "equilibrium",
    "locking",
    "link",
)


def case_checks(solution: FeSolution) -> tuple[CheckResult, ...]:
    """Every check one solve on its default mesh can be held to."""
    problem = solution.problem
    if problem.case == "patch":
        per_case = (*check_notations(problem), *check_patch(solution))
    else:
        per_case = check_equilibrium(solution)
    return (*check_solver(solution), *per_case, *check_energy(solution))


def default_solutions(*, log: Logger) -> tuple[FeSolution, ...]:
    """Every case on both elements at its default mesh, Q4 first."""
    return tuple(
        solve_problem(build_problem(case, element, None), log=log)
        for case in CASE_NAMES
        for element in ELEMENTS
    )


def run_checks(*, log: Logger) -> tuple[CheckResult, ...]:
    """All eight checks: default solves, studies, locking table, link."""
    try:
        log.info("Running the checks...")
        results = [r for s in default_solutions(log=log) for r in case_checks(s)]
        for study in rate_studies():
            results += [*check_rates(study), *check_energy(study)]
        for study in moment_studies():
            results += check_energy(study)
        results += check_locking(locking_table(log=log))
        results += check_link()
        ordered = tuple(sorted(results, key=lambda r: ORDER.index(r.check)))
    except Exception:
        log.exception("Running the checks failed.")
        raise
    else:
        held, limited = held_count(ordered)
        log.info(
            "Running the checks succeeded.",
            lines=len(ordered),
            checks=limited,
            passed=held,
        )
        return ordered
