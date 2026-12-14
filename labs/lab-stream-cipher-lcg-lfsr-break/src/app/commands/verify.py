"""`make verify`: Eve's findings compared with the truth, row by row.

Run as the verifier, the one role that holds the keys, alice's sent
record and the sample folder as well as Eve's findings. Prints a table
per target (what was compared, the true value, Eve's, whether they
match) and the totals, and exits non-zero unless something was compared
and every row matched.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers
from app.errors import VerificationError
from app.logging_setup import Logger
from app.settings import Settings
from app.verify.report import write_report
from app.verify.session import INPUTS_ROW, verify_all


def register(subparsers: Subparsers) -> None:
    """Adds `app verify` to the parser."""
    parser = subparsers.add_parser(
        "verify", help="compare Eve's findings with the real keys and messages"
    )
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Compares every finding, prints the tables, fails unless all rows match."""
    log.info("Verifying...", command=args.command)
    report = verify_all(settings, log=log)
    # Nothing to compare is one reader line, not an empty table.
    if not report.ran:
        raise VerificationError(
            "no findings to compare yet: run a break first, such as `make break-lcg`"
        )
    write_report(report)
    # A target whose truth could not be read is not a mismatch of values:
    # the closing line names the problem (which names the step to run).
    unreadable = [c for c in report.checks if c.name == INPUTS_ROW and not c.passed]
    if unreadable:
        raise VerificationError(
            "; ".join(
                f"the {c.target} finding could not be compared: {c.found}"
                for c in unreadable
            )
        )
    # The tables are the reader's explanation; this only sets the exit code.
    if not report.all_matched:
        unmatched = len(report.checks) - report.passed
        raise VerificationError(
            f"{unmatched} of {len(report.checks)} rows did not match"
        )
