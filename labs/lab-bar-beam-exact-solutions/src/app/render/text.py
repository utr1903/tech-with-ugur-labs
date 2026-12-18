"""Lecture step 5: the derivation as plain text.

One title per step, the equations pretty-printed under it.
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


def _indented(equation: sp.Eq) -> str:
    """The equation pretty-printed, every line indented two spaces."""
    drawn = sp.pretty(equation, use_unicode=True)
    return "\n".join(f"  {line}" for line in drawn.splitlines())


def render_text(case: Case, solution: Solution) -> tuple[str, ...]:
    """Returns the derivation as blocks of text: heading, steps, reactions."""
    blocks = [heading_of(case, solution)]
    for title, equations in step_blocks(solution):
        blocks.append("")
        blocks.append(title)
        blocks.extend(_indented(e) for e in equations)
    blocks.append("")
    blocks.append(REACTIONS_TITLE)
    blocks.extend(_indented(e) for e in reaction_equations(case, solution))
    return tuple(blocks)
