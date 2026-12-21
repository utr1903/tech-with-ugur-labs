"""Entrypoint: wiring only, the door to every step of the lecture.

uv run app <command>
"""

from __future__ import annotations

import argparse
import sys
from types import ModuleType

from app.commands import check as check_command
from app.commands import converge as converge_command
from app.commands import derive as derive_command
from app.commands import figures as figures_command
from app.commands import locking as locking_command
from app.commands import solve as solve_command
from app.commands import tour as tour_command
from app.errors import LabError, SettingsError
from app.logging_setup import configure_logging, install_global_error_handlers
from app.output import write_line
from app.settings import load_settings

APP_NAME = "plane-elasticity-finite-elements"

# Each module registers its own command; the order is the lecture's.
COMMAND_MODULES: tuple[ModuleType, ...] = (
    tour_command,
    derive_command,
    solve_command,
    converge_command,
    locking_command,
    check_command,
    figures_command,
)


def main() -> int:
    """Parses argv, runs the chosen command and maps failure to an exit code."""
    # Logging is configured once, before anything else can fail. A level
    # it cannot use is the one failure with no log to write to, so the
    # reader gets the one plain line alone.
    try:
        log = configure_logging(app_name=APP_NAME)
    except SettingsError as err:
        write_line(f"The lab cannot start: {err}")
        return 1
    install_global_error_handlers(log)

    # One sub-command per lecture step.
    parser = argparse.ArgumentParser(prog="app")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for module in COMMAND_MODULES:
        module.register(subparsers)
    args = parser.parse_args()

    # The only place an exception becomes an exit code: the reader sees
    # one plain line and the log keeps the structured detail.
    try:
        args.run(args, settings=load_settings(), log=log)
    except LabError as err:
        log.exception("Command failed.", command=args.command)
        write_line(f"The command '{args.command}' failed: {err}")
        return 1
    # Anything else is a fault the lab did not foresee. The steps log
    # only at critical, so without this line the reader would see
    # nothing at all; Ctrl-C and exits are not Exceptions and still
    # pass through untouched.
    except Exception as err:
        log.exception("Command failed unexpectedly.", command=args.command)
        write_line(
            f"The command '{args.command}' failed unexpectedly "
            f"({type(err).__name__}: {err}). Rerun with LOG_LEVEL=info to see the log."
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
