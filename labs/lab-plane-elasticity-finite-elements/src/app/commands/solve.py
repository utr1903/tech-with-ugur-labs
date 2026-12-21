"""Lecture: assembly, supports and reactions, Cholesky: one solve printed in full.

app solve [CASE] [--element t3|q4] [--mesh NXxNZ]
"""

from __future__ import annotations

import argparse
import time

from app.cases import CASE_NAMES, build_problem, parse_mesh
from app.commands.render import Subparsers, heading, labelled
from app.commands.solve_format import (
    TO_KN,
    TO_MM,
    TO_MPA,
    shown_elements,
    sig,
    write_matrix,
    write_table,
)
from app.key import exact_for, shifted_exact
from app.logging_setup import Logger
from app.numeric.element import default_rule, element_stiffness
from app.numeric.recover import centroid, point_at, stress_at
from app.numeric.solve import FeSolution, solve_problem
from app.numeric.tensors import plane_stress_matrix
from app.output import write_line
from app.settings import Settings

COMPONENTS = ("u", "w")


def register(subparsers: Subparsers) -> None:
    """Adds the `solve` command to the entrypoint's parser."""
    parser = subparsers.add_parser("solve", help="Solve one case and print every step")
    parser.add_argument("case", nargs="?", help="a case name; none lists them")
    parser.add_argument("--element", default="q4", help="t3 or q4")
    parser.add_argument("--mesh", default=None, help="NXxNZ cells; not for the patch")
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Lists the cases, or solves one and prints each step of the solve."""
    if args.case is None:
        write_line("Cases (name one after `solve`):")
        for name in CASE_NAMES:
            write_line(name)
        return
    mesh = None if args.mesh is None else parse_mesh(args.mesh)
    problem = build_problem(args.case, args.element, mesh)
    log.info("Solving one case.", case=args.case, output_dir=str(settings.output_dir))
    started = time.perf_counter()
    solution = solve_problem(problem, log=log)
    seconds = time.perf_counter() - started
    _write_mesh(solution)
    _write_element(solution)
    _write_nodes(solution)
    _write_stresses(solution)
    _write_reactions(solution)
    write_line()
    write_line(f"solve time: {seconds:.3f} s")


def _write_mesh(solution: FeSolution) -> None:
    """Writes the mesh size and the number of unknowns."""
    problem = solution.problem
    mesh = problem.mesh
    heading(f"{problem.case}: {mesh.element} elements")
    count = f"{mesh.nodes.shape[0]} nodes, {len(mesh.elements)} elements"
    labelled("mesh", count, width=10)
    labelled("unknowns", f"{len(solution.free)}", width=10)
    write_line()


def _write_element(solution: FeSolution) -> None:
    """Writes the stiffness matrix k_e of the first element."""
    problem = solution.problem
    mesh = problem.mesh
    k_e = element_stiffness(
        mesh.nodes[list(mesh.elements[0])],
        mesh.element,
        plane_stress_matrix(problem.material),
        problem.thickness,
        default_rule(mesh.element),
    )
    write_matrix("k_e of element 1, in units of 1e9 N/m:", k_e)
    write_line()


def _shown_nodes(solution: FeSolution) -> list[int]:
    """Every patch node; the four corners and the tip centre of a cantilever."""
    mesh = solution.problem.mesh
    if not mesh.sides:
        return list(range(mesh.nodes.shape[0]))
    root, tip = mesh.sides["root"], mesh.sides["tip"]
    chosen = [root[0][0], root[-1][1], tip[0][0], tip[-1][1]]
    if len(tip) % 2 == 0:  # an even number of rows has a mid-depth node
        chosen.append(tip[len(tip) // 2][0])
    return sorted(chosen)


def _write_nodes(solution: FeSolution) -> None:
    """Writes u and w at the chosen nodes beside the exact field, shifted."""
    mesh = solution.problem.mesh
    exact = shifted_exact(solution)
    rows = []
    for a in _shown_nodes(solution):
        x, z = mesh.nodes[a, 0], mesh.nodes[a, 1]
        u_h, w_h = solution.displacements[2 * a], solution.displacements[2 * a + 1]
        rows.append(
            [
                str(a + 1),
                sig(x, 4),
                sig(z, 4),
                sig(u_h * TO_MM, 4),
                sig(exact.u(x, z) * TO_MM, 4),
                sig(w_h * TO_MM, 4),
                sig(exact.w(x, z) * TO_MM, 4),
            ]
        )
    write_line("displacements at the shown nodes, against the exact field [mm]:")
    write_table(["node", "x [m]", "z [m]", "u_h", "u", "w_h", "w"], rows)
    write_line()


def _write_stresses(solution: FeSolution) -> None:
    """Writes the centroid stresses of up to four elements beside the exact."""
    problem = solution.problem
    exact = exact_for(problem)
    xi = centroid(problem.mesh.element)
    rows = []
    for e in shown_elements(len(problem.mesh.elements)):
        x, z = point_at(solution, e, xi)
        found = stress_at(solution, e, xi)
        want = (exact.sigma_xx(x, z), exact.sigma_zz(x, z), exact.sigma_xz(x, z))
        cells = [str(e + 1)]
        for h, key in zip(found, want, strict=True):
            cells += [sig(h * TO_MPA, 4), sig(key * TO_MPA, 4)]
        rows.append(cells)
    write_line("centroid stresses, against the exact field [MPa]:")
    write_table(
        ["element", "xx_h", "xx", "zz_h", "zz", "xz_h", "xz"],
        rows,
    )
    write_line()


def _write_reactions(solution: FeSolution) -> None:
    """Writes the force each support puts on its node along its dof."""
    rows = []
    for dof, r in zip(solution.fixed, solution.reactions, strict=True):
        node, component = divmod(dof, 2)
        rows.append([str(node + 1), COMPONENTS[component], sig(r * TO_KN, 4)])
    write_line("reactions, the support force on the node [kN]:")
    write_table(["node", "dof", "r"], rows)
