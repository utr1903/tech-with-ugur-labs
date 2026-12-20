"""Lecture: assembly, supports and reactions, Cholesky: one solve printed in full.

app solve [CASE] [--elements N] [--order P]
"""

from __future__ import annotations

import argparse

from app.cases import CASE_NAMES, case_named
from app.commands.render import Subparsers, heading, labelled
from app.commands.solve_format import (
    MOST_ELEMENTS_SHOWN,
    MOST_UNKNOWNS_SHOWN,
    eng,
    write_matrix,
    write_skipped,
    write_table,
)
from app.errors import CaseError
from app.key import exact_n, exact_u
from app.logging_setup import Logger
from app.numeric.element import element_stiffness
from app.numeric.recover import force_at
from app.numeric.shape import DEGREE_NAMES
from app.numeric.solve import MOST_ELEMENTS, FeSolution, solve_case
from app.output import write_line
from app.settings import Settings

# Newtons to kilonewtons, metres to millimetres, N/m to kN/mm.
TO_KN = 1e-3
TO_MM = 1e3
TO_KN_PER_MM = 1e-6


def register(subparsers: Subparsers) -> None:
    """Adds the `solve` command to the entrypoint's parser."""
    parser = subparsers.add_parser("solve", help="Solve one case and print every step")
    parser.add_argument("case", nargs="?", help="a case name; none lists them")
    parser.add_argument("--elements", default="4", help="number of elements, 1 to 1024")
    parser.add_argument("--order", default="1", help="element degree, 1 or 2")
    parser.set_defaults(run=run)


def _whole(text: str, name: str, low: int, high: int) -> int:
    """`text` as an integer between `low` and `high`, or a CaseError naming both."""
    try:
        value = int(text)
    except ValueError:
        value = low - 1
    if not low <= value <= high:
        if high == 2:
            raise CaseError(f"{name} must be 1 or 2, not {text!r}")
        raise CaseError(
            f"{name} must be a whole number from {low} to {high}, not {text!r}"
        )
    return value


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Lists the cases, or solves one and prints each step of the solve."""
    if args.case is None:
        write_line("Cases (name one after `solve`):")
        for name in CASE_NAMES:
            write_line(name)
        return
    case = case_named(args.case)
    elements = _whole(args.elements, "ELEMENTS", 1, MOST_ELEMENTS)
    order = _whole(args.order, "ORDER", 1, 2)
    log.info("Solving one case.", case=case.name, output_dir=str(settings.output_dir))
    solution = solve_case(case, elements=elements, order=order, log=log)
    _write_mesh(solution)
    _write_matrices(solution)
    write_displacements(solution)
    _write_forces(solution)
    write_reactions(solution)


def _write_mesh(solution: FeSolution) -> None:
    """Writes the mesh, the Gauss rule and the number of unknowns."""
    case, mesh = solution.case, solution.mesh
    kind = DEGREE_NAMES[mesh.order]
    heading(f"{case.name}: {case.title}")
    labelled(
        "mesh",
        f"{len(mesh.elements)} {kind} elements, {len(mesh.nodes)} nodes",
        width=10,
    )
    labelled(
        "rule", f"{len(solution.rule.points)}-point Gauss rule per element", width=10
    )
    labelled("unknowns", f"{len(solution.partition.free)}", width=10)
    write_line()


def _write_matrices(solution: FeSolution) -> None:
    """Writes k_e, K and C when small, otherwise says they are skipped."""
    mesh = solution.mesh
    if len(mesh.elements) <= MOST_ELEMENTS_SHOWN:
        for number, nodes in enumerate(mesh.elements, start=1):
            x_left, x_right = float(mesh.nodes[nodes[0]]), float(mesh.nodes[nodes[-1]])
            k_e = element_stiffness(
                x_left, x_right, mesh.order, solution.case.stiffness, solution.rule
            )
            write_matrix(f"k_e of element {number} [kN/mm]:", k_e, scale=TO_KN_PER_MM)
    else:
        write_line(
            f"k_e: not printed, {len(mesh.elements)} elements "
            f"(shown up to {MOST_ELEMENTS_SHOWN})"
        )
    if len(solution.partition.free) <= MOST_UNKNOWNS_SHOWN:
        write_matrix("K [kN/mm]:", solution.stiffness_matrix, scale=TO_KN_PER_MM)
        # C of the free block: its entries carry the unit sqrt(kN/mm).
        write_matrix("C [sqrt(kN/mm)]:", solution.factor, scale=TO_KN_PER_MM**0.5)
    else:
        write_skipped("K", solution.stiffness_matrix)
        write_skipped("C", solution.factor)
    write_line()


def write_displacements(solution: FeSolution) -> None:
    """Writes u_h at every node beside the exact u of the key."""
    case, mesh = solution.case, solution.mesh
    u = exact_u(case)
    rows = []
    for index, x in enumerate(mesh.nodes):
        found = float(solution.displacements[index]) * TO_MM
        exact = u(float(x)) * TO_MM
        rows.append(
            [
                str(index + 1),
                f"{float(x):.4g}",
                eng(found),
                eng(exact),
                eng(found - exact),
            ]
        )
    write_line("displacements u_h at the nodes, against the key [mm]:")
    write_table(["node", "x [m]", "u_h", "key", "u_h - key"], rows)
    write_line()


def _write_forces(solution: FeSolution) -> None:
    """Writes N_h at each element's midpoint beside the key there."""
    case, mesh = solution.case, solution.mesh
    n = exact_n(case)
    rows = []
    for number in range(len(mesh.elements)):
        nodes = mesh.elements[number]
        x_mid = (float(mesh.nodes[nodes[0]]) + float(mesh.nodes[nodes[-1]])) / 2
        found = (
            force_at(mesh, solution.displacements, number, 0.0, case.stiffness) * TO_KN
        )
        exact = n(x_mid) * TO_KN
        rows.append(
            [
                str(number + 1),
                f"{x_mid:.4g}",
                eng(found),
                eng(exact),
                eng(found - exact),
            ]
        )
    write_line("normal force N_h at each element midpoint, against the key [kN]:")
    write_table(["element", "x [m]", "N_h", "key", "N_h - key"], rows)
    write_line()


def write_reactions(solution: FeSolution) -> None:
    """Writes the support forces beside the key's N(0) and -N(L)."""
    case = solution.case
    n = exact_n(case)
    exact = {"R0": n(0.0), "RL": -n(case.length)}
    rows = []
    for name, found in solution.reactions.items():
        rows.append([name, eng(found * TO_KN), eng(exact[name] * TO_KN)])
    write_line("reactions, against the key [kN]:")
    write_table(["", "found", "key"], rows)
