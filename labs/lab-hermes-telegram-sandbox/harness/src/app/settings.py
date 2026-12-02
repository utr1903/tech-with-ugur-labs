"""Runtime settings, read once from the environment at startup."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from app.errors import ConfigError

_MIN_KEY_CHARS = 16


@dataclass(frozen=True)
class Settings:
    """Everything the harness needs to reach the stack and Bedrock."""

    hermes_url: str
    # Secrets stay out of repr() so a logged or printed Settings leaks nothing.
    api_key: str = field(repr=False)
    websearch_url: str
    bedrock_key: str | None = field(repr=False)
    region: str
    model_id: str
    expected_version: str = "0.23.6"
    egress_log: Path = Path("/egress-logs/access.log")
    proxy_url: str | None = None


def load_settings(env: Mapping[str, str]) -> Settings:
    """Builds Settings from an environment mapping, applying defaults."""
    api_key = env.get("API_SERVER_KEY", "")
    if len(api_key) < _MIN_KEY_CHARS:
        raise ConfigError(
            f"API_SERVER_KEY must be set to at least {_MIN_KEY_CHARS} characters"
        )
    return Settings(
        hermes_url=env.get("HERMES_URL", "http://hermes:8642"),
        api_key=api_key,
        websearch_url=env.get("WEBSEARCH_URL", "http://websearch:8000/mcp"),
        bedrock_key=env.get("AWS_BEARER_TOKEN_BEDROCK") or None,
        region=env.get("BEDROCK_REGION", "us-east-1"),
        model_id=env.get("BEDROCK_MODEL_ID", "zai.glm-4.7"),
        expected_version=env.get("EXPECTED_HERMES_VERSION", "0.23.6"),
        egress_log=Path(env.get("EGRESS_LOG", "/egress-logs/access.log")),
        proxy_url=env.get("HTTPS_PROXY") or None,
    )


def require_bedrock_key(settings: Settings) -> str:
    """The Bedrock key, for the commands that call Bedrock directly."""
    if not settings.bedrock_key:
        raise ConfigError("AWS_BEARER_TOKEN_BEDROCK must be set for this command")
    return settings.bedrock_key
