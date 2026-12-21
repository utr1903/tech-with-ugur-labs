"""Lecture: every derivation step: a recorded derivation as LaTeX.

One numbered title per step, each equation in its own `$$ ... $$` block.
The symbols carry unicode names in the text; here they print as LaTeX.
"""

from __future__ import annotations

import re

import sympy as sp

from app.derive.model import Derivation
from app.derive.symbols import LATEX_NAMES

_GREEK = {
    "ψ": r"\psi",
    "Ψ": r"\Psi",
    "ξ": r"\xi",
    "ω": r"\omega",
    "ℓ": r"\ell",
    "η": r"\eta",
    "σ": r"\sigma",
    "ε": r"\varepsilon",
    "γ": r"\gamma",
    "λ": r"\lambda",
    "μ": r"\mu",
    "ν": r"\nu",
    "β": r"\beta",
    "θ": r"\theta",
    "τ": r"\tau",
    "χ": r"\chi",
    "ζ": r"\zeta",
    "δ": r"\delta",
    "∂": r"\partial",
    "Δ": r"\Delta",
    "∇": r"\nabla",
}


def _greek(text: str) -> str:
    """Spells unicode letters as commands, spaced so a letter cannot follow."""

    def spell(m: re.Match[str]) -> str:
        """One letter to its command, plus a space before a letter or digit."""
        after = text[m.end() : m.end() + 1]
        command = _GREEK[m.group(0)]
        return command + (" " if after.isalnum() else "")

    return re.sub("[" + "".join(_GREEK) + "]", spell, text)


def _swap(item: sp.Basic, swaps: dict[sp.Basic, sp.Basic]) -> sp.Basic:
    """`item` with `swaps` made; an equation stays an unevaluated equation."""
    if isinstance(item, sp.Equality):
        return sp.Eq(_swap(item.lhs, swaps), _swap(item.rhs, swaps), evaluate=False)
    return item.xreplace(swaps)


def _bracketed(item: sp.Basic) -> tuple[sp.Basic, dict[sp.Basic, str]]:
    """`item` and its LaTeX names, a derivative of a product as one bracketed name.

    SymPy prints the x derivative of v sigma with no brackets, which reads
    as (dv/dx) sigma; the text printer brackets it, and so does this one.
    """
    names: dict[sp.Basic, str] = dict(LATEX_NAMES)
    swaps: dict[sp.Basic, sp.Basic] = {}
    for d in item.atoms(sp.Derivative):
        if isinstance(d.expr, sp.Mul) and len(d.variables) == 1:
            inner = sp.latex(d.expr, symbol_names=LATEX_NAMES)
            along = sp.latex(d.variables[0], symbol_names=LATEX_NAMES)
            swaps[d] = sp.Dummy()
            names[swaps[d]] = (
                rf"\frac{{\partial}}{{\partial {along}}}\left({inner}\right)"
            )
    return (_swap(item, swaps) if swaps else item), names


def _display(item: sp.Basic) -> str:
    """One display-math block."""
    shown, names = _bracketed(item)
    return f"$$ {_greek(sp.latex(shown, symbol_names=names))} $$"


def render_latex(d: Derivation) -> str:
    """The derivation as LaTeX: heading, then each step."""
    blocks = [d.title]
    for number, step in enumerate(d.steps, 1):
        blocks.extend(("", f"{number}. {step.title}"))
        if step.note:
            blocks.append(step.note)
        blocks.extend(_display(item) for item in step.equations)
    return "\n".join(blocks) + "\n"
