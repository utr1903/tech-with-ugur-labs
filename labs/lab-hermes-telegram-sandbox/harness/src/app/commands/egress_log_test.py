from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from app.commands import egress_log
from app.errors import CheckFailedError, EgressLogError
from app.logging_setup import get_logger
from app.settings import Settings, load_settings

_DENIED = "1796230318.175 172.22.0.2 TCP_DENIED/403 CONNECT example.com:443"
_TELEGRAM = "1796230318.274 172.22.0.2 TCP_TUNNEL/200 CONNECT api.telegram.org:443"
_BEDROCK = (
    "1796230318.300 172.22.0.3 TCP_TUNNEL/200 CONNECT "
    "bedrock-runtime.us-east-1.amazonaws.com:443"
)
_LEAK = "1796230318.400 172.22.0.2 TCP_TUNNEL/200 CONNECT example.org:443"


def _settings(tmp_path: Path, *lines: str) -> Settings:
    log_file = tmp_path / "access.log"
    log_file.write_text("\n".join(lines) + "\n")
    base = load_settings({"API_SERVER_KEY": "k" * 32})
    return dataclasses.replace(base, egress_log=log_file)


def test_egress_log_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    egress_log.run(_settings(tmp_path, _DENIED, _TELEGRAM, _BEDROCK), log=get_logger())

    out = capsys.readouterr().out
    assert out.count("PASS") == 2
    assert "api.telegram.org:443" in out


def test_egress_log_fails_on_tunnel_to_other_host(tmp_path: Path) -> None:
    settings = _settings(tmp_path, _DENIED, _TELEGRAM, _LEAK)

    with pytest.raises(CheckFailedError, match="allowlisted"):
        egress_log.run(settings, log=get_logger())


def test_egress_log_fails_without_any_denial(tmp_path: Path) -> None:
    with pytest.raises(CheckFailedError, match="denied"):
        egress_log.run(_settings(tmp_path, _TELEGRAM), log=get_logger())


def test_egress_log_missing_file_raises(tmp_path: Path) -> None:
    base = load_settings({"API_SERVER_KEY": "k" * 32})
    settings = dataclasses.replace(base, egress_log=tmp_path / "nope.log")

    with pytest.raises(EgressLogError):
        egress_log.run(settings, log=get_logger())
