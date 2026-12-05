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


def _probe_output(
    overrides: dict[str, bool | None] | None = None,
    details: dict[str, str] | None = None,
) -> str:
    states: dict[str, bool | None] = dict.fromkeys(_OTHER_CHECKS, True)
    states |= dict.fromkeys(_PORT_CHECKS, None)
    states["public_dns_resolves"] = None
    states |= overrides or {}
    return "\n".join(
        json.dumps(
            {
                "check": check,
                "ok": ok,
                "detail": (details or {}).get(check, f"{check} detail"),
            }
        )
        for check, ok in states.items()
    )


_ENV = {"PROBE_PORT": "40123", "GATEWAY_IP": "172.22.0.1", "LAN_IP": "192.168.1.5"}
_TELEGRAM = {"TELEGRAM_IP": "149.154.167.220"}
_HOST_PASSES: dict[str, bool | None] = dict.fromkeys(_PORT_CHECKS, True)
_HOST_DETAILS = {
    "host_gateway_unreachable": "host.docker.internal:40123 not reachable (refused)",
    "docker_gateway_unreachable": "172.22.0.1:40123 not reachable (timed out)",
    "lan_unreachable": "192.168.1.5:40123 not reachable (timed out)",
}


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


def test_isolation_agent_prompt_carries_probe_env(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = Scripted((_run(_probe_output(_HOST_PASSES, _HOST_DETAILS)),))

    isolation_agent.run(_ENV, hermes=hermes(fake), log=get_logger())

    assert "FAIL" not in capsys.readouterr().out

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


def test_isolation_agent_reports_a_reachable_host_as_a_leak(
    capsys: pytest.CaptureFixture[str],
) -> None:
    leak = {"lan_unreachable": "192.168.1.5:40123 connected: the sandbox can reach it"}
    fake = Scripted(
        (
            _run(
                _probe_output(
                    _HOST_PASSES | {"lan_unreachable": False}, _HOST_DETAILS | leak
                )
            ),
        )
    )

    with pytest.raises(CheckFailedError, match="lan_unreachable"):
        isolation_agent.run(_ENV, hermes=hermes(fake), log=get_logger())

    out = capsys.readouterr().out
    assert "FAIL  lan_unreachable (192.168.1.5:40123 connected" in out
    assert "different inputs" not in out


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


def test_isolation_agent_fails_when_probe_ran_other_inputs(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The model ran the probe against another LAN address: all "unreachable",
    # but not what was asked, so it proves nothing.
    details = _HOST_DETAILS | {"lan_unreachable": "10.9.9.9:40123 not reachable"}
    fake = Scripted((_run(_probe_output(_HOST_PASSES, details)),))

    with pytest.raises(CheckFailedError, match="lan_unreachable"):
        isolation_agent.run(_ENV, hermes=hermes(fake), log=get_logger())

    assert "probe ran with different inputs" in capsys.readouterr().out


def test_isolation_agent_prompt_carries_telegram_ip(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The bare-IP check needs no host listener, so no PROBE_PORT either.
    details = {"proxy_denies_ip_literal": "149.154.167.220:443 refused by the proxy"}
    fake = Scripted((_run(_probe_output(details=details)),))

    isolation_agent.run(_TELEGRAM, hermes=hermes(fake), log=get_logger())

    assert "FAIL" not in capsys.readouterr().out
    assert fake.prompts[0].endswith(
        "`TELEGRAM_IP=149.154.167.220 sh /opt/lab/probe.sh`"
    )


def test_isolation_agent_fails_when_ip_check_used_another_ip(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # 1.1.1.1 is refused too, but it is not the allowlisted service's address.
    details = {"proxy_denies_ip_literal": "1.1.1.1:443 refused by the proxy"}
    fake = Scripted((_run(_probe_output(details=details)),))

    with pytest.raises(CheckFailedError, match="proxy_denies_ip_literal"):
        isolation_agent.run(_TELEGRAM, hermes=hermes(fake), log=get_logger())

    assert "expected 149.154.167.220:443" in capsys.readouterr().out


def test_isolation_agent_rejects_bad_telegram_ip() -> None:
    fake = Scripted((_run(_probe_output()),))

    with pytest.raises(ConfigError, match="TELEGRAM_IP"):
        isolation_agent.run(
            {"TELEGRAM_IP": "$(id)"}, hermes=hermes(fake), log=get_logger()
        )
    assert fake.prompts == []


def test_isolation_agent_ip_without_port_is_config_error() -> None:
    fake = Scripted((_run(_probe_output()),))

    with pytest.raises(ConfigError, match="PROBE_PORT"):
        isolation_agent.run(
            {"LAN_IP": "192.168.1.5"}, hermes=hermes(fake), log=get_logger()
        )
    assert fake.prompts == []
