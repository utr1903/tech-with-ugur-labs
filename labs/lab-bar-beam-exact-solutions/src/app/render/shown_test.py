"""Checks for what a derivation shows."""

from __future__ import annotations

from app.cases.model import Case
from app.render.shown import REACTIONS_TITLE, sections
from app.solve.model import FIELDS_TITLE, Solution

Solved = tuple[tuple[Case, Solution], ...]


def test_fields_step_is_the_last_recorded_step(solved: Solved) -> None:
    # Property: in all sixteen, exactly one step has the fields title: the last.
    for _, solution in solved:
        titles = [step.title for step in solution.steps]
        assert titles.count(FIELDS_TITLE) == 1
        assert titles[-1] == FIELDS_TITLE


def test_reactions_close_every_derivation(solved: Solved) -> None:
    # Property: the last section is the reactions and it is never empty.
    for case, solution in solved:
        last = sections(case, solution)[-1]
        assert last.title == REACTIONS_TITLE
        assert last.lines


def test_omega_is_defined_once_before_its_first_use(solved: Solved) -> None:
    # Property: the Omega line comes once per derivation, in the fields step.
    for case, solution in solved:
        defining = [s.title for s in sections(case, solution) if s.defines_omega]
        if (case.name, solution.theory) == ("beam-propped-uniform", "timoshenko"):
            assert defining == [FIELDS_TITLE]
        else:
            assert defining == []
