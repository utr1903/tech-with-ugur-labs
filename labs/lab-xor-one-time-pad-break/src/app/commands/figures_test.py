"""Checks for `app figures`, which draws the README's figures."""

from __future__ import annotations

import pytest

from app.commands.figures import FIGURE_FILES
from app.commands.invoke import Invoke
from app.settings import Settings


def test_the_command_writes_five_figures_and_names_them(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: the five SVG files, and one line per file.
    assert invoke(settings, "figures") == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "Figures of the hand examples, drawn by the lab's own XOR"
    assert FIGURE_FILES == (
        "xor-byte.svg",
        "otp-message.svg",
        "pad-reuse.svg",
        "crib-drag.svg",
        "key-cycle.svg",
    )
    for name, line in zip(FIGURE_FILES, out[1:], strict=True):
        assert line.split() == ["figure", str(settings.output_dir / name)]
        assert (settings.output_dir / name).read_bytes().startswith(b"<?xml")


def test_a_second_run_writes_the_same_bytes(settings: Settings, invoke: Invoke) -> None:
    # Property: redrawing changes nothing, so images/ can be compared to it.
    assert invoke(settings, "figures") == 0
    first = {n: (settings.output_dir / n).read_bytes() for n in FIGURE_FILES}
    assert invoke(settings, "figures") == 0
    assert {n: (settings.output_dir / n).read_bytes() for n in FIGURE_FILES} == first
