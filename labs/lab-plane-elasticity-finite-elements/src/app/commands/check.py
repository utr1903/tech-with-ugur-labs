"""Lecture: the checks: every check printed with its value and its limit.

app check
"""

from __future__ import annotations

import argparse

from app.checks.model import held_count, line_of, summary_of
from app.checks.runner import run_checks
from app.commands.render import Subparsers
from app.errors import CheckError
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds the `check` command to the entrypoint's parser."""
    parser = subparsers.add_parser("check", help="Run all eight checks")
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Prints one line per check result, then how many held; fails if any did not.

    Only lines held to a limit are counted; a line printed without one
    (the T3 locking ratios) can never fail the step.
    """
    del args
    log.info("Checking.", output_dir=str(settings.output_dir))
    results = run_checks(log=log)
    for result in results:
        write_line(line_of(result))
    write_line(summary_of(results))
    held, limited = held_count(results)
    if held != limited:
        raise CheckError(f"{limited - held} of {limited} checks do not hold")
