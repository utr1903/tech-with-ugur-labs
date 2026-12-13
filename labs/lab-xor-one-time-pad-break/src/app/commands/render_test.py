"""Checks for the shared reader formatting."""

from __future__ import annotations

import pytest

from app.commands.render import PREVIEW_LIMIT, as_text, hex_key, preview, table


def test_preview_cuts_long_text_and_keeps_short_text() -> None:
    # Property: only text over the limit is cut, and the cut is marked.
    assert preview("ABC") == "ABC"
    assert preview("A" * (PREVIEW_LIMIT + 1)) == "A" * PREVIEW_LIMIT + "..."


def test_hex_key_is_two_digits_per_byte() -> None:
    # Property: every byte of the key is two hexadecimal digits.
    assert hex_key((0, 15, 255)) == "000fff"


def test_table_aligns_columns(capsys: pytest.CaptureFixture[str]) -> None:
    # Property: columns are right-aligned to their widest cell.
    table(("a", "bbb"), (("10", "1"),))
    assert capsys.readouterr().out == "   a  bbb\n  10    1\n"


def test_as_text_shows_non_printable_bytes_as_dots() -> None:
    # Property: printable ASCII is kept; everything else becomes a dot.
    assert as_text(b"a b\x00\n\x7f\xff~") == "a b....~"
