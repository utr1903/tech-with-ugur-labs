"""Step 5 of the lecture, `make theory`: exact counting behind both attacks.

Run as eve: pure arithmetic, no keys and no messages. Five items: the
two period theorems, the 2L rule of Berlekamp-Massey, the linear
complexity of random bits and the rate at which a gcd gives the modulus.
Items 1 to 4 each end with the check they make, computed from their own
numbers, and the step exits non-zero if one of them does not hold. Item 5
is a measurement beside a heuristic estimate, reported and never checked.
Items 1 and 2 live in `theory_counts`, items 3 to 5 in `theory_trials`.
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers
from app.commands.theory_counts import item_period, item_taps
from app.commands.theory_trials import item_gcd, item_random, item_threshold
from app.errors import VerificationError
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds `app theory` to the parser."""
    parser = subparsers.add_parser("theory", help="count what the two attacks rely on")
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Prints the five items, then fails if a check of items 1 to 4 did not hold."""
    # Pure arithmetic: no folder, key or message is read.
    del settings
    log.info("Counting...", command=args.command)
    checked = (item_period, item_taps, item_threshold, item_random)
    held = []
    for item in checked:
        held.append(item())
        write_line("")
    # Item 5 is reported only: a heuristic estimate cannot fail the step.
    item_gcd()
    write_line("")
    write_line(f"theory checks that held: {sum(held)} of {len(held)}")
    # One reader line naming the items, not a traceback of the arithmetic.
    failed = [str(i) for i, ok in enumerate(held, start=1) if not ok]
    if failed:
        raise VerificationError(f"theory check {', '.join(failed)} did not hold")
