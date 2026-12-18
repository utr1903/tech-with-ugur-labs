"""Lecture step 6, check 4b: a stiff shear spring gives back Euler-Bernoulli.

As kappa G A grows, the shear strain V / kappa G A vanishes and the
Timoshenko fields must tend to the Euler-Bernoulli ones.
"""

from __future__ import annotations

import sympy as sp

from app.checks.model import CheckLine, exact_line
from app.solve.model import Solution
from app.symbols import KGA

_FIELDS = (("w", "w"), ("phi", "φ"), ("M", "M"), ("V", "V"))


def _limit(expression: sp.Expr) -> sp.Expr:
    """The limit of kGA to infinity; Macaulay brackets do not depend on kGA."""
    # A bracket is held out of the limit as a plain symbol and put back.
    brackets = sorted(expression.atoms(sp.SingularityFunction), key=sp.default_sort_key)
    stand_ins = [sp.Dummy(f"s{i}") for i in range(len(brackets))]
    held = expression.subs(dict(zip(brackets, stand_ins, strict=True)))
    limit: sp.Expr = sp.limit(held, KGA, sp.oo)
    return limit.subs(dict(zip(stand_ins, brackets, strict=True)))


def check_limit(solution: Solution, slender: Solution) -> tuple[CheckLine, ...]:
    """Limit of each Timoshenko field minus the Euler-Bernoulli field."""
    if solution.theory != "timoshenko":
        return ()
    return tuple(
        exact_line(
            "limit",
            f"lim κGA→∞ {label} - {label}_EB",
            _limit(solution.fields[name]) - slender.fields[name],
        )
        for name, label in _FIELDS
    )
