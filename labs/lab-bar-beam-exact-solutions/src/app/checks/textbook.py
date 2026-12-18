"""Lecture step 6, the textbook check: compare with the handbook.

Each handbook entry is subtracted from the solver's field; the
difference must simplify to exactly 0. A curve that only holds up to a
point (the midspan load) is compared on that part of the member.
"""

from __future__ import annotations

import sympy as sp

from app.checks.handbook import HANDBOOK, Entry
from app.checks.model import CheckLine, exact_line
from app.errors import CheckError
from app.solve.model import Solution
from app.symbols import L, X


def _start(entry: Entry) -> sp.Expr:
    """Where the curve starts to hold: valid_from, or 0."""
    return sp.S.Zero if entry.valid_from is None else entry.valid_from


def _end(entry: Entry) -> sp.Expr:
    """Where the curve stops holding: valid_until, or L."""
    return L if entry.valid_until is None else entry.valid_until


def _evaluated(bracket: sp.SingularityFunction) -> sp.Expr | None:
    """The bracket's value when x - a has a provable sign, else None."""
    gap = sp.simplify(bracket.args[0] - bracket.args[1])
    n = bracket.args[2]
    if gap.is_negative or (gap.is_positive and n < 0):
        return sp.S.Zero  # <x - a>^n is 0 before a, and for n < 0 after it
    if gap.is_positive:
        return gap**n  # <x - a>^n = (x - a)^n after a
    return None


def _difference(entry: Entry, solution: Solution) -> sp.Expr:
    """The solver's field minus the handbook, as a function of x or of t."""
    field = solution.fields[entry.field]
    if entry.at is not None:
        return field.subs(X, entry.at) - entry.formula
    difference = field - entry.formula
    if entry.valid_until is None and entry.valid_from is None:
        return difference
    # x = a + (b - a) t / (1 + t) covers a <= x < b with t > 0, so every
    # Macaulay bracket on that stretch is provably before or after its load
    start = _start(entry)
    end = _end(entry)
    t = sp.Dummy("t", positive=True)
    inside = difference.subs(X, start + (end - start) * t / (1 + t))
    values = {b: _evaluated(b) for b in inside.atoms(sp.SingularityFunction)}
    return inside.subs({b: v for b, v in values.items() if v is not None})


def check_textbook(solution: Solution) -> tuple[CheckLine, ...]:
    """One line per handbook entry of this solution."""
    key = (solution.case, solution.theory)
    if key not in HANDBOOK:
        raise CheckError(f"the handbook has no entry for {key}")
    return tuple(
        exact_line(
            "textbook",
            f"{entry.quantity} - handbook"
            + (
                f" ({_start(entry)} ≤ x ≤ {_end(entry)})"
                if entry.at is None and (entry.valid_from or entry.valid_until)
                else ""
            ),
            _difference(entry, solution),
        )
        for entry in HANDBOOK[key]
    )
