"""Lists the load cases the lecture solves.

One line per case: its name, two spaces, the theories it is solved in.
"""

from __future__ import annotations

import argparse

from app.cases.catalogue import CASES, theories_of
from app.commands.render import Subparsers
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds the `cases` command to the entrypoint's parser."""
    parser = subparsers.add_parser("cases", help="List the load cases")
    parser.set_defaults(run=run)


def run(_args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Prints `name  theory,theory` for every case."""
    log.info("Listing cases.", output_dir=str(settings.output_dir), cases=len(CASES))
    for case in CASES:
        write_line(f"{case.name}  {','.join(theories_of(case))}")
