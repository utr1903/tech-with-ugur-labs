"""Lecture: shear locking: the tip deflection ratio of a one-row cantilever.

app locking
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers, heading
from app.commands.solve_format import sig, write_table
from app.logging_setup import Logger
from app.settings import Settings
from app.study.locking import CASE, locking_table


def register(subparsers: Subparsers) -> None:
    """Adds the `locking` command to the entrypoint's parser."""
    parser = subparsers.add_parser(
        "locking", help="Tip deflection ratio against the locking formula"
    )
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Prints the locking table: r, n_x, zeta for Q4, predicted, difference, T3."""
    del args
    log.info("Measuring locking.", output_dir=str(settings.output_dir))
    heading(f"{CASE}: one row of elements, tip deflection over the exact")
    rows = [
        [
            sig(row.ratio, 4),
            str(row.elements),
            f"{row.q4:.10f}",
            f"{row.predicted:.10f}",
            f"{row.q4 - row.predicted:.2e}",
            f"{row.t3:.6f}",
        ]
        for row in locking_table(log=log)
    ]
    write_table(
        ["r", "n_x", "zeta Q4", "zeta predicted", "difference", "zeta T3"], rows
    )
