"""Lecture: shape functions of the triangle and the square from interpolation.

Each psi_a is a polynomial in (xi_1, xi_2) with unknown coefficients:
three monomials 1, xi_1, xi_2 on the triangle (0,0), (1,0), (0,1); four,
with xi_1 xi_2, on the square [-1, 1]^2. Being 1 at its own node and 0
at the others fixes every coefficient.
"""

from __future__ import annotations

from functools import cache

import sympy as sp

from app.derive.element_symbols import REFERENCE, shape
from app.derive.model import Derivation, Step
from app.derive.symbols import XI1, XI2
from app.errors import MeshError

T3_NODES = ((0, 0), (1, 0), (0, 1))
# Corners in the order that gives det J > 0 in (x, z)
Q4_NODES = ((-1, -1), (1, -1), (1, 1), (-1, 1))
T3_MONOMIALS = (sp.S.One, XI1, XI2)
Q4_MONOMIALS = (sp.S.One, XI1, XI2, XI1 * XI2)


def _ansatz(a: int | str, monomials: tuple[sp.Expr, ...]) -> sp.Expr:
    """psi_a = sum_k c_ak m_k with unknown coefficients c_ak."""
    return sp.Add(*(sp.Symbol(f"c_{a}{k}") * m for k, m in enumerate(monomials)))


def _conditions(
    monomials: tuple[sp.Expr, ...], nodes: tuple[tuple[int, int], ...]
) -> tuple[sp.Eq, ...]:
    """psi_a(xi^b) = delta_ab for every pair of nodes."""
    return tuple(
        sp.Eq(_ansatz(a, monomials).subs({XI1: p, XI2: q}), int(a == b))
        for a in range(1, len(nodes) + 1)
        for b, (p, q) in enumerate(nodes, 1)
    )


@cache
def shape_functions(element: str) -> tuple[sp.Expr, ...]:
    """psi_1 .. psi_n of the T3 or Q4 element, solved from the conditions."""
    monomials, nodes = (
        (T3_MONOMIALS, T3_NODES) if element == "t3" else (Q4_MONOMIALS, Q4_NODES)
    )
    unknowns = sorted(
        {s for e in _conditions(monomials, nodes) for s in e.free_symbols}, key=str
    )
    solutions = sp.solve(_conditions(monomials, nodes), unknowns, dict=True)
    if len(solutions) != 1:
        raise MeshError(f"the {element} conditions have {len(solutions)} solutions")
    # (45) T3: 1 - xi_1 - xi_2, xi_1, xi_2; (47) Q4: bilinear, 1 at its corner
    return tuple(
        sp.factor(_ansatz(a, monomials).subs(solutions[0]))
        for a in range(1, len(nodes) + 1)
    )


def reference_gradients(element: str) -> sp.Matrix:
    """Row a = (d psi_a / d xi_1, d psi_a / d xi_2)."""
    psi = shape_functions(element)
    return sp.Matrix([[sp.diff(f, x) for x in REFERENCE] for f in psi])


def _steps(element: str, nodes: tuple[tuple[int, int], ...]) -> tuple[Step, ...]:
    """Ansatz, conditions, solution, partition of unity and gradients."""
    monomials = T3_MONOMIALS if element == "t3" else Q4_MONOMIALS
    psi = shape_functions(element)
    return (
        Step(
            "The ansatz",
            (sp.Eq(sp.Symbol("ψ_a"), _ansatz("a", monomials)),),
            f"{len(monomials)} monomials for {len(nodes)} nodes: one unknown "
            "coefficient per condition.",
        ),
        Step(
            "Interpolation conditions",
            _conditions(monomials, nodes)[: len(nodes)],
            "Those of psi_1; psi_a(xi^b) = delta_ab for every other a likewise.",
        ),
        Step(
            "The shape functions",
            tuple(sp.Eq(shape(a), f) for a, f in enumerate(psi, 1)),
            "Each is 1 at its own node and 0 at the others.",
        ),
        Step(
            "Partition of unity",
            (
                sp.Eq(
                    sp.Add(*(shape(a) for a in range(1, len(psi) + 1))),
                    sp.expand(sum(psi)),
                ),
            ),
            "The sum is 1 everywhere, so a rigid translation is interpolated exactly.",
        ),
        Step(
            "Reference gradients",
            (reference_gradients(element),),
            "Row a holds d psi_a / d xi_1 and d psi_a / d xi_2.",
        ),
    )


def derive_shape_t3() -> Derivation:
    """The three linear shape functions of the triangle, (45)."""
    psi = shape_functions("t3")
    return Derivation(
        topic="shape-t3",
        title="Shape functions of the three-node triangle",
        steps=_steps("t3", T3_NODES),
        result={
            "psi": psi,
            "gradients": reference_gradients("t3"),
            "partition": sp.expand(sum(psi)),
        },
    )


def derive_shape_q4() -> Derivation:
    """The four bilinear shape functions of the square, (47)."""
    psi = shape_functions("q4")
    # (47) psi_a = (1 + xi_1^a xi_1)(1 + xi_2^a xi_2) / 4
    formula = tuple((1 + p * XI1) * (1 + q * XI2) / 4 for p, q in Q4_NODES)
    residual = tuple(sp.expand(f - g) for f, g in zip(psi, formula, strict=True))
    steps = (
        *_steps("q4", Q4_NODES),
        Step(
            "One formula for all four (47)",
            (
                sp.Eq(
                    sp.Symbol("ψ_a"),
                    (1 + sp.Symbol("s_a") * XI1) * (1 + sp.Symbol("t_a") * XI2) / 4,
                ),
            ),
            "With (s_a, t_a) = (xi_1^a, xi_2^a), the corner of node a; each psi_a "
            "above "
            "minus this formula is 0.",
        ),
    )
    return Derivation(
        topic="shape-q4",
        title="Shape functions of the four-node square",
        steps=steps,
        result={
            "psi": psi,
            "gradients": reference_gradients("q4"),
            "partition": sp.expand(sum(psi)),
            "formula_residual": residual,
        },
    )
