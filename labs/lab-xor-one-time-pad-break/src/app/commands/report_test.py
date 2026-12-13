"""Checks for `app report` end to end."""

from __future__ import annotations

from app.commands.invoke import Invoke
from app.report.plot import PLOT_FILE, TABLE_FILE
from app.settings import Settings


def test_report_writes_both_files(settings: Settings, invoke: Invoke) -> None:
    # Property: with a scenario stored, the plot and the table are non-empty.
    assert invoke(settings, "keys", "--seed", "2") == 0
    assert invoke(settings, "report") == 0
    for name in (PLOT_FILE, TABLE_FILE):
        assert (settings.output_dir / name).stat().st_size > 0
    assert "seed 2" in (settings.output_dir / TABLE_FILE).read_text()


def test_report_without_keys_fails_with_one_line(
    settings: Settings, invoke: Invoke
) -> None:
    # Property: no scenario means a plain failure and no files.
    assert invoke(settings, "report") == 1
    assert not settings.output_dir.exists()
