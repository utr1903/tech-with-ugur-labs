"""The three cases of the lecture as problems the numeric side solves.

All plane stress, part 1's steel and section. The patch fixes the
displacement of its four corners; each cantilever carries the exact
traction of its closed-form field on both ends and three zero
constraints that only stop the rigid-body motion.
"""

from __future__ import annotations

from app import reference as ref
from app.errors import CaseError
from app.key import LENGTHS, Exact, exact_for_case
from app.numeric.assembly import Traction
from app.numeric.mesh import Mesh, node_at, patch_mesh, rectangle_mesh
from app.numeric.shape import check_element
from app.numeric.solve import Problem
from app.numeric.tensors import Material

CASE_NAMES = ("patch", "cantilever-end-moment", "cantilever-end-shear")
DEFAULT_MESH = {"cantilever-end-moment": (20, 2), "cantilever-end-shear": (4, 4)}
# The most dofs 2 (nx + 1) (nz + 1) a solve accepts: the hand-written Cholesky
# is a plain Python loop, so a larger mesh would run for minutes.
MAX_UNKNOWNS = 1300
MATERIAL = Material(ref.YOUNGS_MODULUS, ref.POISSON)
PATCH_CORNERS = (0, 1, 2, 3)


def parse_mesh(text: str) -> tuple[int, int]:
    """`text` of the form NXxNZ as two positive integers."""
    parts = text.split("x")
    if len(parts) != 2 or not all(p.isascii() and p.isdigit() for p in parts):
        raise CaseError(f"the mesh must look like NXxNZ, such as 8x4, not {text!r}")
    nx, nz = int(parts[0]), int(parts[1])
    if nx < 1 or nz < 1:
        raise CaseError(f"the mesh NXxNZ needs both numbers at least 1, not {text!r}")
    return nx, nz


def _patch_problem(element: str) -> Problem:
    """The patch: the exact linear field on the four corner nodes."""
    mesh = patch_mesh(element)
    exact = exact_for_case("patch", MATERIAL)
    prescribed: dict[int, float] = {}
    for a in PATCH_CORNERS:
        x, z = mesh.nodes[a, 0], mesh.nodes[a, 1]
        prescribed[2 * a], prescribed[2 * a + 1] = exact.u(x, z), exact.w(x, z)
    return Problem("patch", mesh, MATERIAL, ref.WIDTH, prescribed, ())


def _supports(case: str, mesh: Mesh) -> dict[int, float]:
    """Three zero constraints at the root corners, per the case."""
    top = node_at(mesh, 0.0, -ref.HEIGHT / 2)
    bottom = node_at(mesh, 0.0, ref.HEIGHT / 2)
    if case == "cantilever-end-moment":
        return {2 * top: 0.0, 2 * bottom: 0.0, 2 * top + 1: 0.0}
    return {2 * bottom: 0.0, 2 * bottom + 1: 0.0, 2 * top: 0.0}


def _tractions(exact: Exact) -> tuple[Traction, ...]:
    """The exact traction t_i = sigma_ij m_j on the root (m = -x) and the tip."""

    def root(x: float, z: float) -> tuple[float, float]:
        return -exact.sigma_xx(x, z), -exact.sigma_xz(x, z)  # (36)

    def tip(x: float, z: float) -> tuple[float, float]:
        return exact.sigma_xx(x, z), exact.sigma_xz(x, z)  # (36)

    return Traction("root", root), Traction("tip", tip)


def build_problem(name: str, element: str, mesh: tuple[int, int] | None) -> Problem:
    """The problem of case `name` on `element`, on `mesh` or its default."""
    if name not in CASE_NAMES:
        raise CaseError(f"unknown case {name!r}; the lab has {', '.join(CASE_NAMES)}")
    check_element(element)
    if name == "patch":
        if mesh is not None:
            raise CaseError("the patch mesh is fixed: leave MESH out for the patch")
        return _patch_problem(element)
    nx, nz = mesh or DEFAULT_MESH[name]
    if 2 * (nx + 1) * (nz + 1) > MAX_UNKNOWNS:
        raise CaseError(
            f"the mesh {nx}x{nz} has {2 * (nx + 1) * (nz + 1)} degrees of freedom; "
            f"the lab solves up to {MAX_UNKNOWNS}"
        )
    grid = rectangle_mesh(LENGTHS[name], ref.HEIGHT, nx, nz, element)
    exact = exact_for_case(name, MATERIAL)
    return Problem(
        name, grid, MATERIAL, ref.WIDTH, _supports(name, grid), _tractions(exact)
    )
