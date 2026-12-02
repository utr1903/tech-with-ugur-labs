"""Entrypoint: wiring only.

uv run app check | scope | refusals | agent | coding | isolation-agent
         | ssrf | egress-log
"""

from __future__ import annotations

import argparse
import functools
import os
import sys
from collections.abc import Callable

import httpx

from app.commands import (
    agent,
    check,
    coding,
    egress_log,
    isolation_agent,
    refusals,
    scope,
    ssrf,
)
from app.errors import LabError
from app.hermes.client import HermesClient
from app.logging_setup import Logger, configure_logging, install_global_error_handlers
from app.mcp_client.client import call_tool, list_tools
from app.settings import Settings, load_settings

APP_NAME = "harness"
_COMMANDS = {
    "check": "Health, version, model and MCP tools of the running stack.",
    "scope": "The Bedrock key reaches the configured model and no other.",
    "refusals": "Five everyday security prompts against the model.",
    "agent": "The agent searches the web and reads a page through the MCP server.",
    "coding": "The agent writes and runs code in its terminal.",
    "isolation-agent": "The agent runs the isolation probe in its own terminal.",
    "ssrf": "read_url refuses internal targets and reads public pages.",
    "egress-log": "The proxy only ever let traffic out to the allowlist.",
}


def build_parser() -> argparse.ArgumentParser:
    """Builds the CLI parser."""
    parser = argparse.ArgumentParser(prog="app")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in _COMMANDS.items():
        sub = commands.add_parser(name, help=help_text, description=help_text)
        if name == "isolation-agent":
            sub.epilog = (
                "Without --probe-port the three host-reachability checks are "
                "skipped and not required (scripts/isolation.sh runs a host "
                "listener and passes all three)."
            )
            sub.add_argument("--probe-port", help="port of a TCP listener on the host")
            sub.add_argument("--gateway-ip", help="the Docker network gateway address")
            sub.add_argument("--lan-ip", help="the host's LAN address")
            sub.add_argument(
                "--telegram-ip",
                help="an address of api.telegram.org, for the bare-IP proxy "
                "check (without it the probe uses 1.1.1.1)",
            )
    return parser


def probe_env(args: argparse.Namespace) -> dict[str, str]:
    """The probe's environment from the isolation-agent arguments that are set."""
    values = {
        "PROBE_PORT": args.probe_port,
        "GATEWAY_IP": args.gateway_ip,
        "LAN_IP": args.lan_ip,
        "TELEGRAM_IP": args.telegram_ip,
    }
    return {key: value for key, value in values.items() if value}


def dispatch(args: argparse.Namespace, settings: Settings, *, log: Logger) -> None:
    """Runs one command with the clients it needs."""
    # Hermes is internal: never through the proxy. Bedrock goes through the
    # egress proxy from HTTPS_PROXY (trust_env), like the agent's own calls.
    with (
        httpx.Client(
            trust_env=False, timeout=httpx.Timeout(30.0, read=300.0)
        ) as hermes_http,
        httpx.Client(trust_env=True, timeout=300.0) as bedrock_http,
    ):
        hermes = HermesClient(
            settings.hermes_url, settings.api_key, client=hermes_http, log=log
        )
        runners: dict[str, Callable[[], None]] = {
            "check": lambda: check.run(
                settings,
                hermes=hermes,
                list_tools=functools.partial(list_tools, log=log),
                log=log,
            ),
            "scope": lambda: scope.run(settings, client=bedrock_http, log=log),
            "refusals": lambda: refusals.run(settings, client=bedrock_http, log=log),
            "agent": lambda: agent.run(hermes=hermes, log=log),
            "coding": lambda: coding.run(hermes=hermes, log=log),
            "isolation-agent": lambda: isolation_agent.run(
                probe_env(args), hermes=hermes, log=log
            ),
            "ssrf": lambda: ssrf.run(
                settings, call_tool=functools.partial(call_tool, log=log), log=log
            ),
            "egress-log": lambda: egress_log.run(settings, log=log),
        }
        runners[args.command]()


def main() -> int:
    """Parses argv, dispatches to a command, maps failure to an exit code."""
    log = configure_logging(app_name=APP_NAME)
    install_global_error_handlers(log)
    args = build_parser().parse_args()

    try:
        dispatch(args, load_settings(os.environ), log=log)
    except LabError:
        log.exception("Command failed.", command=args.command)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
