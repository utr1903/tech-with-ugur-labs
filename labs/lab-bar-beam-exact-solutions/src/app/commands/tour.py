"""Shows every solution with its headline result and what the checks found.

app tour
"""

from __future__ import annotations

import argparse

import sympy as sp

from app.cases.model import Case
from app.checks.model import CheckLine
from app.checks.runner import check_all
from app.commands.render import Subparsers, heading, labelled
from app.logging_setup import Logger
from app.output import write_line
from app.render.display import Line, shown_terms, uses_omega
from app.render.shown import REACTIONS_TITLE, heading_of, sections
from app.render.text import OMEGA_LINE
from app.settings import Settings
from app.solve.model import Solution
from app.symbols import X

# Kinds whose lines each simplify to exactly 0
_EXACT = ("residual", "textbook", "statics", "limit")
_WIDTH = 12


def register(subparsers: Subparsers) -> None:
    """Adds the `tour` command to the entrypoint's parser."""
    parser = subparsers.add_parser("tour", help="Show every solution, briefly")
    parser.set_defaults(run=run)


def _equation(lhs: str, terms: tuple[sp.Expr, ...]) -> str:
    """Writes `lhs = t1 + t2 ...` on one line, bending before shear."""
    text = lhs + " = "
    for index, term in enumerate(terms):
        negative = term.could_extract_minus_sign()
        shown = sp.sstr(-term if negative else term)
        if index == 0:
            text += f"-{shown}" if negative else shown
        else:
            text += f" - {shown}" if negative else f" + {shown}"
    return text


def _results(case: Case, solution: Solution) -> list[str]:
    """The headline result and the reactions, in display form."""
    field = case.headline_field
    value = sp.simplify(solution.fields[field].subs(X, case.headline_at))
    shown = [(f"{field}({sp.sstr(case.headline_at)})", shown_terms(value))]
    for section in sections(case, solution):
        if section.title == REACTIONS_TITLE:
            shown.extend((sp.sstr(line.lhs), line.terms) for line in section.lines)
    lines = [Line(sp.Symbol(name), terms) for name, terms in shown]
    text = [_equation(name, terms) for name, terms in shown]
    return [OMEGA_LINE.strip(), *text] if uses_omega(tuple(lines)) else text


def _compact(kind: str, lines: tuple[CheckLine, ...]) -> str:
    """One computed sentence about all lines of one check kind."""
    if kind in _EXACT:
        zero = sum(line.passed for line in lines)
        return f"{zero} of {len(lines)} differences are exactly 0"
    if kind == "solve_bvp":
        worst = max(float(line.value.split()[0]) for line in lines)
        names = ", ".join(line.detail.split(",")[0] for line in lines)
        return f"largest relative difference {worst:.1e} over {names} (limit 1e-06)"
    return f"{lines[0].detail}: {lines[0].value}"


def run(_args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Prints, per solution, its results and one line per kind of check."""
    log.info("Touring.", output_dir=str(settings.output_dir))
    for case, solution, lines in check_all(log=log):
        heading(heading_of(case, solution))
        for text in _results(case, solution):
            write_line(f"  {text}")
        kinds = list(dict.fromkeys(line.check for line in lines))
        for kind in kinds:
            of_kind = tuple(line for line in lines if line.check == kind)
            labelled(kind, _compact(kind, of_kind), width=_WIDTH)
        write_line()
    write_line("Next: `make derive CASE=<name>` shows one derivation step by step,")
    write_line("`make check` prints every check, `make compare` sets the")
    write_line("theories side by side.")
