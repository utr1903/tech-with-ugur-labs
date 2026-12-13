"""Eve's side of steps 1 to 5: `app break <target>` picks the attack.

Each target reads what Eve may see, the capture or the disk images, and
leaves a finding. This module only chooses which attack to run.
"""

from __future__ import annotations

import argparse

from app.commands.break_disk import break_disk_target
from app.commands.break_letters import break_caesar, break_substitution_target
from app.commands.break_vigenere import break_vigenere_target
from app.commands.render import Subparsers
from app.logging_setup import Logger
from app.settings import Settings

TARGETS = ("caesar", "substitution", "vigenere", "control", "disk")


def register(subparsers: Subparsers) -> None:
    """Adds `app break <target>` to the parser."""
    parser = subparsers.add_parser("break", help="break captured traffic or a disk")
    parser.add_argument("target", choices=TARGETS)
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Runs the attack named by `args.target`."""
    target: str = args.target
    # Each target needs different input and a different attack, so the
    # name picks one; `control` shares the Vigenere attack on purpose, to
    # show it fails on a one-time key.
    if target == "caesar":
        break_caesar(settings, log)
    elif target == "substitution":
        break_substitution_target(settings, log)
    elif target == "disk":
        break_disk_target(settings, log)
    else:
        break_vigenere_target(target, settings, log)
