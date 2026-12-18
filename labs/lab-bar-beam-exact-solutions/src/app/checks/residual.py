"""Lecture step 6, the residual check: put the solution back into the equations.

The governing equations come from the theory module, not from the
solver, so the solver's own steps cannot make this check pass by
construction. Each governing equation, each relation that ties N, V, M
or phi to the displacements, and each boundary condition of the case
must simplify to exactly 0.
"""

from __future__ import annotations

import sympy as sp

from app.cases.model import Case
from app.checks.model import CheckLine, exact_line
from app.solve.model import Solution
from app.symbols import EPS, MF, NF, PHI, SIG, VF, U, W, X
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


# How each section-force relation reads as `lhs - rhs`, by README number
_RELATION_LABELS = {
    "(1)": "N' + q",
    "(4)": "N - EA u'",
    "(5)": "V' + q",
    "(6)": "M' - V",
    "(8)": "M + EI w''",
    "(10)": "M + EI φ'",
    "(11)": "V - κGA (w' - φ)",
}

# The names a solution's fields have, and the functions they stand for
_FUNCTIONS = {"u": U, "N": NF, "w": W, "phi": PHI, "M": MF, "V": VF}


def _relation_lines(theory: Theory, solution: Solution) -> list[CheckLine]:
    """Ties every field of the solution to the others through the relations."""
    lines = []
    for relation in theory.relations:
        # (2), (3) and (7) hold pointwise in the section, not for the fields
        if relation.equation.has(EPS, SIG):
            continue
        expression = relation.equation.lhs - relation.equation.rhs
        for name, function in _FUNCTIONS.items():
            if name in solution.fields:
                expression = expression.subs(function, solution.fields[name])
        label = f"{_RELATION_LABELS[relation.number]} {relation.number}"
        lines.append(exact_line("residual", label, expression.doit()))
    if solution.theory == "euler-bernoulli":
        # Euler-Bernoulli defines the rotation as the slope: phi = w'
        slope = solution.fields["phi"] - sp.diff(solution.fields["w"], X)
        lines.append(exact_line("residual", "φ - w'", slope))
    return lines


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
    lines.extend(_relation_lines(theory, solution))
    for condition in case.conditions:
        # field(at) - value must vanish
        expression = solution.fields[condition.field].subs(X, condition.at)
        label = _condition_label(condition.field, condition.at, condition.value)
        lines.append(exact_line("residual", label, expression - condition.value))
    return tuple(lines)
