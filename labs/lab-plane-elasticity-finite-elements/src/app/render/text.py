"""Lecture: every derivation step: a recorded derivation as plain terminal text.

One numbered title per step, its note wrapped to the terminal above the
equations, then the equations pretty-printed with unicode.
"""

from __future__ import annotations

import textwrap

import sympy as sp

from app.derive.model import Derivation

# Notes wrap at this many columns, so a sentence fits an ordinary terminal.
NOTE_WIDTH = 100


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
            blocks.append(
                textwrap.fill(
                    step.note,
                    NOTE_WIDTH,
                    initial_indent="  ",
                    subsequent_indent="  ",
                    break_long_words=False,
                    break_on_hyphens=False,
                )
            )
        blocks.extend(_draw(item) for item in step.equations)
    return "\n".join(blocks) + "\n"
