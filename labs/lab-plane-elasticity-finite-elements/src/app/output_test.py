"""Checks for the reader-facing writer."""

from __future__ import annotations

import pytest

from app.output import write_line


def test_write_line_ends_with_newline(capsys: pytest.CaptureFixture[str]) -> None:
    # Property: each call produces exactly one terminated line.
    write_line("hello")
    assert capsys.readouterr().out == "hello\n"


def test_write_line_without_text_is_blank_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: the default argument yields an empty line, for spacing.
    write_line()
    assert capsys.readouterr().out == "\n"
