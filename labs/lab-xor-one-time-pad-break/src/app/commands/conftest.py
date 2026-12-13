"""Fixtures for the command tests: a settings object per test and a way
to run the whole program.
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import pytest

from app import __main__ as entry
from app.commands.invoke import Invoke
from app.settings import Settings, load_settings


@pytest.fixture
def settings(
    tmp_path: Path, statistics_file: Path, messages_file: Path, sample_folder: Path
) -> Settings:
    """Settings whose folders all live under the test's own directory."""
    return dataclasses.replace(
        load_settings(),
        keys_dir=tmp_path / "keys",
        capture_dir=tmp_path / "capture",
        disk_dir=tmp_path / "disk",
        findings_dir=tmp_path / "findings",
        output_dir=tmp_path / "output",
        sample_dir=sample_folder,
        statistics_file=statistics_file,
        messages_file=messages_file,
        wire_host="127.0.0.1",
        bob_host="127.0.0.1",
    )


@pytest.fixture
def invoke(monkeypatch: pytest.MonkeyPatch) -> Invoke:
    """Runs `main()` as `app <args>` against the given settings."""

    def run(settings: Settings, *argv: str) -> int:
        """Points `main` at `settings`, then runs it as `app <argv>`."""
        # `main` reads its settings from the environment, as in a container.
        env = {
            "KEYS_DIR": settings.keys_dir,
            "CAPTURE_DIR": settings.capture_dir,
            "DISK_DIR": settings.disk_dir,
            "FINDINGS_DIR": settings.findings_dir,
            "OUTPUT_DIR": settings.output_dir,
            "SAMPLE_DIR": settings.sample_dir,
            "STATISTICS_FILE": settings.statistics_file,
            "MESSAGES_FILE": settings.messages_file,
            "BOB_HOST": settings.bob_host,
            "BOB_PORT": settings.bob_port,
            "WIRE_HOST": settings.wire_host,
            "WIRE_PORT": settings.wire_port,
        }
        for name, value in env.items():
            monkeypatch.setenv(name, str(value))
        monkeypatch.setenv("LOG_LEVEL", "critical")
        monkeypatch.setattr(sys, "argv", ["app", *argv])
        return entry.main()

    return run
