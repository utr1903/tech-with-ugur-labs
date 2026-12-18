"""Lecture steps 1 and 3: the bar, solved the way it is done by hand.

N = -integral(q) + C_1, then u = integral(N / EA) + C_2, then the
supports fix the constants.
"""

from __future__ import annotations

import sympy as sp

from app.errors import SolveError
from app.logging_setup import Logger
from app.solve.constants import boundary_equations, solve_constants, substituted
from app.solve.integrate import antiderivative
from app.solve.model import Condition, Solution, Step
from app.symbols import CONSTANTS, NF, U, X

_FIELD_SYMBOLS = {"u": U, "N": NF}


def solve_bar(
    *,
    case: str,
    load: sp.Expr,
    stiffness: sp.Expr,
    conditions: tuple[Condition, ...],
    log: Logger,
) -> Solution:
    """Solves (EA u')' + q = 0 for the supports in `conditions`."""
    constants = CONSTANTS[:2]
    try:
        log.info("Solving the bar...", case=case, conditions=len(conditions))
        # N = -integral(q) + C_1
        normal = -antiderivative(load) + constants[0]
        # u = integral(N / EA) + C_2
        displacement = antiderivative(normal / stiffness) + constants[1]
        raw = {"u": displacement, "N": normal}
        boundary = boundary_equations(raw, conditions)
        values = solve_constants(raw, conditions, constants)
        fields = substituted(raw, values)
        steps = (
            Step(
                "Write the equilibrium with the load", (sp.Eq(sp.diff(NF, X), -load),)
            ),
            Step("Integrate the load to the normal force", (sp.Eq(NF, normal),)),
            Step(
                "Integrate the normal force to the displacement",
                (sp.Eq(U, displacement),),
            ),
            Step("Write one equation per boundary condition", boundary),
            Step(
                "Solve the boundary equations for the constants",
                tuple(sp.Eq(c, v) for c, v in values.items()),
            ),
            Step(
                "Put the constants into the fields",
                tuple(sp.Eq(_FIELD_SYMBOLS[k], v) for k, v in fields.items()),
            ),
        )
    except SolveError:
        log.exception("Solving the bar failed.", case=case)
        raise
    else:
        log.info("Solving the bar succeeded.", case=case, steps=len(steps))
        return Solution(case, "bar", load, conditions, fields, steps)
