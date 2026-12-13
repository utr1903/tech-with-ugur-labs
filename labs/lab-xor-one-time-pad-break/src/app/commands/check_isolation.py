"""`make isolation`, the cast table checked: does Compose keep Eve in the dark?

Reads `docker compose config --format json` on standard input and
prints one PASS/FAIL line per wall, failing if any wall has a hole.
"""

from __future__ import annotations

import argparse
import json
import sys

from app.commands.render import Subparsers
from app.errors import VerificationError
from app.logging_setup import Logger
from app.settings import Settings
from app.verify.checks import Check
from app.verify.isolation import check_isolation
from app.verify.report import write_table


def register(subparsers: Subparsers) -> None:
    """Adds `app check-isolation` to the parser."""
    parser = subparsers.add_parser(
        "check-isolation", help="audit the rendered Compose configuration"
    )
    parser.set_defaults(run=run)


def _audit(text: str) -> tuple[Check, ...]:
    """Audits the JSON text of a rendered configuration."""
    # Text that is not JSON, or JSON that is not an object, cannot be
    # audited, and an audit that cannot run must fail.
    try:
        config = json.loads(text)
    except json.JSONDecodeError as err:
        return (Check("compose-config", False, f"input is not JSON: {err.msg}"),)
    if not isinstance(config, dict):
        return (Check("compose-config", False, "input is not a JSON object"),)
    return check_isolation(config)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Audits the configuration on stdin and fails if any wall has a hole."""
    # Every command is called with settings; this audit reads standard
    # input instead and needs no folder.
    del settings
    log.info("Checking isolation...", command=args.command)
    checks = _audit(sys.stdin.read())
    failed = write_table(checks)
    if failed:
        raise VerificationError(f"{failed} of {len(checks)} isolation checks failed")
