"""Tests for the key command."""

from __future__ import annotations

import pytest

from app.commands.invoke import Invoke
from app.settings import Settings


def test_key_writes_the_package_and_names_every_file(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: exit 0, 17 files in output/answer_key, each one named.
    assert invoke(settings, "key") == 0
    out = capsys.readouterr().out
    written = sorted((settings.output_dir / "answer_key").glob("*.py"))
    assert len(written) == 17
    assert "Wrote 17 files" in out
    assert all(f"  {path.name}" in out for path in written)
