"""Eve's side of the lecture: `app break <target>` picks the attack.

Each target reads what Eve may see, the capture or the disk images, and
leaves a finding. This module only chooses which attack to run.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable

from app.commands.break_control import break_control_target
from app.commands.break_disk import break_disk_target
from app.commands.break_lcg import break_lcg_secret_target, break_lcg_target
from app.commands.break_lfsr import break_lfsr_target
from app.commands.render import Subparsers
from app.logging_setup import Logger
from app.settings import Settings

# Each target maps to the function that runs it; one row per attack of the lecture.
ATTACKS: dict[str, Callable[[Settings, Logger], None]] = {
    "lcg": break_lcg_target,
    "lcg-secret": break_lcg_secret_target,
    "lfsr": break_lfsr_target,
    "disk": break_disk_target,
    "control": break_control_target,
}


def register(subparsers: Subparsers) -> None:
    """Adds `app break <target>` to the parser."""
    parser = subparsers.add_parser("break", help="break captured traffic or a disk")
    parser.add_argument("target", choices=tuple(ATTACKS))
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Runs the attack named by `args.target`."""
    log.info("Breaking...", target=args.target)
    ATTACKS[args.target](settings, log)
