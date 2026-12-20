"""Lecture: convergence rates: the study printed, error tables and measured slopes.

app converge
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers, heading
from app.commands.solve_format import write_table
from app.logging_setup import Logger
from app.numeric.shape import DEGREE_NAMES
from app.output import write_line
from app.settings import Settings
from app.study.converge import Study, slope, studies


def register(subparsers: Subparsers) -> None:
    """Adds the `converge` command to the entrypoint's parser."""
    parser = subparsers.add_parser(
        "converge", help="Measure how the error falls as the mesh is refined"
    )
    parser.set_defaults(run=run)


def run(_args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Prints every study: the error table, then the slopes or the rounding level."""
    log.info("Running the convergence study.", output_dir=str(settings.output_dir))
    write_line(
        "Errors are relative: each is divided by the same norm of u "
        "(its L2 norm, its energy norm, or its largest value)."
    )
    write_line()
    for study in studies():
        kind = DEGREE_NAMES[study.order]
        heading(f"{study.case.name}, {kind} elements (p = {study.order})")
        write_table(
            ["elements", "L2", "energy", "nodal"],
            [
                [
                    str(r.elements),
                    f"{r.errors.l2:.3e}",
                    f"{r.errors.energy:.3e}",
                    f"{r.errors.nodal:.3e}",
                ]
                for r in study.results
            ],
        )
        _write_rates(study)
        write_line()


def _write_rates(study: Study) -> None:
    """Writes the last two meshes' slopes beside the theory, or the rounding level."""
    if study.contained:
        largest = max(
            max(r.errors.l2, r.errors.energy, r.errors.nodal) for r in study.results
        )
        write_line(
            f"u is in the element space: largest relative error {largest:.1e} "
            "over all meshes"
        )
        return
    first, last = study.results[-2:]
    coarse, fine = first.errors, last.errors
    p = study.order
    span = f"{first.elements} → {last.elements} elements"
    write_line(
        f"slope of the L2 error, {span}: "
        f"{slope(coarse.l2, fine.l2):.3f} (theory {p + 1})"
    )
    write_line(
        f"slope of the energy error, {span}: "
        f"{slope(coarse.energy, fine.energy):.3f} (theory {p})"
    )
