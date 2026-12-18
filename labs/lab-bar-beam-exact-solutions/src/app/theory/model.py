"""Lecture step 1: a theory is relations plus the equations they imply.

Holds the containers every theory is built from, the substitution
helpers that derive a governing equation from the relations, and the
residual check that every later solution has to pass.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import sympy as sp

from app.errors import TheoryError


@dataclass(frozen=True)
class Relation:
    """One numbered equation of a theory, tagged with what it expresses."""

    kind: str  # "equilibrium" | "kinematics" | "material law" | "section force"
    number: str  # README equation number, e.g. "(1)"
    equation: sp.Eq


@dataclass(frozen=True)
class Theory:
    """A member theory: its unknown fields, relations and governing equations."""

    name: str  # "bar" | "euler-bernoulli" | "timoshenko"
    unknowns: tuple[sp.Expr, ...]  # (U,) | (W,) | (W, PHI)
    relations: tuple[Relation, ...]
    governing: tuple[sp.Eq, ...]  # in the unknowns only


def eliminate(equation: sp.Eq, field: sp.Expr, expression: sp.Expr) -> sp.Eq:
    """Replaces the field in the equation by the expression and differentiates."""
    # e.g. N -> EA u' turns N' + q = 0 into (EA u')' + q = 0
    return sp.Eq(
        equation.lhs.subs(field, expression).doit(),
        equation.rhs.subs(field, expression).doit(),
    )


def as_zero(equation: sp.Eq) -> sp.Eq:
    """Moves everything to the left so the equation reads `expression = 0`."""
    return sp.Eq(equation.lhs - equation.rhs, 0)


def scaled(equation: sp.Eq, factor: sp.Expr) -> sp.Eq:
    """Multiplies both sides by a factor, e.g. -1 to fix the sign convention."""
    return sp.Eq(factor * equation.lhs, factor * equation.rhs)


def residuals(theory: Theory, fields: Mapping[str, sp.Expr]) -> tuple[sp.Expr, ...]:
    """Substitutes candidate fields into each governing equation.

    The keys are "u", "w" and "phi"; each residual is `lhs - rhs`
    simplified, so a true solution gives exactly 0. A missing field raises
    TheoryError.
    """
    result = []
    for equation in theory.governing:
        expression = equation.lhs - equation.rhs
        for unknown in theory.unknowns:
            name = str(unknown.func)
            if name not in fields:
                raise TheoryError(
                    f"{theory.name} needs the field {name!r}; given: {sorted(fields)}"
                )
            expression = expression.subs(unknown, fields[name]).doit()
        result.append(sp.simplify(expression))
    return tuple(result)
