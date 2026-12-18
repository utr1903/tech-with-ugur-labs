"""Lecture step 3: what a derivation shows, whatever the output format.

Text and LaTeX print the same things in the same order: the recorded
steps, then the reactions. This module decides which lines those are,
so the two formats cannot drift apart.
"""

from __future__ import annotations

from dataclasses import dataclass

import sympy as sp

from app.cases.model import Case
from app.cases.reactions import reactions
from app.render.display import Line, handbook_line, plain_line, uses_omega
from app.solve.model import Solution

REACTIONS_TITLE = "Reactions"
# The solvers title their last step this way; shown_test pins it.
FIELDS_TITLE = "Put the constants into the fields"


@dataclass(frozen=True)
class Section:
    """A titled group of lines; `defines_omega` puts the Omega line first."""

    title: str
    lines: tuple[Line, ...]
    defines_omega: bool


def heading_of(case: Case, solution: Solution) -> str:
    """The first line: the case title and the theory it is solved in."""
    return f"{case.title} ({solution.theory})"


def sections(case: Case, solution: Solution) -> tuple[Section, ...]:
    """The steps in order, the fields in display form, then the reactions."""
    built: list[Section] = []
    omega_defined = False
    for step in solution.steps:
        shown = handbook_line if step.title == FIELDS_TITLE else plain_line
        lines = tuple(shown(e) for e in step.equations)
        needs = uses_omega(lines) and not omega_defined
        omega_defined = omega_defined or needs
        built.append(Section(step.title, lines, needs))
    lines = tuple(
        handbook_line(sp.Eq(sp.Symbol(r.name), r.value))
        for r in reactions(case, solution)
    )
    needs = uses_omega(lines) and not omega_defined
    built.append(Section(REACTIONS_TITLE, lines, needs))
    return tuple(built)
