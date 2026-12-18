"""Fixtures for the command tests: a settings object per test and a way
to run the whole program.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from app import __main__ as entry
from app.commands.invoke import Invoke
from app.settings import Settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Settings whose output folder lives under the test's own directory."""
    return Settings(output_dir=tmp_path / "output")


@pytest.fixture
def invoke(monkeypatch: pytest.MonkeyPatch) -> Invoke:
    """Runs `main()` as `app <args>` against the given settings."""

    def run(settings: Settings, *argv: str) -> int:
        """Points `main` at `settings`, then runs it as `app <argv>`."""
        # `main` reads its settings from the environment, as in a container.
        monkeypatch.setenv("OUTPUT_DIR", str(settings.output_dir))
        monkeypatch.setenv("LOG_LEVEL", "critical")
        monkeypatch.setattr(sys, "argv", ["app", *argv])
        return entry.main()

    return run
