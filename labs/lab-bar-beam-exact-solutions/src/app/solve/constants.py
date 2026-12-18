"""Lecture step 3: one equation per boundary condition, solved for C_i.

Each condition field(at) = value becomes an equation in the integration
constants; exactly one solution must exist.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import sympy as sp

from app.errors import SolveError
from app.solve.model import Condition
from app.symbols import X


def boundary_equations(
    fields: Mapping[str, sp.Expr], conditions: Sequence[Condition]
) -> tuple[sp.Eq, ...]:
    """Writes field(at) = value for each condition, unevaluated."""
    equations = []
    for condition in conditions:
        if condition.field not in fields:
            raise SolveError(
                f"condition on {condition.field} but the theory has fields "
                f"{sorted(fields)}"
            )
        at_point = fields[condition.field].subs(X, condition.at)
        equations.append(sp.Eq(at_point, condition.value, evaluate=False))
    return tuple(equations)


def _describe(conditions: Sequence[Condition]) -> str:
    """Names the conditions the way a reader writes them: w(0) = 0."""
    return ", ".join(f"{c.field}({c.at}) = {c.value}" for c in conditions)


def solve_constants(
    fields: Mapping[str, sp.Expr],
    conditions: Sequence[Condition],
    unknowns: Sequence[sp.Symbol],
) -> dict[sp.Symbol, sp.Expr]:
    """Solves the boundary equations for the constants.

    Raises SolveError unless exactly one solution fixes every constant,
    which is what an under- or over-supported member produces.
    """
    equations = boundary_equations(fields, conditions)
    try:
        solutions = sp.solve(list(equations), list(unknowns), dict=True)
    except Exception as err:
        raise SolveError(
            f"SymPy could not solve for the constants {list(unknowns)}: {err}"
        ) from err
    if len(solutions) != 1 or set(solutions[0]) != set(unknowns):
        raise SolveError(
            f"{len(conditions)} conditions ({_describe(conditions)}) do not "
            f"fix the constants {list(unknowns)} uniquely"
        )
    solution: dict[sp.Symbol, sp.Expr] = solutions[0]
    return solution


def substituted(
    fields: Mapping[str, sp.Expr], constants: Mapping[sp.Symbol, sp.Expr]
) -> dict[str, sp.Expr]:
    """Puts the constants into every field and simplifies it.

    A field that holds a Macaulay bracket is left in bracket form,
    because simplifying would hide the jump the bracket records.
    """
    result = {}
    for name, expr in fields.items():
        filled = expr.subs(constants)
        if filled.has(sp.I):
            raise SolveError(f"the field {name} contains an imaginary unit")
        result[name] = (
            filled if filled.has(sp.SingularityFunction) else sp.simplify(filled)
        )
    return result
