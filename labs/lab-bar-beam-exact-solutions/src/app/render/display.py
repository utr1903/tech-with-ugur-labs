"""Lecture step 5: the handbook display form of a result.

A Timoshenko deflection reads bending term plus shear term
(P x^2 (3L - x) / 6EI + P x / kGA); the propped beam, where the two
cannot be split, is written with Omega = EI / (kappa G A L^2). A result
with Macaulay brackets is expanded into single-level terms. Only the
display changes, never the value: `value_of(line)` is the sum of the
terms and equals the solver's field.
"""

from __future__ import annotations

from dataclasses import dataclass

import sympy as sp

from app.render.tidy import tidy
from app.symbols import EI, KGA, OMEGA, L, X


@dataclass(frozen=True)
class Line:
    """One displayed equation: lhs = terms[0] + terms[1] + ... in that order."""

    lhs: sp.Expr
    terms: tuple[sp.Expr, ...]


def value_of(line: Line) -> sp.Expr:
    """The right-hand side as one expression, for checks."""
    return sp.Add(*line.terms)


def plain_line(equation: sp.Eq) -> Line:
    """A line that shows the equation exactly as recorded."""
    return Line(equation.lhs, (equation.rhs,))


def _bracket_order(term: sp.Expr) -> tuple[int, int]:
    """Sort key: polynomial terms by power of x, then bracket terms by exponent."""
    brackets = sorted(term.atoms(sp.SingularityFunction), key=sp.default_sort_key)
    if brackets:
        return (1, int(brackets[0].args[2]))
    return (0, int(sp.degree(term, X)))


def _handbook_terms(expr: sp.Expr) -> tuple[sp.Expr, ...]:
    """Tidy form of expr; with brackets, one tidy term per summand."""
    if not expr.has(sp.SingularityFunction):
        return (tidy(expr),)
    terms = sorted(sp.Add.make_args(sp.expand(expr)), key=_bracket_order)
    return tuple(tidy(t) for t in terms)


def _bending_and_shear(expr: sp.Expr) -> tuple[sp.Expr, sp.Expr] | None:
    """Splits expr into a/EI + b/kGA with a and b free of both, or None."""
    terms = sp.Add.make_args(sp.expand(expr))
    bending = sp.Add(*(t for t in terms if not t.has(KGA)))
    shear = sp.Add(*(t for t in terms if t.has(KGA)))
    if sp.expand(bending * EI).has(EI, KGA) or sp.expand(shear * KGA).has(EI, KGA):
        return None
    return bending, shear


def shown_terms(expr: sp.Expr) -> tuple[sp.Expr, ...]:
    """The terms a result is displayed as, bending before shear."""
    if not expr.has(KGA):
        return _handbook_terms(expr)
    split = _bending_and_shear(expr)
    if split is None:
        # kGA = EI / (Omega L^2), so the result reads in Omega
        return _handbook_terms(sp.simplify(expr.subs(KGA, EI / (OMEGA * L**2))))
    bending, shear = split
    return (*_handbook_terms(bending), *_handbook_terms(shear))


def handbook_line(equation: sp.Eq) -> Line:
    """The equation with its right-hand side in display form."""
    return Line(equation.lhs, shown_terms(equation.rhs))


def uses_omega(lines: tuple[Line, ...]) -> bool:
    """True when any line is written in Omega."""
    return any(t.has(OMEGA) for line in lines for t in line.terms)
