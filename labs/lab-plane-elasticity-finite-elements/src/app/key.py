"""Lecture: the answer key: the exact field of a case, up to a rigid motion.

Every comparison with the finite element result goes through these
functions. The exact cantilever fields hold only up to a rigid-body
motion, so `shifted_exact` adds the one that satisfies the case's own
three constraints.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from app import reference as ref
from app.errors import CaseError
from app.numeric.rigid import rigid_displacement, rigid_shift
from app.numeric.solve import FeSolution, Problem
from app.numeric.tensors import Material
from plane_key import SOLUTIONS

type Field = Callable[[float, float], float]

# L of each cantilever; the patch has no length.
LENGTHS = {
    "cantilever-end-moment": ref.MOMENT_LENGTH,
    "cantilever-end-shear": ref.SHEAR_LENGTH,
}


@dataclass(frozen=True)
class Exact:
    """Displacements and stresses of one case as functions of (x, z)."""

    u: Field
    w: Field
    sigma_xx: Field
    sigma_zz: Field
    sigma_xz: Field


def _field(case: str, name: str, parameters: dict[str, float]) -> Field:
    """The key's function `name` of `case` with its parameters bound."""
    function = getattr(SOLUTIONS[case], name)

    def evaluate(x: float, z: float) -> float:
        return float(function(x, z, **parameters))

    return evaluate


def exact_for_case(case: str, material: Material) -> Exact:
    """The plane key's field of `case`, with the lab's section and loads."""
    if case not in SOLUTIONS:
        raise CaseError(f"unknown case {case!r}; the lab has {', '.join(SOLUTIONS)}")
    known = {
        "E": material.youngs_modulus,
        "nu": material.poisson,
        "I": ref.SECOND_MOMENT,
        "M": ref.END_MOMENT,
        "P": ref.END_SHEAR,
        "L": LENGTHS.get(case, 0.0),
        "h": ref.HEIGHT,
        "root": 0.0,
    }
    parameters = {name: known[name] for name in SOLUTIONS[case].PARAMETERS}
    return Exact(*(_field(case, n, parameters) for n in _NAMES))


_NAMES = ("u", "w", "sigma_xx", "sigma_zz", "sigma_xz")


def exact_for(problem: Problem) -> Exact:
    """The exact field of the problem's case."""
    return exact_for_case(problem.case, problem.material)


def shifted_exact(solution: FeSolution) -> Exact:
    """The exact field plus the rigid motion that meets the three constraints.

    The patch fixes no rigid motion, so its field is returned unshifted.
    """
    problem = solution.problem
    exact = exact_for(problem)
    if problem.case == "patch":
        return exact
    points, components, misfit = [], [], []
    for dof in solution.fixed:
        node, component = divmod(dof, 2)
        x, z = problem.mesh.nodes[node, 0], problem.mesh.nodes[node, 1]
        points.append((x, z))
        components.append(component)
        field = (exact.u, exact.w)[component]
        misfit.append(field(x, z) - problem.prescribed[dof])
    shift = rigid_shift(points, components, misfit)
    return Exact(
        u=lambda x, z: exact.u(x, z) + rigid_displacement(shift, x, z)[0],
        w=lambda x, z: exact.w(x, z) + rigid_displacement(shift, x, z)[1],
        sigma_xx=exact.sigma_xx,
        sigma_zz=exact.sigma_zz,
        sigma_xz=exact.sigma_xz,
    )
