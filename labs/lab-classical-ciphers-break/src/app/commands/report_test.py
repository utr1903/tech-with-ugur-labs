"""Checks for `app report` end to end."""

from __future__ import annotations

import pytest

from app.commands import report as report_command
from app.commands.invoke import Invoke
from app.settings import Settings


@pytest.fixture(autouse=True)
def _short_sweep(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sweeps one small size so the command test stays fast."""
    monkeypatch.setattr(report_command, "SIZES", (50,))


def test_report_writes_both_files_from_keys_alone(
    settings: Settings, invoke: Invoke
) -> None:
    # Property: without a vigenere session the report still draws its plot.
    assert invoke(settings, "keys", "--seed", "6") == 0
    assert invoke(settings, "report") == 0
    png = settings.output_dir / "index-of-coincidence.png"
    assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    table = (settings.output_dir / "sweep.md").read_text()
    assert "seed 6" in table
    assert "| 50 |" in table


def test_report_after_a_vigenere_session_names_its_key_length(
    live: Settings, invoke: Invoke
) -> None:
    # Property: the table reports the key length of the session's real key.
    assert invoke(live, "keys", "--seed", "6") == 0
    assert invoke(live, "send", "vigenere") == 0
    assert invoke(live, "report") == 0
    table = (live.output_dir / "sweep.md").read_text()
    assert "Vigenere key length" in table


def test_report_without_keys_says_to_run_make_keys(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a missing step is one reader line naming it, and no files.
    assert invoke(settings, "report") == 1
    assert "make keys" in capsys.readouterr().out
    assert not (settings.output_dir / "sweep.md").exists()
