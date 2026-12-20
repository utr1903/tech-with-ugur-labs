"""Lecture: Cholesky: the whole solve: mesh, assembly, supports, Cholesky, recovery.

One call runs the lecture's steps in order and keeps every intermediate
result, so the printed solve can show each one.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np

from app.cases import BarCase
from app.errors import MeshError
from app.logging_setup import Logger
from app.numeric.assembly import assemble
from app.numeric.cholesky import backward, factor, forward
from app.numeric.mesh import Mesh, uniform_mesh
from app.numeric.quadrature import GaussRule, rule_for
from app.numeric.recover import reactions
from app.numeric.shape import bad_degree
from app.numeric.supports import Partition, free_block, partition

MOST_ELEMENTS = 1024


@dataclass(frozen=True)
class FeSolution:
    """Everything one solve produced, from the mesh to the reactions."""

    case: BarCase
    mesh: Mesh
    rule: GaussRule
    stiffness_matrix: np.ndarray  # K before supports
    load_vector: np.ndarray  # f before supports
    partition: Partition
    factor: np.ndarray  # C of the free block
    displacements: np.ndarray  # every node, fixed = 0
    reactions: Mapping[str, float]


def solve_case(case: BarCase, *, elements: int, order: int, log: Logger) -> FeSolution:
    """Solves `case` on a uniform mesh of `elements` elements of degree `order`."""
    if not 1 <= elements <= MOST_ELEMENTS:
        raise MeshError(f"the number of elements must be 1 to {MOST_ELEMENTS}")
    if order not in (1, 2):
        raise bad_degree(order)

    try:
        log.info("Solving the case...", case=case.name, elements=elements, order=order)
        mesh = uniform_mesh(case.length, elements, order)
        rule = rule_for(order, case.stiffness, case.load)
        k, f = assemble(mesh, case, rule)
        part = partition(mesh, case)
        k_free, f_free = free_block(k, f, part)
        c = factor(k_free)
        d_free = backward(c, forward(c, f_free))
        d = np.zeros(len(mesh.nodes))
        for value, node in zip(d_free, part.free, strict=True):
            d[node] = value
        solution = FeSolution(
            case=case,
            mesh=mesh,
            rule=rule,
            stiffness_matrix=k,
            load_vector=f,
            partition=part,
            factor=c,
            displacements=d,
            reactions=reactions(k, f, d, part, mesh),
        )
    except Exception:
        log.exception("Solving the case failed.", case=case.name, elements=elements)
        raise
    else:
        log.info("Solving the case succeeded.", case=case.name, unknowns=len(d_free))
        return solution
