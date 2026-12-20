"""The tour: every case solved on 4 linear and 2 quadratic elements.

app tour
"""

from __future__ import annotations

import argparse

from app.checks.model import line_of
from app.checks.runner import checks_at
from app.commands.render import Subparsers, heading
from app.commands.solve import write_displacements, write_reactions
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.study.converge import Study, studies

# The meshes of the tour: (degree, number of elements).
TOUR_MESHES = ((1, 4), (2, 2))


def register(subparsers: Subparsers) -> None:
    """Adds the `tour` command to the entrypoint's parser."""
    parser = subparsers.add_parser("tour", help="Show every case on two small meshes")
    parser.set_defaults(run=run)


def _write_mesh(study: Study, elements: int) -> None:
    """One mesh: u_h and the reactions against the key, then that mesh's checks."""
    kind = "linear" if study.order == 1 else "quadratic"
    write_line(f"{elements} {kind} elements:")
    solution = next(r.solution for r in study.results if r.elements == elements)
    write_displacements(solution)
    write_line()
    write_reactions(solution)
    write_line()
    write_line("checks:")
    for result in checks_at(study, elements):
        write_line(f"  {line_of(result)}")
    write_line()


def run(_args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Prints, per case, the two tour meshes with their values and check lines."""
    log.info("Touring.", output_dir=str(settings.output_dir))
    cases = dict.fromkeys(study.case.name for study in studies())
    for name in cases:
        of_case = [study for study in studies() if study.case.name == name]
        heading(of_case[0].case.title)
        for study in of_case:
            for order, elements in TOUR_MESHES:
                if study.order == order:
                    _write_mesh(study, elements)
