"""Checks for the shared formatting helpers."""

from __future__ import annotations

import pytest

from app.commands.render import heading, labelled


def test_labelled_pads_the_label(capsys: pytest.CaptureFixture[str]) -> None:
    # Property: the value starts after a fixed-width label column.
    labelled("EI", "const")
    assert capsys.readouterr().out == "  EI          const\n"


def test_heading_underlines_the_text(capsys: pytest.CaptureFixture[str]) -> None:
    # Property: the underline is exactly as long as the heading.
    heading("Mesh")
    assert capsys.readouterr().out == "Mesh\n----\n"
