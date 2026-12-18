"""Writes the answer key: every exact solution as plain Python functions.

app key
"""

from __future__ import annotations

import argparse

from app.cases.catalogue import all_solutions
from app.commands.render import Subparsers
from app.key.export import write_key
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds the `key` command to the entrypoint's parser."""
    parser = subparsers.add_parser(
        "key", help="Write the exact solutions as plain Python functions"
    )
    parser.set_defaults(run=run)


def run(_args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Writes the package into the output folder and names each file."""
    directory = settings.output_dir / "answer_key"
    log.info("Exporting the answer key.", directory=str(directory))
    paths = write_key(all_solutions(log=log), directory, log=log)
    write_line(f"Wrote {len(paths)} files to {directory}")
    for path in paths:
        write_line(f"  {path.name}")
