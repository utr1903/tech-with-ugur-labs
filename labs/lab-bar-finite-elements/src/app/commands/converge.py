"""Step 12, the convergence study printed: error tables and measured slopes.

app converge
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers, heading
from app.commands.solve_format import write_table
from app.logging_setup import Logger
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
    for study in studies():
        kind = "linear" if study.order == 1 else "quadratic"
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
    """Writes the 32 -> 64 slopes beside the theory, or the rounding level."""
    if study.contained:
        largest = max(
            max(r.errors.l2, r.errors.energy, r.errors.nodal) for r in study.results
        )
        write_line(
            f"u is in the element space: largest relative error {largest:.1e} "
            "over all meshes"
        )
        return
    coarse, fine = study.results[-2].errors, study.results[-1].errors
    p = study.order
    write_line(
        f"slope of the L2 error, 32 → 64 elements: "
        f"{slope(coarse.l2, fine.l2):.3f} (theory {p + 1})"
    )
    write_line(
        f"slope of the energy error, 32 → 64 elements: "
        f"{slope(coarse.energy, fine.energy):.3f} (theory {p})"
    )
