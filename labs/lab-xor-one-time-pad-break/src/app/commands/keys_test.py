"""Checks for the keys step."""

from __future__ import annotations

import pytest

from app.commands.invoke import Invoke
from app.keys.pads import PAD_NAMES
from app.keys.scenario import draw_scenario
from app.keys.store import load_pad, load_scenario, load_used
from app.logging_setup import Logger
from app.settings import Settings


def test_keys_command_stores_pads_and_prints_only_sizes(
    settings: Settings, invoke: Invoke, log: Logger, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: every pad is stored; the output names sizes, never pad bytes.
    assert invoke(settings, "keys", "--seed", "5") == 0
    out = capsys.readouterr().out
    assert load_scenario(settings.keys_dir, log=log) == draw_scenario(5)
    assert load_used(settings.keys_dir, log=log) == 0
    for name in PAD_NAMES:
        pad = load_pad(name, settings.keys_dir, log=log)
        assert f"{name}" in out and f"{len(pad)} bytes" in out
        assert pad.hex() not in out
    assert f"{draw_scenario(5).repeat_length} bytes long" in out
    # The vault reads the disk pads, so the output names it among the readers.
    assert "the vault" in out


def test_keys_output_is_the_same_for_one_seed(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: fresh pad bytes each run, yet the printed lines never vary.
    invoke(settings, "keys", "--seed", "2")
    first = capsys.readouterr().out
    invoke(settings, "keys", "--seed", "2")
    assert capsys.readouterr().out == first
