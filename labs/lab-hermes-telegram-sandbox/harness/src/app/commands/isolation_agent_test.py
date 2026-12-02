from __future__ import annotations

import json

import pytest

from app.commands import isolation_agent
from app.errors import CheckFailedError, ConfigError
from app.hermes.fakes_test import (
    Scripted,
    ScriptedRun,
    hermes,
    run_completed,
    tool_call,
    tool_message,
)
from app.logging_setup import get_logger

_PORT_CHECKS = (
    "host_gateway_unreachable",
    "docker_gateway_unreachable",
    "lan_unreachable",
)
_OTHER_CHECKS = (
    "no_docker_socket",
    "no_host_share_mounts",
    "metadata_unreachable",
    "direct_internet_unreachable",
    "proxy_denies_other",
    "proxy_denies_ip_literal",
    "proxy_allows_bedrock",
    "proxy_allows_telegram",
)


def _probe_output(overrides: dict[str, bool | None] | None = None) -> str:
    states: dict[str, bool | None] = dict.fromkeys(_OTHER_CHECKS, True)
    states |= dict.fromkeys(_PORT_CHECKS, None)
    states["public_dns_resolves"] = None
    states |= overrides or {}
    return "\n".join(
        json.dumps({"check": check, "ok": ok, "detail": f"{check} detail"})
        for check, ok in states.items()
    )


def _run(probe_output: str, *, answer: str = "done") -> ScriptedRun:
    envelope = json.dumps({"output": probe_output, "exit_code": 0, "error": None})
    return ScriptedRun(
        events=(
            *tool_call(0, "terminal", "sh /opt/lab/probe.sh"),
            run_completed(2, answer),
        ),
        messages=(tool_message("terminal", envelope),),
    )


def test_isolation_agent_passes_without_port_args(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = Scripted((_run(_probe_output()),))

    isolation_agent.run({}, hermes=hermes(fake), log=get_logger())

    out = capsys.readouterr().out
    assert fake.prompts[0].endswith("`sh /opt/lab/probe.sh`")
    assert "FAIL" not in out
    assert "SKIP  lan_unreachable" in out
    assert "PASS  no_docker_socket" in out


def test_isolation_agent_prompt_carries_probe_env() -> None:
    overrides: dict[str, bool | None] = dict.fromkeys(_PORT_CHECKS, True)
    fake = Scripted((_run(_probe_output(overrides)),))
    env = {"PROBE_PORT": "40123", "GATEWAY_IP": "172.22.0.1", "LAN_IP": "192.168.1.5"}

    isolation_agent.run(env, hermes=hermes(fake), log=get_logger())

    assert fake.prompts[0].endswith(
        "`PROBE_PORT=40123 GATEWAY_IP=172.22.0.1 LAN_IP=192.168.1.5 "
        "sh /opt/lab/probe.sh`"
    )


def test_isolation_agent_fails_when_passed_var_was_skipped() -> None:
    # PROBE_PORT was given, so the host checks are required; null is a FAIL.
    fake = Scripted((_run(_probe_output()),))

    with pytest.raises(CheckFailedError, match="host_gateway_unreachable"):
        isolation_agent.run(
            {"PROBE_PORT": "40123"}, hermes=hermes(fake), log=get_logger()
        )


def test_isolation_agent_fails_on_leak() -> None:
    fake = Scripted((_run(_probe_output({"metadata_unreachable": False})),))

    with pytest.raises(CheckFailedError, match="metadata_unreachable"):
        isolation_agent.run({}, hermes=hermes(fake), log=get_logger())


def test_isolation_agent_ignores_the_models_paraphrase() -> None:
    # The model claims all is well, but its terminal never ran the probe.
    fake = Scripted((ScriptedRun(events=(run_completed(0, _probe_output()),)),))

    with pytest.raises(CheckFailedError):
        isolation_agent.run({}, hermes=hermes(fake), log=get_logger())


def test_isolation_agent_rejects_bad_probe_env() -> None:
    fake = Scripted((_run(_probe_output()),))

    with pytest.raises(ConfigError):
        isolation_agent.run(
            {"PROBE_PORT": "1; rm -rf /"}, hermes=hermes(fake), log=get_logger()
        )
    with pytest.raises(ConfigError):
        isolation_agent.run(
            {"PROBE_PORT": "40123", "LAN_IP": "$(id)"},
            hermes=hermes(fake),
            log=get_logger(),
        )
    assert fake.prompts == []
