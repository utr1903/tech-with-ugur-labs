"""Lecture: the four-node element: the bilinear map, J, det J and the chain rule.

x_i = sum_a psi_a x_i^a maps the square onto any quadrilateral. J is
linear in xi, det J is linear too (the xi_1 xi_2 terms cancel), and
psi_a,i = (d psi_a / d xi_j)(J^-1)_ji carries 1/det J. On a rectangle or
a parallelogram J is constant, the integrand of k_e is a polynomial
and the 2x2 rule is exact; on a distorted element it is a rational
function and no rule is.
"""

from __future__ import annotations

from functools import cache

import sympy as sp

from app.derive.element_symbols import ELL_X, ELL_Z, REFERENCE, node_x, node_z
from app.derive.model import Derivation, Step
from app.derive.q4_steps import mapping_steps
from app.derive.shape import Q4_NODES, reference_gradients, shape_functions
from app.derive.strain_matrix import (
    b_matrix,
    jacobian,
    node_coordinates,
    physical_gradients,
    plane_stress_d,
)
from app.derive.symbols import XI1, XI2, B
from app.errors import MeshError

type Nodes = tuple[tuple[sp.Expr, sp.Expr], ...]

# Sample elements: a re-entrant corner, a parallelogram, a distorted one
REENTRANT: Nodes = ((0, 0), (1, 0), (sp.Rational(3, 10), sp.Rational(3, 10)), (0, 1))
PARALLELOGRAM: Nodes = (
    (0, 0),
    (sp.Rational(3, 10), sp.Rational(1, 20)),
    (sp.Rational(2, 5), sp.Rational(3, 20)),
    (sp.Rational(1, 10), sp.Rational(1, 10)),
)
DISTORTED: Nodes = (
    (0, 0),
    (sp.Rational(3, 10), sp.Rational(1, 50)),
    (sp.Rational(7, 20), sp.Rational(4, 25)),
    (sp.Rational(1, 20), sp.Rational(3, 25)),
)


def _at(nodes: Nodes) -> dict[sp.Symbol, sp.Expr]:
    """Substitution of the symbolic node coordinates by `nodes`."""
    values: dict[sp.Symbol, sp.Expr] = {}
    for a, (x, z) in enumerate(nodes, 1):
        values[node_x(a)] = sp.sympify(x)
        values[node_z(a)] = sp.sympify(z)
    return values


@cache
def symbolic_jacobian() -> sp.Matrix:
    """J of the bilinear map for symbolic nodes."""
    return jacobian(node_coordinates(4), shape_functions("q4"))


def gradients_of(nodes: Nodes) -> sp.Matrix:
    """psi_a,i of the element with these nodes, as functions of xi."""
    j = symbolic_jacobian().subs(_at(nodes))
    return physical_gradients(reference_gradients("q4"), j)


def _integrate_square(expr: sp.Expr) -> sp.Expr:
    """The exact integral of a polynomial over [-1, 1] x [-1, 1]."""
    total = sp.S.Zero
    for (p1, p2), coefficient in sp.Poly(sp.expand(expr), *REFERENCE).terms():
        if p1 % 2 == 0 and p2 % 2 == 0:
            total += coefficient * sp.Rational(4, (p1 + 1) * (p2 + 1))
    return sp.factor(total)


def _integrand(j: sp.Matrix, det: sp.Expr) -> sp.Matrix:
    """B^T D B b det J at a reference point, as functions of xi."""
    b = b_matrix(physical_gradients(reference_gradients("q4"), j))
    return b.T * plane_stress_d() * b * det * B


def q4_stiffness_exact(nodes: Nodes) -> sp.Matrix:
    """k_e of (44) on a parallelogram, integrated exactly (det J constant)."""
    j = symbolic_jacobian().subs(_at(nodes))
    det = sp.expand(j.det())
    if det.has(XI1, XI2):
        raise MeshError("exact k_e needs a constant det J: a parallelogram")
    if det <= 0:
        raise MeshError(f"det J = {det} <= 0")
    integrand = _integrand(j, det)
    k = sp.zeros(8, 8)
    for r in range(8):
        for c in range(r, 8):
            # (44) k_e = integral of B^T D B b det J d xi_1 d xi_2
            k[r, c] = k[c, r] = _integrate_square(integrand[r, c])
    return k


def rectangle_nodes() -> Nodes:
    """An ell_x by ell_z rectangle, centred on the origin, nodes as Q4_NODES."""
    return tuple((p * ELL_X / 2, q * ELL_Z / 2) for p, q in Q4_NODES)


def derive_mapping_q4() -> Derivation:
    """The map, J, det J, the chain rule and the exact rectangle k_e."""
    j = symbolic_jacobian()
    det = sp.collect(sp.expand(j.det()), REFERENCE)
    rectangle = q4_stiffness_exact(rectangle_nodes())
    j_rectangle = j.subs(_at(rectangle_nodes()))
    det_rectangle = j_rectangle.det()
    corners = j.subs(_at(REENTRANT))
    bad = tuple(corners.det().subs({XI1: p, XI2: q}) for p, q in Q4_NODES)
    distorted = gradients_of(DISTORTED)[0, 0]
    parallelogram = gradients_of(PARALLELOGRAM)[0, 0]
    steps: tuple[Step, ...] = mapping_steps(
        j=j,
        det=det,
        bad=bad,
        distorted=distorted,
        parallelogram=parallelogram,
        rectangle=rectangle,
        integrand=sp.factor(_integrand(j_rectangle, det_rectangle)[0, 0]),
    )
    return Derivation(
        topic="mapping-q4",
        title="The four-node element: mapping, Jacobian and chain rule",
        steps=steps,
        result={
            "jacobian": j,
            "det_J": sp.expand(det),
            "bad_corners": bad,
            "distorted_gradient": distorted,
            "parallelogram_gradient": parallelogram,
            "stiffness_rectangle": rectangle,
        },
    )
