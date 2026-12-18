"""Lecture steps 2 and 3: both beams, solved the way it is done by hand.

V = -integral(q) + C_1, M = integral(V) + C_2,
phi = -integral(M / EI) + C_3, w = integral(phi + gamma) + C_4, with
gamma = 0 (Euler-Bernoulli) or gamma = V / kGA (Timoshenko). One
routine serves both; the theory only supplies gamma.
"""

from __future__ import annotations

import sympy as sp

from app.errors import SolveError
from app.logging_setup import Logger
from app.solve.constants import boundary_equations, solve_constants, substituted
from app.solve.integrate import antiderivative
from app.solve.model import Condition, Solution, Step
from app.symbols import CONSTANTS, EI, GAMMA, KGA, MF, PHI, VF, W, X

_THEORIES = ("euler-bernoulli", "timoshenko")
_FIELD_SYMBOLS = {"w": W, "phi": PHI, "M": MF, "V": VF}


def integrate_beam(load: sp.Expr, theory: str) -> dict[str, sp.Expr]:
    """Integrates the load four times, each time adding one constant."""
    c1, c2, c3, c4 = CONSTANTS
    shear = -antiderivative(load) + c1  # V = -integral(q) + C_1
    moment = antiderivative(shear) + c2  # M = integral(V) + C_2
    rotation = -antiderivative(moment / EI) + c3  # phi = -integral(M/EI) + C_3
    # gamma = V / kGA for Timoshenko, 0 for Euler-Bernoulli
    gamma = shear / KGA if theory == "timoshenko" else sp.S.Zero
    deflection = antiderivative(rotation + gamma) + c4  # w = integral(phi+gamma)+C_4
    return {"w": deflection, "phi": rotation, "M": moment, "V": shear}


def _equation(name: str, expr: sp.Expr) -> sp.Eq:
    """Writes field = expr, e.g. V(x) = C_1 - q x."""
    return sp.Eq(_FIELD_SYMBOLS[name], expr)


def solve_beam(
    *,
    case: str,
    theory: str,
    load: sp.Expr,
    conditions: tuple[Condition, ...],
    log: Logger,
) -> Solution:
    """Solves a beam of the given theory for the supports in `conditions`."""
    if theory not in _THEORIES:
        raise SolveError(f"unknown beam theory {theory!r}, expected {_THEORIES}")
    try:
        log.info("Solving the beam...", case=case, theory=theory)
        raw = integrate_beam(load, theory)
        boundary = boundary_equations(raw, conditions)
        values = solve_constants(raw, conditions, CONSTANTS)
        fields = substituted(raw, values)
        # gamma = V / kGA is a step of its own, only for Timoshenko
        strain = (
            (Step("Write the shear strain", (sp.Eq(GAMMA, VF / KGA),)),)
            if theory == "timoshenko"
            else ()
        )
        steps = (
            Step(
                "Write the equilibrium with the load", (sp.Eq(sp.diff(VF, X), -load),)
            ),
            Step("Integrate the load to the shear force", (_equation("V", raw["V"]),)),
            Step(
                "Integrate the shear force to the bending moment",
                (_equation("M", raw["M"]),),
            ),
            Step(
                "Integrate the bending moment to the rotation",
                (_equation("phi", raw["phi"]),),
            ),
            *strain,
            Step(
                "Integrate the rotation to the deflection", (_equation("w", raw["w"]),)
            ),
            Step("Write one equation per boundary condition", boundary),
            Step(
                "Solve the boundary equations for the constants",
                tuple(sp.Eq(c, v) for c, v in values.items()),
            ),
            Step(
                "Put the constants into the fields",
                tuple(_equation(k, v) for k, v in fields.items()),
            ),
        )
    except SolveError:
        log.exception("Solving the beam failed.", case=case, theory=theory)
        raise
    else:
        log.info(
            "Solving the beam succeeded.", case=case, theory=theory, steps=len(steps)
        )
        return Solution(case, theory, load, conditions, fields, steps)
