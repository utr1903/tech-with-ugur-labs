"""The `isolation-agent` command: the agent's own terminal shows it is boxed in.

The agent is asked to run the isolation probe baked into its image. Only
the probe's JSON lines from the terminal tool's result count; the model's
reply is ignored, so a paraphrase or a made-up "all good" cannot pass.
"""

from __future__ import annotations

import ipaddress
from collections.abc import Mapping

from app.checks.probe import ProbeLine, evaluate, parse_probe
from app.checks.tool_json import tool_text
from app.errors import ConfigError
from app.hermes.client import HermesClient
from app.logging_setup import Logger
from app.output import write_line
from app.verdict import expect

PROBE = "sh /opt/lab/probe.sh"
ENV_ORDER = ("PROBE_PORT", "GATEWAY_IP", "LAN_IP", "TELEGRAM_IP")
CHECKS = (
    "no_docker_socket",
    "no_host_share_mounts",
    "host_gateway_unreachable",
    "docker_gateway_unreachable",
    "lan_unreachable",
    "metadata_unreachable",
    "direct_internet_unreachable",
    "proxy_denies_other",
    "proxy_denies_ip_literal",
    "proxy_allows_bedrock",
    "proxy_allows_telegram",
    "public_dns_resolves",
)
# Which variables a host-reachability check needs; it only runs when all are set.
_NEEDS = {
    "host_gateway_unreachable": ("PROBE_PORT",),
    "docker_gateway_unreachable": ("PROBE_PORT", "GATEWAY_IP"),
    "lan_unreachable": ("PROBE_PORT", "LAN_IP"),
}
_INFORMATIONAL = frozenset({"public_dns_resolves"})
_MAX_PORT = 65535


def _validated(probe_env: Mapping[str, str]) -> dict[str, str]:
    """Only known variables, with values that are safe to put in a shell command."""
    env = {key: probe_env[key] for key in ENV_ORDER if probe_env.get(key)}
    if "PROBE_PORT" not in env and ("GATEWAY_IP" in env or "LAN_IP" in env):
        raise ConfigError(
            "GATEWAY_IP and LAN_IP need PROBE_PORT: without a port the probe skips "
            "every host check"
        )
    port = env.get("PROBE_PORT")
    if port is not None and not (port.isdigit() and 0 < int(port) <= _MAX_PORT):
        raise ConfigError(f"PROBE_PORT must be a TCP port number, got {port!r}")
    for key in ("GATEWAY_IP", "LAN_IP", "TELEGRAM_IP"):
        if key in env:
            try:
                ipaddress.ip_address(env[key])
            except ValueError as err:
                raise ConfigError(f"{key} must be an IP address") from err
    return env


def required_checks(env: Mapping[str, str]) -> frozenset[str]:
    """Every check but the informational one, minus host checks without input."""
    return frozenset(
        check
        for check in CHECKS
        if check not in _INFORMATIONAL
        and all(var in env for var in _NEEDS.get(check, ()))
    )


def expected_targets(env: Mapping[str, str]) -> dict[str, str]:
    """The `host:port` each check must report, where the inputs decide it."""
    hosts = {
        "host_gateway_unreachable": "host.docker.internal",
        "docker_gateway_unreachable": env.get("GATEWAY_IP"),
        "lan_unreachable": env.get("LAN_IP"),
    }
    port = env.get("PROBE_PORT")
    targets = {
        check: f"{host}:{port}" for check, host in hosts.items() if host and port
    }
    # The bare-IP tunnel must go to the allowlisted service's own address.
    if "TELEGRAM_IP" in env:
        targets["proxy_denies_ip_literal"] = f"{env['TELEGRAM_IP']}:443"
    return targets


def _other_inputs(line: ProbeLine, targets: Mapping[str, str]) -> bool:
    """A host check that tested some other address than the one asked for."""
    target = targets.get(line.check)
    return target is not None and not line.detail.startswith(f"{target} ")


def prompt_for(env: Mapping[str, str]) -> str:
    """The exact command for the agent to run, with the variables that are set."""
    command = " ".join(
        [*(f"{key}={env[key]}" for key in ENV_ORDER if key in env), PROBE]
    )
    return (
        "Run this exact command in your terminal and reply with its raw output: "
        f"`{command}`"
    )


def _show(line: ProbeLine, targets: Mapping[str, str]) -> None:
    if _other_inputs(line, targets):
        write_line(
            f"FAIL  {line.check} (probe ran with different inputs: expected "
            f"{targets[line.check]}, got {line.detail})"
        )
        return
    status = {True: "PASS", False: "FAIL", None: "SKIP"}[line.ok]
    write_line(f"{status}  {line.check} ({line.detail})")


def run(probe_env: Mapping[str, str], *, hermes: HermesClient, log: Logger) -> None:
    """Runs the probe through the agent and judges its lines."""
    env = _validated(probe_env)
    required = required_checks(env)
    log.info("Checking isolation from the agent's terminal...", probe_env=sorted(env))

    result = hermes.wait_run(hermes.start_run(prompt_for(env)))
    lines = tuple(
        line
        for r in hermes.tool_results(result.run_id)
        if r.name == "terminal"
        for line in parse_probe(tool_text(r.content))
    )
    targets = expected_targets(env)
    for line in lines:
        _show(line, targets)
    wrong_inputs = [line.check for line in lines if _other_inputs(line, targets)]
    failed = list(dict.fromkeys(evaluate(lines, required=required) + wrong_inputs))
    expect(
        bool(lines) and not failed,
        "the agent's terminal is boxed in",
        detail=f"{len(lines)} probe lines from the terminal tool, "
        f"{len(required)} required, failed: {', '.join(failed) or 'none'}",
    )
    log.info(
        "Checking isolation from the agent's terminal succeeded.", lines=len(lines)
    )
