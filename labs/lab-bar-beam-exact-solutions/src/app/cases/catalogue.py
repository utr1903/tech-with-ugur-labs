"""Lecture steps 1 and 2: the ten load cases in one place, and how to solve them.

Every later step (checks, answer key, figures) walks `CASES`; none of
them keeps a list of its own.
"""

from __future__ import annotations

from app.cases.bars import BAR_CASES
from app.cases.beams import BEAM_CASES
from app.cases.model import Case
from app.errors import CaseError
from app.logging_setup import Logger
from app.solve.bar_solver import solve_bar
from app.solve.beam_solver import solve_beam
from app.solve.model import Solution

CASES: tuple[Case, ...] = (*BAR_CASES, *BEAM_CASES)
BEAM_THEORIES = ("euler-bernoulli", "timoshenko")


def case_named(name: str) -> Case:
    """Returns the case called `name`; the error lists the valid names."""
    for case in CASES:
        if case.name == name:
            return case
    valid = ", ".join(c.name for c in CASES)
    raise CaseError(f"unknown case {name!r}; valid cases: {valid}")


def theories_of(case: Case) -> tuple[str, ...]:
    """The theories a case is solved in: ("bar",) or both beam theories."""
    return ("bar",) if case.structure == "bar" else BEAM_THEORIES


def solve_case(case: Case, theory: str, *, log: Logger) -> Solution:
    """Solves one case in one theory, by direct integration."""
    valid = theories_of(case)
    if theory not in valid:
        raise CaseError(
            f"case {case.name!r} has no theory {theory!r}; "
            f"valid theories: {', '.join(valid)}"
        )
    if case.structure == "bar":
        return solve_bar(
            case=case.name,
            load=case.load,
            stiffness=case.stiffness,
            conditions=case.conditions,
            log=log,
        )
    return solve_beam(
        case=case.name,
        theory=theory,
        load=case.load,
        conditions=case.conditions,
        log=log,
    )


def all_solutions(*, log: Logger) -> tuple[tuple[Case, Solution], ...]:
    """Solves every case in every theory: 16 pairs, in catalogue order."""
    return tuple(
        (case, solve_case(case, theory, log=log))
        for case in CASES
        for theory in theories_of(case)
    )
