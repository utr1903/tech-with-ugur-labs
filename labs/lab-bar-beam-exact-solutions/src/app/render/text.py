"""Lecture step 3: the derivation as plain text.

One title per step, the equations pretty-printed under it. The printer's
default is adjusted in one narrow place, as the LaTeX printer's is: a
Macaulay bracket reads <x - a>, its power always written above it.
"""

from __future__ import annotations

import sympy as sp
from sympy.printing.pretty.pretty import PrettyPrinter
from sympy.printing.pretty.pretty_symbology import pretty_use_unicode
from sympy.printing.pretty.stringpict import prettyForm

from app.cases.model import Case
from app.render.display import Line
from app.render.shown import heading_of, sections
from app.solve.model import Solution

OMEGA_LINE = "  Ω = EI/(κGA L²)"

# Both ends in one style: "R_0" would print as a subscript zero but "R_L"
# cannot be subscripted, so the text writes the position in brackets.
_PLAIN_NAMES = {"R_0": "R(0)", "R_L": "R(L)", "M_0": "M(0)", "M_L": "M(L)"}


def _lab_printer() -> PrettyPrinter:
    """SymPy's unicode pretty printer, drawing a bracket in the lab's order."""
    printer = PrettyPrinter({"use_unicode": True})

    def bracket(e: sp.Expr) -> prettyForm:
        """Draws <x - a>^n: x first, then the shift, the power above."""
        x, a, n = e.args
        shift = printer._print(a)
        shift = prettyForm(*shift.parens()) if a.is_Add else shift
        inner = prettyForm(*printer._print(x).right(" - ", shift))
        drawn = prettyForm(*prettyForm(*inner.left("<")).right(">"))
        return drawn ** printer._print(n)

    # SymPy looks a print method up by name, so this one replaces its own.
    printer._print_SingularityFunction = bracket
    return printer


def _draw(expr: object) -> str:
    """Pretty-prints expr with unicode through the lab's printer."""
    previous = pretty_use_unicode(True)
    try:
        return str(_lab_printer().doprint(expr))
    finally:
        pretty_use_unicode(previous)


def _lhs(line: Line) -> sp.Expr:
    """The left-hand side, with reaction names in the text style."""
    if isinstance(line.lhs, sp.Symbol) and line.lhs.name in _PLAIN_NAMES:
        return sp.Symbol(_PLAIN_NAMES[line.lhs.name])
    return line.lhs


def pretty_line(line: Line) -> str:
    """The line pretty-printed with unicode, every row indented two spaces."""
    lhs = _lhs(line)
    if len(line.terms) == 1:
        drawn = _draw(sp.Eq(lhs, line.terms[0]))
    else:
        previous = pretty_use_unicode(True)
        try:
            printer = _lab_printer()
            pieces: list[object] = [printer._print(lhs), " = "]
            for index, term in enumerate(line.terms):
                negative = term.could_extract_minus_sign()
                if index == 0:
                    pieces.append(printer._print(term))
                else:
                    pieces.append(" - " if negative else " + ")
                    pieces.append(printer._print(-term if negative else term))
            drawn = prettyForm(*prettyForm.next(*pieces)).render(**printer._settings)
        finally:
            pretty_use_unicode(previous)
    return "\n".join(f"  {row}" for row in drawn.splitlines())


def render_text(case: Case, solution: Solution) -> tuple[str, ...]:
    """Returns the derivation as blocks of text: heading, steps, reactions."""
    blocks = [heading_of(case, solution)]
    for section in sections(case, solution):
        blocks.extend(("", section.title))
        if section.defines_omega:
            blocks.append(OMEGA_LINE)
        blocks.extend(pretty_line(line) for line in section.lines)
    return tuple(blocks)
