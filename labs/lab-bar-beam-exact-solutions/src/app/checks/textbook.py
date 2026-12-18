"""Lecture step 6, check 2: compare with the handbook.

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
from app.symbols import X


def _unreached(bracket: sp.SingularityFunction) -> bool:
    """True when the bracket's argument x - a is provably negative."""
    return bool(sp.simplify(bracket.args[0] - bracket.args[1]).is_negative)


def _difference(entry: Entry, solution: Solution) -> sp.Expr:
    """The solver's field minus the handbook, as a function of x or of t."""
    field = solution.fields[entry.field]
    if entry.at is not None:
        return field.subs(X, entry.at) - entry.formula
    difference = field - entry.formula
    if entry.valid_until is None:
        return difference
    # x = valid_until t / (1 + t) covers 0 <= x < valid_until with t > 0,
    # so every Macaulay bracket on that stretch is provably before its load
    t = sp.Dummy("t", positive=True)
    inside = difference.subs(X, entry.valid_until * t / (1 + t))
    zeroed = {
        b: sp.S.Zero
        for b in inside.atoms(sp.SingularityFunction)
        if _unreached(b)  # <x - a>^n = 0 for x < a
    }
    return inside.subs(zeroed)


def check_textbook(solution: Solution) -> tuple[CheckLine, ...]:
    """One line per handbook entry of this solution."""
    key = (solution.case, solution.theory)
    if key not in HANDBOOK:
        raise CheckError(f"the handbook has no entry for {key}")
    return tuple(
        exact_line(
            "textbook",
            f"{entry.quantity} - handbook"
            + (f" (0 ≤ x ≤ {entry.valid_until})" if entry.valid_until else ""),
            _difference(entry, solution),
        )
        for entry in HANDBOOK[key]
    )
