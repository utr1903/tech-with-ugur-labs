"""Lecture: recovery: displacement, position and stress at a point of an element."""

from __future__ import annotations

from app.numeric.mapping import physical_gradients
from app.numeric.shape import check_element, shape_values
from app.numeric.solve import FeSolution
from app.numeric.tensors import b_matrix, plane_stress_matrix


def centroid(element: str) -> tuple[float, float]:
    """The reference centroid: (1/3, 1/3) of the triangle, (0, 0) of the square."""
    check_element(element)
    return (1 / 3, 1 / 3) if element == "t3" else (0.0, 0.0)


def point_at(
    solution: FeSolution, element_index: int, xi: tuple[float, float]
) -> tuple[float, float]:
    """The position (x, z) of the reference point `xi` of an element."""
    mesh = solution.problem.mesh
    x = z = 0.0
    for a, psi in zip(
        mesh.elements[element_index], shape_values(mesh.element, xi), strict=True
    ):
        x += psi * mesh.nodes[a, 0]  # (48)
        z += psi * mesh.nodes[a, 1]  # (48)
    return x, z


def displacement_at(
    solution: FeSolution, element_index: int, xi: tuple[float, float]
) -> tuple[float, float]:
    """u^h = sum_a psi_a d_a at the reference point `xi` of an element."""
    mesh = solution.problem.mesh
    u = w = 0.0
    for a, psi in zip(
        mesh.elements[element_index], shape_values(mesh.element, xi), strict=True
    ):
        u += psi * solution.displacements[2 * a]  # (43)
        w += psi * solution.displacements[2 * a + 1]  # (43)
    return u, w


def stress_at(
    solution: FeSolution, element_index: int, xi: tuple[float, float]
) -> tuple[float, float, float]:
    """(sigma_xx, sigma_zz, sigma_xz) = D B d_e at the reference point `xi`."""
    problem = solution.problem
    nodes = problem.mesh.elements[element_index]
    grads, _ = physical_gradients(
        problem.mesh.nodes[list(nodes)],
        problem.mesh.element,
        xi,
        element_index=element_index,
    )
    b = b_matrix(grads)
    d_matrix = plane_stress_matrix(problem.material)
    d_e = [solution.displacements[2 * a + i] for a in nodes for i in range(2)]
    strain = [sum(b[r, c] * d_e[c] for c in range(len(d_e))) for r in range(3)]
    sigma = [sum(d_matrix[r, c] * strain[c] for c in range(3)) for r in range(3)]
    return sigma[0], sigma[1], sigma[2]  # (54) sigma_V = D B d_e
