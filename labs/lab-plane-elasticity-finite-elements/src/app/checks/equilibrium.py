"""Lecture: edge loads and reactions, checked: the cantilevers are in equilibrium.

The consistent nodal loads of each loaded side must carry the same
force and moment as the traction itself, and since the exact tractions
of a cantilever balance, the three supports must carry nothing.
"""

from __future__ import annotations

from app import reference as ref
from app.checks.model import ROUNDING_LIMIT, CheckResult, record
from app.checks.solver import largest, mesh_name
from app.errors import CheckError
from app.key import LENGTHS
from app.numeric.assembly import assemble_loads
from app.numeric.solve import FeSolution

LIMIT = f"{ROUNDING_LIMIT:.0e}"


def closed_form(case: str) -> tuple[dict[str, tuple[float, float, float]], float]:
    """Per side (F_x, F_z, moment about the origin), and the force scale.

    End shear: the tip traction (0, P (h^2/4 - z^2) / (2I)) integrates over
    b dz to F_z = P with moment x F_z = P L; the root carries the opposite.
    End moment: sigma_xx = M z / I on the tip gives no force and the moment
    -integral z sigma_xx b dz = -M; the root carries the opposite.
    """
    if case == "cantilever-end-shear":
        p, length = ref.END_SHEAR, LENGTHS[case]
        tip = (0.0, p, p * length)
        scale = p
    elif case == "cantilever-end-moment":
        tip = (0.0, 0.0, -ref.END_MOMENT)
        scale = ref.END_MOMENT / ref.HEIGHT
    else:
        raise CheckError(f"equilibrium is checked on the cantilevers, not {case!r}")
    root = (-tip[0], -tip[1], -tip[2])
    return {"root": root, "tip": tip}, scale


def resultants(solution: FeSolution, side: str) -> tuple[float, float, float]:
    """sum f_x, sum f_z and sum (x f_z - z f_x) of one side's nodal loads."""
    problem = solution.problem
    mesh = problem.mesh
    chosen = tuple(t for t in problem.tractions if t.side == side)
    f = assemble_loads(mesh, chosen, problem.thickness)  # (51)
    fx = fz = moment = 0.0
    for a in range(mesh.nodes.shape[0]):
        x, z = mesh.nodes[a, 0], mesh.nodes[a, 1]
        fx += f[2 * a]
        fz += f[2 * a + 1]
        moment += x * f[2 * a + 1] - z * f[2 * a]
    return fx, fz, moment


def check_equilibrium(solution: FeSolution) -> tuple[CheckResult, ...]:
    """Check 6 on one cantilever solve: root, tip, then the reactions."""
    problem = solution.problem
    want, scale = closed_form(problem.case)
    length = LENGTHS[problem.case]

    def line(computed: str, value: float) -> CheckResult:
        """One equilibrium record of this solve."""
        return record(
            "equilibrium",
            problem.case,
            problem.mesh.element,
            mesh_name(solution),
            computed,
            value,
            limit=LIMIT,
            passed=value <= ROUNDING_LIMIT,
        )

    lines = []
    for side in ("root", "tip"):
        got = resultants(solution, side)
        gap = max(
            abs(got[0] - want[side][0]) / scale,
            abs(got[1] - want[side][1]) / scale,
            abs(got[2] - want[side][2]) / (scale * length),
        )
        lines.append(
            line(
                f"{side}: largest |nodal-load resultant - closed form| "
                "(F_x, F_z / force scale; moment / force scale x L)",
                gap,
            )
        )
    reaction = largest(solution.reactions) / scale  # (25)
    lines.append(
        line(
            "largest |reaction| / force scale; zero because the element space "
            "holds the rigid modes (sum psi_a = 1, linear fields reproduced), so "
            "the nodal loads balance as the tractions do",
            reaction,
        )
    )
    return tuple(lines)
