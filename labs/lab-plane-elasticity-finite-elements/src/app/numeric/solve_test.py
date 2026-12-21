"""Checks for assembly, supports, the solve and the recovery on whole problems."""

from __future__ import annotations

import numpy as np
import pytest

from app.cases import build_problem
from app.errors import NotPositiveDefiniteError
from app.key import exact_for
from app.logging_setup import Logger
from app.numeric.cholesky import factor
from app.numeric.crosscheck import null_count
from app.numeric.mesh import node_at, rectangle_mesh
from app.numeric.recover import centroid, point_at, stress_at
from app.numeric.rigid import rigid_vectors
from app.numeric.solve import FeSolution, Problem, solve_problem
from app.numeric.tensors import Material
from app.reference import HEIGHT, POISSON, WIDTH, YOUNGS_MODULUS

CANTILEVERS = ("cantilever-end-moment", "cantilever-end-shear")


def _solve(
    case: str, element: str, mesh: tuple[int, int] | None, log: Logger
) -> FeSolution:
    """Solves a case built by the lab's own `build_problem`."""
    return solve_problem(build_problem(case, element, mesh), log=log)


@pytest.mark.parametrize("element", ["t3", "q4"])
def test_assembled_k_symmetric_and_rigid_null(element: str, log: Logger) -> None:
    # Property: K is exactly symmetric, kills tau1, tau2, theta and has 3 null modes.
    for case, mesh in (("cantilever-end-shear", (4, 2)), ("patch", None)):
        sol = _solve(case, element, mesh, log)
        k = sol.stiffness_matrix
        assert np.array_equal(k, k.T)
        for v in rigid_vectors(sol.problem.mesh):
            assert np.abs(k @ v).max() < 1e-9 * np.abs(k).max() * np.abs(v).max()
        assert null_count(k, 1e-10) == 3


@pytest.mark.parametrize("element", ["t3", "q4"])
def test_patch_exact(element: str, log: Logger) -> None:
    # Property: both elements: nodal error / max |u| <= 1e-12, centroid stress
    # error rel <= 1e-10.
    sol = _solve("patch", element, None, log)
    exact = exact_for(sol.problem)
    mesh = sol.problem.mesh
    errors, scale = [], 0.0
    for a, (x, z) in enumerate(mesh.nodes):
        u, w = exact.u(x, z), exact.w(x, z)
        errors += [
            abs(sol.displacements[2 * a] - u),
            abs(sol.displacements[2 * a + 1] - w),
        ]
        scale = max(scale, abs(u), abs(w))
    assert max(errors) / scale <= 1e-12
    for e in range(len(mesh.elements)):
        x, z = point_at(sol, e, centroid(element))
        want = (exact.sigma_xx(x, z), exact.sigma_zz(x, z), exact.sigma_xz(x, z))
        got = stress_at(sol, e, centroid(element))
        assert max(abs(g - w) for g, w in zip(got, want, strict=True)) <= 1e-10 * max(
            want
        )


def test_end_moment_q4_one_row_matches_locking_formula(log: Logger) -> None:
    # Property: 10x1 Q4, mean tip w minus mean root w over -chi L^2/2 == (55) at r=1
    # to 1e-10.
    sol = _solve("cantilever-end-moment", "q4", (10, 1), log)
    mesh = sol.problem.mesh
    length, top, bottom = 1.0, -HEIGHT / 2, HEIGHT / 2
    w = sol.displacements

    def at(x: float, z: float) -> float:
        return float(w[2 * node_at(mesh, x, z) + 1])

    tip = (at(length, top) + at(length, bottom)) / 2
    root = (at(0.0, top) + at(0.0, bottom)) / 2
    second_moment = WIDTH * HEIGHT**3 / 12
    chi = 10e3 / (YOUNGS_MODULUS * second_moment)
    zeta = (1 - POISSON**2) / (1 + 0.5 * (1 - POISSON) * 1.0**2)
    assert (tip - root) / (-chi * length**2 / 2) == pytest.approx(zeta, abs=1e-10)


@pytest.mark.parametrize("element", ["t3", "q4"])
@pytest.mark.parametrize("case", CANTILEVERS)
def test_reactions_zero_for_self_equilibrated_loads(
    case: str, element: str, log: Logger
) -> None:
    # Property: the three reactions are <= 1e-10 of the largest nodal load.
    sol = _solve(case, element, None, log)
    assert len(sol.reactions) == 3
    assert np.abs(sol.reactions).max() <= 1e-10 * np.abs(sol.load_vector).max()


@pytest.mark.parametrize("element", ["t3", "q4"])
def test_odd_nz_and_both_diagonals(element: str, log: Logger) -> None:
    # Property: end-shear 3x3 mesh (no mid-depth node) solves with reactions at
    # rounding; a linear field imposed on a 3x2 rectangle's boundary is reproduced
    # by T3 with either diagonal.
    sol = _solve("cantilever-end-shear", element, (3, 3), log)
    assert np.abs(sol.reactions).max() <= 1e-10 * np.abs(sol.load_vector).max()
    material = Material(YOUNGS_MODULUS, POISSON)
    for diagonal in ("rising", "falling"):
        mesh = rectangle_mesh(0.3, 0.1, 3, 2, "t3", diagonal=diagonal)

        def field(x: float, z: float) -> tuple[float, float]:
            return 1e-3 * (x + z / 2), 5e-4 * (x + z)

        prescribed: dict[int, float] = {}
        for a, (x, z) in enumerate(mesh.nodes):
            if a not in (5, 6):  # the two interior nodes stay free
                prescribed[2 * a], prescribed[2 * a + 1] = field(x, z)
        problem = Problem("linear", mesh, material, WIDTH, prescribed, ())
        out = solve_problem(problem, log=log)
        for a, (x, z) in enumerate(mesh.nodes):
            got = (out.displacements[2 * a], out.displacements[2 * a + 1])
            assert got == pytest.approx(field(x, z), abs=1e-14)


def test_unsupported_k_refused(log: Logger) -> None:
    # Property: factor(K) of the unsupported matrix raises NotPositiveDefiniteError.
    sol = _solve("cantilever-end-shear", "q4", (2, 2), log)
    with pytest.raises(NotPositiveDefiniteError):
        factor(sol.stiffness_matrix)
