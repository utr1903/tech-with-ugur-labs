"""Lecture step 5: what a derivation shows, whatever the output format.

Text and LaTeX print the same things in the same order: the recorded
steps, then the reactions. This module decides which equations those
are, so the two formats cannot drift apart.
"""

from __future__ import annotations

import sympy as sp

from app.cases.model import Case
from app.cases.reactions import reactions
from app.render.tidy import tidy
from app.solve.model import Solution

REACTIONS_TITLE = "Reactions"


def heading_of(case: Case, solution: Solution) -> str:
    """The first line: the case title and the theory it is solved in."""
    return f"{case.title} ({solution.theory})"


def tidied(equation: sp.Eq) -> sp.Eq:
    """The equation with its right-hand side in handbook form."""
    return sp.Eq(equation.lhs, tidy(equation.rhs))


def step_blocks(solution: Solution) -> tuple[tuple[str, tuple[sp.Eq, ...]], ...]:
    """Title and equations of each step; the last step (the fields) is tidied."""
    last = len(solution.steps) - 1
    return tuple(
        (step.title, tuple(tidied(e) if i == last else e for e in step.equations))
        for i, step in enumerate(solution.steps)
    )


def reaction_equations(case: Case, solution: Solution) -> tuple[sp.Eq, ...]:
    """One equation `R = value` per reaction, in handbook form."""
    return tuple(
        sp.Eq(sp.Symbol(r.name), tidy(r.value)) for r in reactions(case, solution)
    )
