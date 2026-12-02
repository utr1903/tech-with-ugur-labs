"""Entrypoint: wiring only.

uv run app check | scope | refusals
"""

from __future__ import annotations

import argparse
import functools
import os
import sys

import httpx

from app.commands import check, refusals, scope
from app.errors import LabError
from app.hermes.client import HermesClient
from app.logging_setup import Logger, configure_logging, install_global_error_handlers
from app.mcp_client.client import list_tools
from app.settings import Settings, load_settings

APP_NAME = "harness"
_COMMANDS = {
    "check": "Health, version, model and MCP tools of the running stack.",
    "scope": "The Bedrock key reaches the configured model and no other.",
    "refusals": "Five everyday security prompts against the model.",
}


def build_parser() -> argparse.ArgumentParser:
    """Builds the CLI parser."""
    parser = argparse.ArgumentParser(prog="app")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in _COMMANDS.items():
        commands.add_parser(name, help=help_text)
    return parser


def dispatch(command: str, settings: Settings, *, log: Logger) -> None:
    """Runs one command with the clients it needs."""
    # Hermes is internal: never through the proxy. Bedrock goes through the
    # egress proxy from HTTPS_PROXY (trust_env), like the agent's own calls.
    with (
        httpx.Client(
            trust_env=False, timeout=httpx.Timeout(30.0, read=300.0)
        ) as hermes_http,
        httpx.Client(trust_env=True, timeout=300.0) as bedrock_http,
    ):
        if command == "check":
            hermes = HermesClient(
                settings.hermes_url, settings.api_key, client=hermes_http, log=log
            )
            lister = functools.partial(list_tools, log=log)
            check.run(settings, hermes=hermes, list_tools=lister, log=log)
        elif command == "scope":
            scope.run(settings, client=bedrock_http, log=log)
        else:
            refusals.run(settings, client=bedrock_http, log=log)


def main() -> int:
    """Parses argv, dispatches to a command, maps failure to an exit code."""
    log = configure_logging(app_name=APP_NAME)
    install_global_error_handlers(log)
    args = build_parser().parse_args()

    try:
        dispatch(args.command, load_settings(os.environ), log=log)
    except LabError:
        log.exception("Command failed.", command=args.command)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
