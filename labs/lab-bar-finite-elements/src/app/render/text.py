"""Lecture: the weak form to exact nodes: a recorded derivation as plain terminal text.

One numbered title per step, the equations pretty-printed under it with
unicode, the note in a sentence below.
"""

from __future__ import annotations

import sympy as sp

from app.derive.model import Derivation


def _draw(item: sp.Basic) -> str:
    """SymPy's unicode pretty print of one equation, indented two spaces."""
    drawn = sp.pretty(item, use_unicode=True, wrap_line=False)
    return "\n".join(f"  {row}" for row in drawn.splitlines())


def render_text(d: Derivation) -> str:
    """The derivation as text: heading, then each step."""
    blocks = [d.title, "=" * len(d.title)]
    for number, step in enumerate(d.steps, 1):
        blocks.extend(("", f"{number}. {step.title}"))
        if step.note:
            blocks.append(f"  {step.note}")
        blocks.extend(_draw(item) for item in step.equations)
    return "\n".join(blocks) + "\n"
