"""Lists the load cases the lecture solves.

Placeholder until the cases exist; it already has the shape every
command has: `register` adds the parser, `run` does the work.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds the `cases` command to the entrypoint's parser."""
    parser = subparsers.add_parser("cases", help="List the load cases")
    parser.set_defaults(run=run)


def run(_args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Prints the case list."""
    log.info("Listing cases.", output_dir=str(settings.output_dir))
    write_line("No cases are defined yet.")
