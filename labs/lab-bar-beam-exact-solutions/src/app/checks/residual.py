"""Lecture step 6, check 1: put the solution back into the equations.

The governing equations come from the theory module, not from the
solver, so the solver's own steps cannot make this check pass by
construction. Each governing equation and each boundary condition must
simplify to exactly 0.
"""

from __future__ import annotations

import sympy as sp

from app.cases.model import Case
from app.checks.model import CheckLine, exact_line
from app.solve.model import Solution
from app.symbols import X
from app.theory import bar, euler_bernoulli, timoshenko
from app.theory.model import Theory, residuals

# How each governing equation reads in the README, `lhs - rhs`
_LABELS = {
    "bar": ("(EA u')' + q",),
    "euler-bernoulli": ("(EI w'')'' - q",),
    "timoshenko": ("(κGA (w' - φ))' + q", "(EI φ')' + κGA (w' - φ)"),
}


def _theory_of(case: Case, solution: Solution) -> Theory:
    """Builds the theory of the solution from the case's load and stiffness."""
    if solution.theory == "bar":
        return bar.theory(case.stiffness, case.load)
    if solution.theory == "euler-bernoulli":
        return euler_bernoulli.theory(case.load)
    return timoshenko.theory(case.load)


def _condition_label(field: str, at: sp.Expr, value: sp.Expr) -> str:
    """Reads a condition as `field(at) - value`, or `field(at)` for zero."""
    base = f"{field}({at})"
    return base if value == 0 else f"{base} - {value}"


def check_residual(case: Case, solution: Solution) -> tuple[CheckLine, ...]:
    """One line per governing equation and one per boundary condition."""
    theory = _theory_of(case, solution)
    lines = [
        exact_line("residual", label, remainder)
        for label, remainder in zip(
            _LABELS[solution.theory],
            residuals(theory, solution.fields),
            strict=True,
        )
    ]
    for condition in solution.conditions:
        # field(at) - value must vanish
        expression = solution.fields[condition.field].subs(X, condition.at)
        label = _condition_label(condition.field, condition.at, condition.value)
        lines.append(exact_line("residual", label, expression - condition.value))
    return tuple(lines)
