"""Lecture step 3: the derivation as LaTeX.

One title per step, each equation in its own `$$ ... $$` block. The
printer's defaults are adjusted in three narrow places: the rotation is
\\varphi, a Macaulay bracket reads <x - a>, and kGA to a power is
parenthesised.
"""

from __future__ import annotations

import re

import sympy as sp

from app.cases.model import Case
from app.render.display import Line
from app.render.shown import heading_of, sections
from app.solve.model import Solution
from app.symbols import EI, KGA, LATEX_NAMES, OMEGA, L

_DEFINITION = sp.Eq(OMEGA, EI / (KGA * L**2))
_OMEGA_BLOCK = f"$$ {sp.latex(_DEFINITION, symbol_names=LATEX_NAMES)} $$"


def _bracket_symbols(expr: sp.Expr, names: dict[sp.Symbol, str]) -> sp.Expr:
    """Swaps each bracket <x - a>^n for a symbol that prints as it should."""

    def swap(x: sp.Expr, a: sp.Expr, n: sp.Expr) -> sp.Expr:
        """Builds the symbol for one bracket and records how it prints."""
        shift = sp.latex(a, symbol_names=LATEX_NAMES)
        shift = f"({shift})" if a.is_Add else shift
        text = rf"\left\langle {sp.latex(x)} - {shift}\right\rangle^{{{n}}}"
        symbol = sp.Symbol(f"bracket {text}")
        names[symbol] = text
        return symbol

    swapped: sp.Expr = expr.replace(sp.SingularityFunction, swap)
    return swapped


def _latex(expr: sp.Expr) -> str:
    """LaTeX of expr in the lab's notation."""
    names = dict(LATEX_NAMES)
    swapped = _bracket_symbols(expr, names)
    text: str = sp.latex(swapped, symbol_names=names)
    text = re.sub(r"\\phi(?![a-z])", r"\\varphi", text)
    return re.sub(r"\\kappa GA\^", r"(\\kappa GA)^", text)


def _display(line: Line) -> str:
    """One display-math block; the terms keep their displayed order."""
    parts = [_latex(line.lhs), "="]
    for index, term in enumerate(line.terms):
        negative = index > 0 and term.could_extract_minus_sign()
        if index > 0:
            parts.append("-" if negative else "+")
        parts.append(_latex(-term if negative else term))
    return f"$$ {' '.join(parts)} $$"


def render_latex(case: Case, solution: Solution) -> tuple[str, ...]:
    """Returns the derivation as LaTeX lines: heading, steps, reactions."""
    blocks = [heading_of(case, solution)]
    for section in sections(case, solution):
        blocks.extend(("", section.title))
        if section.defines_omega:
            blocks.append(_OMEGA_BLOCK)
        blocks.extend(_display(line) for line in section.lines)
    return tuple(blocks)
