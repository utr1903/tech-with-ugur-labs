from __future__ import annotations

import pytest

from app.errors import ConfigError
from app.settings import Settings, load_settings


def test_load_settings_defaults() -> None:
    assert load_settings({}) == Settings(
        searxng_url="http://searxng:8080",
        host="0.0.0.0",
        port=8000,
        fetch_timeout_s=10.0,
        max_bytes=2_000_000,
        max_redirects=5,
    )


def test_load_settings_reads_overrides() -> None:
    settings = load_settings(
        {"SEARXNG_URL": "http://x:1", "MCP_PORT": "9000", "FETCH_TIMEOUT_S": "2.5"}
    )

    assert settings.searxng_url == "http://x:1"
    assert settings.port == 9000
    assert settings.fetch_timeout_s == 2.5


@pytest.mark.parametrize("value", ["0", "-1"])
def test_load_settings_rejects_non_positive_timeout(value: str) -> None:
    with pytest.raises(ConfigError):
        load_settings({"FETCH_TIMEOUT_S": value})


def test_load_settings_rejects_non_numeric_port() -> None:
    with pytest.raises(ConfigError):
        load_settings({"MCP_PORT": "abc"})


@pytest.mark.parametrize("value", ["inf", "Infinity", "nan", "NaN"])
def test_load_settings_rejects_non_finite_timeout(value: str) -> None:
    with pytest.raises(ConfigError, match="FETCH_TIMEOUT_S"):
        load_settings({"FETCH_TIMEOUT_S": value})
