"""Lecture: Cholesky: the whole solve: mesh, assembly, supports, Cholesky.

One call runs the lecture's steps in order and keeps every intermediate
result, so the printed solve can show each one. The command layer, not
this module, reads the clock.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np

from app.logging_setup import Logger
from app.numeric.assembly import Traction, assemble, assemble_loads
from app.numeric.cholesky import backward, factor, forward
from app.numeric.mesh import Mesh
from app.numeric.supports import free_block, partition, reactions
from app.numeric.tensors import Material, plane_stress_matrix


@dataclass(frozen=True)
class Problem:
    """A plane stress problem: mesh, material, supports and edge loads."""

    case: str
    mesh: Mesh
    material: Material
    thickness: float
    prescribed: Mapping[int, float]  # dof -> value
    tractions: tuple[Traction, ...]


@dataclass(frozen=True)
class FeSolution:
    """Everything one solve produced, from K to the reactions."""

    problem: Problem
    stiffness_matrix: np.ndarray  # K before supports
    load_vector: np.ndarray  # f before supports
    free: tuple[int, ...]
    fixed: tuple[int, ...]
    factor: np.ndarray  # C of the free block
    displacements: np.ndarray  # every dof, prescribed ones included
    reactions: np.ndarray  # (25) at `fixed`, in order


def solve_problem(problem: Problem, *, log: Logger) -> FeSolution:
    """Assembles, applies the supports, solves with Cholesky, finds reactions."""
    mesh = problem.mesh
    try:
        log.info(
            "Solving the problem...",
            case=problem.case,
            element=mesh.element,
            nodes=mesh.nodes.shape[0],
        )
        d_matrix = plane_stress_matrix(problem.material)
        k = assemble(mesh, d_matrix, problem.thickness)
        f = assemble_loads(mesh, problem.tractions, problem.thickness)
        part = partition(2 * mesh.nodes.shape[0], problem.prescribed)
        k_free, rhs = free_block(k, f, part, problem.prescribed)
        c = factor(k_free)  # (26)
        d_free = backward(c, forward(c, rhs))  # (27)
        d = np.zeros(2 * mesh.nodes.shape[0])
        for dof, value in problem.prescribed.items():
            d[dof] = value
        for dof, value in zip(part.free, d_free, strict=True):
            d[dof] = value
        solution = FeSolution(
            problem=problem,
            stiffness_matrix=k,
            load_vector=f,
            free=part.free,
            fixed=part.fixed,
            factor=c,
            displacements=d,
            reactions=reactions(k, f, d, part),
        )
    except Exception:
        log.exception("Solving the problem failed.", case=problem.case)
        raise
    else:
        log.info("Solving the problem succeeded.", unknowns=len(part.free))
        return solution
