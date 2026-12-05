from __future__ import annotations

from app.__main__ import build_parser, probe_env


def test_isolation_agent_args_become_probe_env() -> None:
    args = build_parser().parse_args(
        [
            "isolation-agent",
            "--probe-port",
            "40123",
            "--gateway-ip",
            "172.22.0.1",
            "--lan-ip",
            "192.168.1.5",
            "--telegram-ip",
            "149.154.167.220",
        ]
    )

    assert probe_env(args) == {
        "PROBE_PORT": "40123",
        "GATEWAY_IP": "172.22.0.1",
        "LAN_IP": "192.168.1.5",
        "TELEGRAM_IP": "149.154.167.220",
    }


def test_isolation_agent_args_are_optional() -> None:
    assert probe_env(build_parser().parse_args(["isolation-agent"])) == {}
