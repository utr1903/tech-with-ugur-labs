"""Runtime settings, read once from the environment at startup."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass

from app.errors import ConfigError


@dataclass(frozen=True)
class Settings:
    """Everything the server needs to run."""

    searxng_url: str
    host: str
    port: int
    fetch_timeout_s: float
    max_bytes: int
    max_redirects: int


def _positive_number[T: (int, float)](
    env: Mapping[str, str], name: str, default: T, parse: type[T]
) -> T:
    """Reads a finite, strictly positive number, or raises ConfigError."""
    raw = env.get(name)
    if raw is None:
        return default
    try:
        value = parse(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a number, got {raw!r}") from exc
    if not math.isfinite(value):
        raise ConfigError(f"{name} must be a finite number, got {raw!r}")
    if value <= 0:
        raise ConfigError(f"{name} must be positive, got {raw!r}")
    return value


def load_settings(env: Mapping[str, str]) -> Settings:
    """Builds Settings from an environment mapping, applying defaults."""
    return Settings(
        searxng_url=env.get("SEARXNG_URL", "http://searxng:8080"),
        host=env.get("MCP_HOST", "0.0.0.0"),
        port=_positive_number(env, "MCP_PORT", 8000, int),
        fetch_timeout_s=_positive_number(env, "FETCH_TIMEOUT_S", 10.0, float),
        max_bytes=_positive_number(env, "FETCH_MAX_BYTES", 2_000_000, int),
        max_redirects=_positive_number(env, "FETCH_MAX_REDIRECTS", 5, int),
    )
