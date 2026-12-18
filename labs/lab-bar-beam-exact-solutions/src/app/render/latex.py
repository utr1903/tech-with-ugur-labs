"""Lecture step 5: the derivation as LaTeX.

One title per step, each equation in its own `$$ ... $$` block.
"""

from __future__ import annotations

import sympy as sp

from app.cases.model import Case
from app.render.shown import (
    REACTIONS_TITLE,
    heading_of,
    reaction_equations,
    step_blocks,
)
from app.solve.model import Solution
from app.symbols import LATEX_NAMES


def _display(equation: sp.Eq) -> str:
    """The equation as one display-math block."""
    return f"$$ {sp.latex(equation, symbol_names=LATEX_NAMES)} $$"


def render_latex(case: Case, solution: Solution) -> tuple[str, ...]:
    """Returns the derivation as LaTeX lines: heading, steps, reactions."""
    blocks = [heading_of(case, solution)]
    for title, equations in step_blocks(solution):
        blocks.append("")
        blocks.append(title)
        blocks.extend(_display(e) for e in equations)
    blocks.append("")
    blocks.append(REACTIONS_TITLE)
    blocks.extend(_display(e) for e in reaction_equations(case, solution))
    return tuple(blocks)
