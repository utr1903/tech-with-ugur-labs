"""Where the lab finds its folders, files and network addresses.

Every location comes from an environment variable so the same code
runs on the host and in each container; the defaults match the paths
inside the images. Every step of the lecture reads its paths and
addresses from here.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from app.errors import SettingsError


@dataclass(frozen=True)
class Settings:
    """Every configurable location and address, read once at start-up."""

    keys_dir: Path
    capture_dir: Path
    disk_dir: Path
    findings_dir: Path
    output_dir: Path
    sample_dir: Path
    sample_addition_dir: Path
    statistics_file: Path
    messages_file: Path
    bob_host: str
    bob_port: int
    wire_host: str
    wire_port: int


def _port(name: str, default: str) -> int:
    """Reads the environment variable `name` as a TCP port number."""
    # Keep the variable name and value in the message: a bare int()
    # error would not say which setting is wrong.
    raw = os.environ.get(name, default)
    try:
        return int(raw)
    except ValueError as err:
        raise SettingsError(f"{name} must be an integer, got {raw!r}") from err


def load_settings() -> Settings:
    """Builds `Settings` from the environment, falling back to defaults."""
    # One lookup helper keeps every default next to its variable name.
    env = os.environ.get
    return Settings(
        keys_dir=Path(env("KEYS_DIR", "/app/keys")),
        capture_dir=Path(env("CAPTURE_DIR", "/app/capture")),
        disk_dir=Path(env("DISK_DIR", "/app/disk")),
        findings_dir=Path(env("FINDINGS_DIR", "/app/findings")),
        output_dir=Path(env("OUTPUT_DIR", "/app/output")),
        sample_dir=Path(env("SAMPLE_DIR", "/app/sample-folder")),
        sample_addition_dir=Path(env("SAMPLE_ADDITION_DIR", "/app/sample-addition")),
        statistics_file=Path(env("STATISTICS_FILE", "/app/corpus/statistics.txt")),
        messages_file=Path(env("MESSAGES_FILE", "/app/corpus/messages.txt")),
        bob_host=env("BOB_HOST", "bob"),
        bob_port=_port("BOB_PORT", "9000"),
        wire_host=env("WIRE_HOST", "wire"),
        wire_port=_port("WIRE_PORT", "9001"),
    )
