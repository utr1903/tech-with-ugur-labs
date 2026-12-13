"""Checks for the shared reader formatting."""

from __future__ import annotations

import pytest

from app.commands.render import PREVIEW_LETTERS, hex_key, letters_key, preview, table


def test_preview_cuts_long_text_and_keeps_short_text() -> None:
    # Property: only text over the limit is cut, and the cut is marked.
    assert preview("ABC") == "ABC"
    assert preview("A" * (PREVIEW_LETTERS + 1)) == "A" * PREVIEW_LETTERS + "..."


def test_hex_key_is_two_digits_per_byte() -> None:
    # Property: every byte of the key is two hexadecimal digits.
    assert hex_key((0, 15, 255)) == "000fff"


def test_table_aligns_columns(capsys: pytest.CaptureFixture[str]) -> None:
    # Property: columns are right-aligned to their widest cell.
    table(("a", "bbb"), (("10", "1"),))
    assert capsys.readouterr().out == "   a  bbb\n  10    1\n"


def test_letters_key_shows_letters_then_numbers() -> None:
    # Property: a key over A-Z reads as letters with its numbers beside them.
    assert letters_key((0, 20, 17)) == "AUR   (0 20 17)"
