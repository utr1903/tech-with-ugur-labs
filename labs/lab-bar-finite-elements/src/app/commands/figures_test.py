"""Tests for the figures command."""

from __future__ import annotations

import pytest

from app.commands.invoke import Invoke
from app.figures.catalogue import FIGURE_FILES
from app.settings import Settings


def test_figures_writes_every_catalogue_file(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: one file per catalogue name, each named in the output,
    # and nothing else (no temporary file) is left in the folder.
    assert invoke(settings, "figures") == 0
    out = capsys.readouterr().out
    assert sorted(p.name for p in settings.output_dir.iterdir()) == sorted(FIGURE_FILES)
    for name in FIGURE_FILES:
        assert name in out
    assert len(FIGURE_FILES) == 11


def test_a_second_run_over_a_full_folder_gives_the_same_bytes(
    settings: Settings, invoke: Invoke
) -> None:
    # Property: rerunning replaces each file with identical bytes.
    assert invoke(settings, "figures") == 0
    first = {p.name: p.read_bytes() for p in settings.output_dir.iterdir()}
    assert invoke(settings, "figures") == 0
    second = {p.name: p.read_bytes() for p in settings.output_dir.iterdir()}
    assert first == second
