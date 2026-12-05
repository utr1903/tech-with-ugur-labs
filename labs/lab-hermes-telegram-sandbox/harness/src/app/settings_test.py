from __future__ import annotations

from pathlib import Path

import pytest

from app.errors import ConfigError
from app.settings import Settings, load_settings, require_bedrock_key

_KEY = "k" * 32


def test_settings_requires_api_key() -> None:
    with pytest.raises(ConfigError, match="API_SERVER_KEY"):
        load_settings({})


def test_settings_rejects_short_api_key() -> None:
    with pytest.raises(ConfigError, match="API_SERVER_KEY"):
        load_settings({"API_SERVER_KEY": "short"})


def test_settings_defaults() -> None:
    assert load_settings({"API_SERVER_KEY": _KEY}) == Settings(
        hermes_url="http://hermes:8642",
        api_key=_KEY,
        websearch_url="http://websearch:8000/mcp",
        bedrock_key=None,
        region="us-east-1",
        model_id="zai.glm-4.7",
        expected_version="0.23.6",
        egress_log=Path("/egress-logs/access.log"),
        proxy_url=None,
    )


def test_settings_reads_overrides() -> None:
    settings = load_settings(
        {
            "API_SERVER_KEY": _KEY,
            "AWS_BEARER_TOKEN_BEDROCK": "bedrock-key",
            "BEDROCK_MODEL_ID": "other.model",
            "HTTPS_PROXY": "http://egress:3128",
            "EGRESS_LOG": "/tmp/access.log",
        }
    )

    assert settings.bedrock_key == "bedrock-key"
    assert settings.model_id == "other.model"
    assert settings.proxy_url == "http://egress:3128"
    assert settings.egress_log == Path("/tmp/access.log")


def test_settings_repr_hides_secrets() -> None:
    settings = load_settings(
        {"API_SERVER_KEY": _KEY, "AWS_BEARER_TOKEN_BEDROCK": "bedrock-key"}
    )

    assert _KEY not in repr(settings)
    assert "bedrock-key" not in repr(settings)


def test_require_bedrock_key() -> None:
    with pytest.raises(ConfigError, match="AWS_BEARER_TOKEN_BEDROCK"):
        require_bedrock_key(load_settings({"API_SERVER_KEY": _KEY}))
    settings = load_settings({"API_SERVER_KEY": _KEY, "AWS_BEARER_TOKEN_BEDROCK": "b"})
    assert require_bedrock_key(settings) == "b"
