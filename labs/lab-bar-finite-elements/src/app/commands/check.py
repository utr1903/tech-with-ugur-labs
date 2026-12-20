"""Lecture: the checks: every check printed with its value and its limit.

app check
"""

from __future__ import annotations

import argparse

from app.checks.model import line_of
from app.checks.runner import run_checks
from app.commands.render import Subparsers
from app.errors import CheckError
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.study.converge import studies


def register(subparsers: Subparsers) -> None:
    """Adds the `check` command to the entrypoint's parser."""
    parser = subparsers.add_parser("check", help="Run every check on every study")
    parser.set_defaults(run=run)


def run(_args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Prints one line per check result, then how many held; fails if any did not."""
    log.info("Checking.", output_dir=str(settings.output_dir))
    results = run_checks(studies())
    for result in results:
        write_line(line_of(result))
    held = sum(result.passed for result in results)
    write_line(f"{held} of {len(results)} checks passed")
    if held != len(results):
        raise CheckError(f"{len(results) - held} of {len(results)} checks do not hold")
