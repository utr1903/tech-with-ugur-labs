"""Checks for the prose normaliser."""

from __future__ import annotations

from app.stats.prose import to_prose


def test_whitespace_runs_collapse_and_ends_are_stripped() -> None:
    # Property: any run of whitespace becomes one space; ends are trimmed.
    assert to_prose("a\n\n b\t c ") == b"a b c"


def test_prose_is_utf8() -> None:
    # Property: the result is the UTF-8 encoding of the text.
    assert to_prose("café") == "café".encode()
