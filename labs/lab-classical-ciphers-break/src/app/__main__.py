"""Entrypoint: wiring only, the door to every step of the lecture.

uv run app <command>
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable

from app.errors import LabError
from app.logging_setup import Logger, configure_logging, install_global_error_handlers
from app.output import write_line

APP_NAME = "classical-ciphers-break"

# Each lecture step registers its command here by name.
COMMANDS: dict[str, Callable[[Logger], None]] = {}


def main() -> int:
    """Parses argv, runs the chosen command and maps failure to an exit code."""
    # Logging is configured once, before anything can fail.
    log = configure_logging(app_name=APP_NAME)
    install_global_error_handlers(log)

    # One sub-command per lecture step.
    parser = argparse.ArgumentParser(prog="app")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in COMMANDS:
        subparsers.add_parser(name)
    args = parser.parse_args()

    # The only place an exception becomes an exit code: the reader sees
    # one plain line and the log keeps the structured detail.
    try:
        COMMANDS[args.command](log)
    except LabError as err:
        log.exception("Command failed.", command=args.command)
        write_line(f"The command '{args.command}' failed: {err}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
