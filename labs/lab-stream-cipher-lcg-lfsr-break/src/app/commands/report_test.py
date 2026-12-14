"""Checks for `app report`, the closing measurement."""

from __future__ import annotations

import pytest

from app.commands.invoke import Invoke
from app.report.plot import PLOT_FILE, TABLE_FILE
from app.settings import Settings


def test_the_command_prints_the_profiles_and_the_table_and_writes_two_files(
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: one computed line per keystream, the table, a plot and a csv.
    monkeypatch.setattr("app.commands.report.REPORT_TRIALS", 1)
    monkeypatch.setattr("app.commands.report.REPORT_KNOWN_BYTES", (8, 64))
    assert invoke(settings, "report") == 0
    out = capsys.readouterr().out
    assert out.count("the shortest register has length") == 4
    assert "n/2 = 1024" in out
    assert "1 of 1" in out
    assert (settings.output_dir / PLOT_FILE).read_bytes()[:4] == b"\x89PNG"
    csv = (settings.output_dir / TABLE_FILE).read_text().splitlines()
    assert csv[0].startswith("known_bytes,trials,")
    assert [line.split(",")[0] for line in csv[1:]] == ["8", "64"]
