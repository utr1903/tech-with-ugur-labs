"""Lecture step 6, the solve_bvp check: the equations a boundary-value solver gets.

The system is built from the case alone (its load, stiffness and
boundary conditions), never from the solution, so agreement with the
solution means something. Every span is mapped to s in [0, 1]; a point
force splits the beam into two spans joined by continuity of w, phi and
M and the jump V(right) = V(left) - P.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
import sympy as sp

from app.cases.model import Case
from app.errors import CheckError
from app.reference.section import Section, numbers
from app.symbols import KGA, L, X

type Vec = npt.NDArray[np.float64]

# How far inside a span the exact solution is read, so a one-sided value
# of V at the point force is the value of the span itself.
_INSET = 1e-12

_BAR_FIELDS = ("u", "N")
_BEAM_FIELDS = ("w", "phi", "M", "V")


@dataclass(frozen=True)
class System:
    """The right-hand side and boundary function for `solve_bvp`."""

    fields: tuple[str, ...]  # state names of one span, in state order
    spans: tuple[tuple[float, float], ...]  # x-interval of each span
    fun: Callable[[Vec, Vec], Vec]  # y'(s) = fun(s, y)
    bc: Callable[[Vec, Vec], Vec]  # rows that vanish when y holds


def span_grid(count: int) -> Vec:
    """`count` points of s in [0, 1], pulled a hair inside the ends."""
    grid: Vec = np.linspace(_INSET, 1 - _INSET, count)
    return grid


def numeric(expr: sp.Expr, values: dict[sp.Symbol, float]) -> Callable[[Vec], Vec]:
    """Lambdifies `expr(x)` with the symbols set to numbers, as an array function."""
    # Macaulay brackets become Piecewise so NumPy can evaluate them
    function = sp.lambdify(X, expr.subs(values).rewrite(sp.Piecewise), "numpy")

    def evaluate(x: Vec) -> Vec:
        """Evaluates on the grid; a constant broadcasts to the grid's shape."""
        result: Vec = np.asarray(function(x), dtype=float) + np.zeros_like(x)
        return result

    return evaluate


def point_forces(load: sp.Expr) -> tuple[sp.Expr, list[tuple[sp.Expr, sp.Expr]]]:
    """Splits a load into its distributed part and (position, force) pairs."""
    distributed: list[sp.Expr] = []
    forces: list[tuple[sp.Expr, sp.Expr]] = []
    for term in sp.Add.make_args(load):
        magnitude, bracket = term.as_independent(sp.SingularityFunction)
        if isinstance(bracket, sp.SingularityFunction) and bracket.args[2] == -1:
            forces.append((bracket.args[1], magnitude))  # P <x - a>^-1
        else:
            distributed.append(term)
    return sp.Add(*distributed), forces


def _rates(
    case: Case, theory: str, values: dict[sp.Symbol, float], load: sp.Expr
) -> Callable[[Vec, Vec], list[Vec]]:
    """The first-order equations of one span: y' as a function of x and y."""
    q = numeric(load, values)
    if case.structure == "bar":
        stiffness = numeric(case.stiffness, values)
        # u' = N / EA(x), N' = -q
        return lambda x, y: [y[1] / stiffness(x), -q(x)]
    ei = values[case.stiffness]
    # Timoshenko adds the shear strain V / kGA to w'; Euler-Bernoulli has none
    shear = 1 / values[KGA] if theory == "timoshenko" else 0.0
    # w' = phi + V / kGA, phi' = -M / EI, M' = V, V' = -q
    return lambda x, y: [y[1] + shear * y[3], -y[2] / ei, y[3], -q(x)]


def _condition_rows(
    case: Case, fields: tuple[str, ...], values: dict[sp.Symbol, float], spans: int
) -> list[tuple[bool, int, float]]:
    """One (at start?, state index, value) per boundary condition."""
    rows: list[tuple[bool, int, float]] = []
    for condition in case.conditions:
        at = float(condition.at.subs(values))
        if at not in (0.0, values[L]):
            raise CheckError(f"condition at {condition.at} is not an end")
        # a condition at x = L belongs to the last span's states
        offset = 0 if at == 0.0 else (spans - 1) * len(fields)
        index = offset + fields.index(condition.field)
        rows.append((at == 0.0, index, float(condition.value.subs(values))))
    return rows


def _joins(n: int, force: float) -> list[Callable[[Vec, Vec], Vec]]:
    """Rows joining the left span to the right at the point force."""
    # w, phi and M continuous: right(0) - left(1) = 0
    rows = [lambda ya, yb, i=i: ya[n + i] - yb[i] for i in range(3)]
    # V jumps by the force: V_right(0) - (V_left(1) - P) = 0
    return [*rows, lambda ya, yb: ya[n + 3] - (yb[3] - force)]


def build_system(case: Case, theory: str, section: Section) -> System:
    """Builds the first-order system and boundary rows of one case."""
    values = numbers(case, section)
    fields = _BAR_FIELDS if case.structure == "bar" else _BEAM_FIELDS
    load, forces = point_forces(case.load)
    if len(forces) > 1:
        raise CheckError("the numerical check handles one point force at most")
    length = section.length
    if forces:
        a = float(forces[0][0].subs(values))
        spans: tuple[tuple[float, float], ...] = ((0.0, a), (a, length))
    else:
        spans = ((0.0, length),)
    rates = _rates(case, theory, values, load)
    n = len(fields)

    def fun(s: Vec, y: Vec) -> Vec:
        """Each span's rates times its length: d/ds = (x1 - x0) d/dx."""
        parts: list[Vec] = []
        for k, (x0, x1) in enumerate(spans):
            parts.extend((x1 - x0) * r for r in rates(x0 + (x1 - x0) * s, y[k * n :]))
        stacked: Vec = np.vstack(parts)
        return stacked

    given = _condition_rows(case, fields, values, len(spans))
    joins = _joins(n, float(forces[0][1].subs(values))) if forces else []

    def bc(ya: Vec, yb: Vec) -> Vec:
        """The boundary conditions, then the joins; all zero when y holds."""
        rows = [(ya if start else yb)[i] - v for start, i, v in given]
        rows.extend(join(ya, yb) for join in joins)
        result: Vec = np.array(rows, dtype=float)
        return result

    if len(given) + len(joins) != n * len(spans):
        raise CheckError(f"case {case.name!r} has the wrong number of conditions")
    return System(fields, spans, fun, bc)
