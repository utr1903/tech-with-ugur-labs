"""Lecture step 6: every check of one solution, in the order of the lecture.

Residual, handbook, statics, the Timoshenko limit, SciPy's solver and
SymPy's beam; the commands print the lines and count the ones that hold.
"""

from __future__ import annotations

from app.cases.catalogue import all_solutions, solve_case
from app.cases.model import Case
from app.checks.bvp import check_bvp
from app.checks.limits import check_limit
from app.checks.model import CheckLine
from app.checks.residual import check_residual
from app.checks.statics import check_statics
from app.checks.sympy_beam import check_sympy_beam
from app.checks.textbook import check_textbook
from app.logging_setup import Logger
from app.solve.model import Solution


def run_checks(
    case: Case,
    solution: Solution,
    *,
    log: Logger,
    slender: Solution | None = None,
) -> tuple[CheckLine, ...]:
    """Runs all checks; a Timoshenko solution is compared with `slender`."""
    limit: tuple[CheckLine, ...] = ()
    if solution.theory == "timoshenko":
        if slender is None:
            slender = solve_case(case, "euler-bernoulli", log=log)
        limit = check_limit(solution, slender)
    return (
        *check_residual(case, solution),
        *check_textbook(solution),
        *check_statics(case, solution),
        *limit,
        *check_bvp(case, solution, log=log),
        *check_sympy_beam(case, solution),
    )


def check_all(
    *, log: Logger
) -> tuple[tuple[Case, Solution, tuple[CheckLine, ...]], ...]:
    """Solves every case in every theory and runs every check on each."""
    pairs = all_solutions(log=log)
    slender = {c.name: s for c, s in pairs if s.theory == "euler-bernoulli"}
    return tuple(
        (
            case,
            solution,
            run_checks(case, solution, log=log, slender=slender.get(case.name)),
        )
        for case, solution in pairs
    )
