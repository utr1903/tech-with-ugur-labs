"""Lecture step 6, the limit check: a stiff shear spring gives back Euler-Bernoulli.

As the shear stiffness kappa G A grows, the shear strain V / kappa G A
shrinks to zero, so each Timoshenko field must tend to the field of the
same case in Euler-Bernoulli theory.
"""

from __future__ import annotations

import sympy as sp

from app.checks.model import CheckLine, exact_line
from app.solve.model import Solution
from app.symbols import KGA

_FIELDS = ("w", "phi", "M", "V")
_SYMBOL = {"phi": "φ"}  # how a field is written in the detail text


def _limit(expression: sp.Expr) -> sp.Expr:
    """The limit of the expression as kGA tends to infinity."""
    # Macaulay brackets do not depend on kGA; hold each out of the limit as
    # a plain symbol, which sp.limit handles, and put it back afterwards.
    brackets = sorted(expression.atoms(sp.SingularityFunction), key=sp.default_sort_key)
    stand_ins = [sp.Dummy(f"s{i}") for i in range(len(brackets))]
    held = expression.subs(dict(zip(brackets, stand_ins, strict=True)))
    limit: sp.Expr = sp.limit(held, KGA, sp.oo)
    return limit.subs(dict(zip(stand_ins, brackets, strict=True)))


def check_limit(solution: Solution, slender: Solution) -> tuple[CheckLine, ...]:
    """Limit of each Timoshenko field minus the Euler-Bernoulli field."""
    if solution.theory != "timoshenko":
        return ()
    lines = []
    for name in _FIELDS:
        label = _SYMBOL.get(name, name)
        remainder = _limit(solution.fields[name]) - slender.fields[name]
        lines.append(exact_line("limit", f"lim κGA→∞ {label} - {label}_EB", remainder))
    return tuple(lines)
