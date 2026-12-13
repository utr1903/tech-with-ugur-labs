"""`make verify`: does the system work, did each break succeed, did the control hold?

Run as the verifier, the one role that sees the pads and Eve's
findings together. Prints one row per check, grouped as works, breaks,
control and theory, and fails if any check failed.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers
from app.errors import VerificationError
from app.logging_setup import Logger
from app.settings import Settings
from app.verify.report import write_verdicts
from app.verify.session import run_checks


def register(subparsers: Subparsers) -> None:
    """Adds `app verify` to the parser."""
    parser = subparsers.add_parser(
        "verify", help="check every break against the real pads"
    )
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Runs every check, prints the table and fails if any check failed."""
    log.info("Verifying...", command=args.command)
    checks = run_checks(settings, log=log)
    failed = write_verdicts(checks)
    # The table above is the reader's explanation; the error only sets
    # the exit code.
    if failed:
        raise VerificationError(f"{failed} of {len(checks)} checks failed")
