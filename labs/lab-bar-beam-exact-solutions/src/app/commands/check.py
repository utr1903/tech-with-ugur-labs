"""Runs every check on every solution and counts the ones that hold.

app check
"""

from __future__ import annotations

import argparse

from app.checks.model import CheckLine
from app.checks.runner import check_all
from app.commands.render import Subparsers, heading, labelled
from app.errors import CheckError
from app.logging_setup import Logger
from app.output import write_line
from app.render.shown import heading_of
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds the `check` command to the entrypoint's parser."""
    parser = subparsers.add_parser("check", help="Run every check on every solution")
    parser.set_defaults(run=run)


def statement(line: CheckLine) -> str:
    """The computed statement of one line, marked when it does not hold."""
    text = f"{line.detail}: {line.value}"
    return text if line.passed else f"{text}  (does not hold)"


def run(_args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Prints each solution's check lines, then how many held."""
    log.info("Checking.", output_dir=str(settings.output_dir))
    total = 0
    held = 0
    for case, solution, lines in check_all(log=log):
        heading(heading_of(case, solution))
        for line in lines:
            labelled(line.check, statement(line))
        write_line()
        total += len(lines)
        held += sum(line.passed for line in lines)
    write_line(f"{held} of {total} checks passed")
    if held != total:
        raise CheckError(f"{total - held} of {total} checks do not hold")
