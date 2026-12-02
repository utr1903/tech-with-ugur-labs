from __future__ import annotations

import json

import pytest

from app.errors import ConfigError
from app.logging_setup import configure_logging


def test_logs_one_json_line(capsys: pytest.CaptureFixture[str]) -> None:
    log = configure_logging(app_name="test")

    log.info("Hello.", answer=42)

    record = json.loads(capsys.readouterr().out.strip())
    assert record["event"] == "Hello."
    assert record["app_name"] == "test"
    assert record["level"] == "info"
    assert record["answer"] == 42


def test_exception_logs_do_not_include_local_variables(
    capsys: pytest.CaptureFixture[str],
) -> None:
    log = configure_logging(app_name="test")

    def fail() -> None:
        password = "s3cret-value"
        raise ValueError(f"bad {len(password)}")

    try:
        fail()
    except ValueError:
        log.exception("Failed.")

    out = capsys.readouterr().out
    assert "ValueError" in out
    assert "s3cret-value" not in out


def test_invalid_log_level_is_config_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "loud")

    with pytest.raises(ConfigError, match="LOG_LEVEL"):
        configure_logging(app_name="test")
