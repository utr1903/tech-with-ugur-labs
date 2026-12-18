"""Lecture step 6, the SymPy Beam check: compare with SymPy's own Beam class.

SymPy's `Beam` takes loads and deflection upward-positive, so the
distributed load enters as -q, a downward point force as -P, and its
deflection is -w. The beam is built from the case's supports and load,
not from the solution; its deflection must equal ours at 17 points.
"""

from __future__ import annotations

import sympy as sp
from sympy.physics.continuum_mechanics.beam import Beam

from app.cases.model import Case
from app.checks.bvp_systems import point_forces
from app.checks.model import CheckLine
from app.errors import CheckError
from app.solve.model import Solution
from app.symbols import EI, L, X

_POINTS = 17  # x = k L / 16 for k = 0 .. 16


def _upward(case: Case) -> list[tuple[sp.Expr, sp.Expr, int]]:
    """The applied loads as (value, position, order), upward-positive."""
    distributed, forces = point_forces(case.load)
    loads = [(-force, at, -1) for at, force in forces]
    if distributed != 0:
        if distributed.has(X):
            raise CheckError("the SymPy Beam check takes a constant load")
        loads.append((-distributed, sp.S.Zero, 0))  # -q on the whole beam
    for condition in case.conditions:
        # V(L) = P on a free end is a downward force P there
        if condition.field == "V" and condition.value != 0:
            loads.append((-condition.value, condition.at, -1))
    return loads


def _beam(case: Case) -> Beam:
    """Builds the Beam: loads, one reaction per support, its kinematic conditions."""
    beam = Beam(L, EI, 1)
    for value, at, order in _upward(case):
        beam.apply_load(value, at, order)
    reactions = []
    deflection: list[tuple[sp.Expr, sp.Expr]] = []
    slope: list[tuple[sp.Expr, sp.Expr]] = []
    for number, condition in enumerate(case.conditions):
        if condition.field not in ("w", "phi"):
            continue
        symbol = sp.Symbol(f"R_{number}")
        reactions.append(symbol)
        # a force reaction where w is held, a moment reaction where phi is
        beam.apply_load(symbol, condition.at, -1 if condition.field == "w" else -2)
        target = deflection if condition.field == "w" else slope
        target.append((condition.at, condition.value))
    beam.bc_deflection = deflection
    beam.bc_slope = slope
    beam.solve_for_reaction_loads(*reactions)
    return beam


def check_sympy_beam(case: Case, solution: Solution) -> tuple[CheckLine, ...]:
    """Compares w with -deflection() of SymPy's Beam; Euler-Bernoulli only."""
    if solution.theory != "euler-bernoulli":
        return ()
    beam = _beam(case)
    theirs = beam.deflection()
    remainders = []
    for k in range(_POINTS):
        at = k * L / (_POINTS - 1)
        # w - (-deflection) = w + deflection, simplified at the point
        remainders.append(
            sp.simplify(
                solution.fields["w"].subs(X, at) + theirs.subs(beam.variable, at)
            )
        )
    wrong = [r for r in remainders if r != 0]
    return (
        CheckLine(
            check="sympy Beam",
            detail=f"{_POINTS} points x = k L/16, difference",
            value=str(wrong[0]) if wrong else "0",
            passed=not wrong,
        ),
    )
