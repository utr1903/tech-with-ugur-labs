"""Lecture: the reference element and shape functions: shape functions from the
interpolation conditions.

A degree-p polynomial psi_a(xi) = c_0 + c_1 xi + ... is fixed by being 1
at its own node and 0 at the others: p + 1 conditions, p + 1 unknowns.
"""

from __future__ import annotations

import sympy as sp

from app.derive.model import Derivation, Step
from app.derive.symbols import XI, psi
from app.errors import MeshError

ORDERS = (1, 2)
# What each element degree is called in a topic name and a title.
DEGREE_NAMES = {1: "linear", 2: "quadratic"}


def nodes(order: int) -> tuple[sp.Rational, ...]:
    """The local nodes xi_b = -1 + 2 (b - 1)/p, left to right."""
    return tuple(sp.Rational(-1) + sp.Rational(2 * b, order) for b in range(order + 1))


def _coefficients(index: int, order: int) -> tuple[sp.Symbol, ...]:
    """The unknown coefficients of psi_index, named c_<index><power>, e.g. c_10."""
    return tuple(sp.Symbol(f"c_{index}{k}") for k in range(order + 1))


def _ansatz(index: int, order: int) -> sp.Expr:
    """psi_index as a polynomial of xi with unknown coefficients."""
    cs = _coefficients(index, order)
    return sp.Add(*(c * XI**k for k, c in enumerate(cs)))


def _conditions(order: int) -> tuple[sp.Eq, ...]:
    """ψₐ(ξ_b) = δ_ab for every pair, written on the ansatz."""
    return tuple(
        sp.Eq(_ansatz(a, order).subs(XI, node), int(a == b))
        for a in range(1, order + 2)
        for b, node in enumerate(nodes(order), start=1)
    )


def _solve(order: int) -> tuple[dict[sp.Symbol, sp.Expr], tuple[sp.Expr, ...]]:
    """Solves the conditions for every coefficient; returns them and psi."""
    unknowns = [c for a in range(1, order + 2) for c in _coefficients(a, order)]
    solutions = sp.solve(_conditions(order), unknowns, dict=True)
    if len(solutions) != 1:
        raise MeshError(
            f"the interpolation conditions have {len(solutions)} solutions, not 1"
        )
    solution = solutions[0]
    functions = tuple(
        sp.expand(_ansatz(a, order).subs(solution)) for a in range(1, order + 2)
    )
    return solution, functions


def derive_shape(order: int) -> Derivation:
    """Shape functions of degree `order` from ψₐ(ξ_b) = δ_ab."""
    # (19), (20): shape functions of the linear and the quadratic element
    solution, functions = _solve(order)
    n = order + 1
    steps = (
        Step(
            "Nodes and unknowns",
            tuple(sp.Eq(sp.Symbol(f"ξ_{b}"), v) for b, v in enumerate(nodes(order), 1)),
            f"A {DEGREE_NAMES[order]} element has {n} nodes, so each ψₐ is a "
            f"degree-{order} polynomial with {n} coefficients.",
        ),
        Step(
            "Interpolation conditions ψₐ(ξ_b) = δ_ab",
            _conditions(order),
            "Each function is 1 at its own node and 0 at the others.",
        ),
        Step(
            "Solve for the coefficients",
            tuple(sp.Eq(c, v) for c, v in solution.items()),
            "The conditions are linear in the coefficients.",
        ),
        Step(
            "The shape functions",
            tuple(sp.Eq(psi(a)(XI), f) for a, f in enumerate(functions, 1)),
        ),
        Step(
            "Partition of unity",
            (
                sp.Eq(
                    sp.Add(*(psi(a)(XI) for a in range(1, n + 1))),
                    sp.simplify(sum(functions)),
                ),
            ),
            "A constant displacement is reproduced exactly.",
        ),
        Step(
            "Derivatives with respect to ξ",
            tuple(
                sp.Eq(sp.Derivative(psi(a)(XI), XI), sp.diff(f, XI))
                for a, f in enumerate(functions, 1)
            ),
        ),
    )
    return Derivation(
        topic=f"shape-{DEGREE_NAMES[order]}",
        title=f"Shape functions of the {DEGREE_NAMES[order]} element",
        steps=steps,
        result={"psi": functions, "nodes": nodes(order)},
    )
