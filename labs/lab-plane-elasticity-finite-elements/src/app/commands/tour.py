"""Lecture: the tour: every case on both elements, its nodes and its checks.

app tour
"""

from __future__ import annotations

import argparse

from app.cases import CASE_NAMES, build_problem
from app.checks.link import check_link
from app.checks.model import line_of
from app.checks.runner import case_checks
from app.commands.render import Subparsers, heading
from app.commands.solve_format import TO_MM, sig
from app.key import shifted_exact
from app.logging_setup import Logger
from app.numeric.solve import FeSolution, solve_problem
from app.output import write_line
from app.settings import Settings
from app.study.rates import ELEMENTS

TITLES = {
    "patch": "patch: a linear field on a distorted mesh, reproduced exactly",
    "cantilever-end-moment": "cantilever-end-moment: pure bending, L = 1 m",
    "cantilever-end-shear": "cantilever-end-shear: a deep cantilever, L = h = 0.1 m",
}
# The patch nodes shown: three of its four interior nodes (0-based).
PATCH_NODES = (4, 5, 6)


def register(subparsers: Subparsers) -> None:
    """Adds the `tour` command to the entrypoint's parser."""
    parser = subparsers.add_parser(
        "tour", help="Every case on both elements, its nodes and its checks"
    )
    parser.set_defaults(run=run)


def shown_nodes(solution: FeSolution) -> tuple[int, ...]:
    """Three nodes: interior ones of the patch; tip top, middle, bottom otherwise."""
    mesh = solution.problem.mesh
    if not mesh.sides:
        return PATCH_NODES
    tip = mesh.sides["tip"]
    return tip[0][0], tip[len(tip) // 2][0], tip[-1][1]


def _write_nodes(solution: FeSolution) -> None:
    """Three lines: u_h and w_h at a node beside the exact field, shifted."""
    mesh = solution.problem.mesh
    exact = shifted_exact(solution)
    for a in shown_nodes(solution):
        x, z = mesh.nodes[a, 0], mesh.nodes[a, 1]
        d = solution.displacements
        write_line(
            f"  node {a + 1} (x = {sig(x, 3)} m, z = {sig(z, 3)} m) [mm]: "
            f"u_h = {sig(d[2 * a] * TO_MM, 6)}, u = {sig(exact.u(x, z) * TO_MM, 6)}; "
            f"w_h = {sig(d[2 * a + 1] * TO_MM, 6)}, "
            f"w = {sig(exact.w(x, z) * TO_MM, 6)}"
        )


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Prints, per case and element on the default mesh, nodes then check lines."""
    del args
    log.info("Touring.", output_dir=str(settings.output_dir))
    for case in CASE_NAMES:
        heading(TITLES[case])
        for element in ELEMENTS:
            solution = solve_problem(build_problem(case, element, None), log=log)
            write_line(f"{case}, {element}: nodes against the exact field")
            _write_nodes(solution)
            write_line("checks:")
            for result in case_checks(solution):
                write_line(f"  {line_of(result)}")
            write_line()
        if case == "cantilever-end-shear":
            write_line("the link to part 1:")
            for result in check_link():
                write_line(f"  {line_of(result)}")
            write_line()
    write_line("The rates, the energy ladders and locking: run `make check`.")
