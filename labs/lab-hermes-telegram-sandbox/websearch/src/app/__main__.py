"""Entrypoint: wiring only.

uv run app serve
"""

from __future__ import annotations

import argparse
import os
import sys

from app.commands import serve as serve_command
from app.errors import LabError
from app.logging_setup import configure_logging, install_global_error_handlers
from app.settings import load_settings

APP_NAME = "websearch"


def build_parser() -> argparse.ArgumentParser:
    """Builds the CLI parser."""
    parser = argparse.ArgumentParser(prog="app")
    parser.add_subparsers(dest="command", required=True).add_parser(
        "serve", help="Run the MCP server."
    )
    return parser


def main() -> int:
    """Parses argv, dispatches to a command, maps failure to an exit code."""
    log = configure_logging(app_name=APP_NAME)
    install_global_error_handlers(log)
    args = build_parser().parse_args()

    try:
        settings = load_settings(os.environ)
        serve_command.run(settings, log=log)
    except LabError:
        log.exception("Command failed.", command=args.command)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
