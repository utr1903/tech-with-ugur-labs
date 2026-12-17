"""Entrypoint: wiring only, the door to every step of the lecture.

uv run app <command>
"""

from __future__ import annotations

import argparse
import sys
from types import ModuleType

from app.commands import (
    break_command,
    check_isolation,
    cribdrag,
    figures,
    keys,
    listen,
    proof,
    relay,
    report,
    seal,
    send,
    verify,
)
from app.commands import open as open_command
from app.errors import LabError
from app.logging_setup import configure_logging, install_global_error_handlers
from app.output import write_line
from app.settings import load_settings

APP_NAME = "xor-one-time-pad-break"

# Each module registers its own command; the order is the lecture's.
# Every module here has `register(subparsers)`, which adds its parser.
COMMAND_MODULES: tuple[ModuleType, ...] = (
    keys,
    listen,
    relay,
    send,
    seal,
    open_command,
    break_command,
    cribdrag,
    proof,
    verify,
    report,
    figures,
    check_isolation,
)


def main() -> int:
    """Parses argv, runs the chosen command and maps failure to an exit code."""
    # Logging is configured once, before anything can fail.
    log = configure_logging(app_name=APP_NAME)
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
    # Anything else (a raw OSError, a tarfile ValueError) is a fault the
    # lab did not foresee. The steps log only at critical, so without
    # this line the reader would see nothing at all; Ctrl-C and exits
    # are not Exceptions and still pass through untouched.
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
