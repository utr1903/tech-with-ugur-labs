"""Lecture steps 1 and 2: support reactions and the totals of the applied load.

A reaction is the force (or moment) the support puts on the structure,
positive against the positive load direction. It exists only at an end
where the matching kinematic quantity is prescribed.
"""

from __future__ import annotations

from dataclasses import dataclass

import sympy as sp

from app.cases.model import Case
from app.solve.model import Solution
from app.symbols import L, X


@dataclass(frozen=True)
class Reaction:
    """One support reaction."""

    name: str  # "R_0" | "R_L" | "M_0" | "M_L"
    value: sp.Expr


def _prescribed(solution: Solution, field: str, at: sp.Expr) -> bool:
    """True when a boundary condition fixes `field` at `at`."""
    return any(c.field == field and c.at == at for c in solution.conditions)


def reactions(case: Case, solution: Solution) -> tuple[Reaction, ...]:
    """Reads the reactions off the solved fields."""
    force = "N" if case.structure == "bar" else "V"
    kinematic = "u" if case.structure == "bar" else "w"
    found: list[Reaction] = []
    # R_0 = N(0) or V(0); R_L = -N(L) or -V(L)
    if _prescribed(solution, kinematic, sp.S.Zero):
        found.append(Reaction("R_0", solution.fields[force].subs(X, 0)))
    if _prescribed(solution, kinematic, L):
        found.append(Reaction("R_L", -solution.fields[force].subs(X, L)))
    # clamping moments M_0 = M(0), M_L = M(L), as they are
    if case.structure == "beam":
        for label, at in (("M_0", sp.S.Zero), ("M_L", L)):
            if _prescribed(solution, "phi", at):
                found.append(Reaction(label, solution.fields["M"].subs(X, at)))
    return tuple(Reaction(r.name, sp.simplify(r.value)) for r in found)


def applied_force(case: Case) -> sp.Expr:
    """The load integrated over the length: integral of q from 0 to L."""
    total: sp.Expr = sp.simplify(sp.integrate(case.load, (X, 0, L)))
    return total


def applied_moment(case: Case) -> sp.Expr:
    """The load's moment about x = 0: integral of x q from 0 to L."""
    # SymPy integrates x * <x - a>^-1 only once it is written as a delta.
    weighted = X * case.load.rewrite(sp.DiracDelta)
    total: sp.Expr = sp.simplify(sp.integrate(weighted, (X, 0, L)))
    return total
