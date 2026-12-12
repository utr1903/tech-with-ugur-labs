"""Checks for choosing the sender's messages."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.ciphers.alphabet import normalise
from app.errors import KeyStoreError
from app.keys.messages import read_source, select_messages

_SOURCE = "The quick brown fox, jumps over the lazy dog! " * 100


def test_select_messages_exact_length_distinct_and_repeatable() -> None:
    # Property: exact size, normalised, non-overlapping, same seed same result.
    picked = select_messages(_SOURCE, seed=1, cipher="caesar", count=20, letters=50)
    assert len(picked) == 20
    assert all(len(m) == 50 and m == normalise(m) for m in picked)
    assert picked == select_messages(
        _SOURCE, seed=1, cipher="caesar", count=20, letters=50
    )
    assert picked != select_messages(
        _SOURCE, seed=1, cipher="vigenere", count=20, letters=50
    )


def test_select_messages_windows_never_overlap() -> None:
    # Property: a source with no slack at all still yields disjoint windows.
    text = "ABCDEFGHIJKLMNOPQRST"
    picked = select_messages(text, seed=3, cipher="x", count=4, letters=5)
    assert "".join(picked) == text


def test_select_messages_rejects_a_source_that_is_too_short() -> None:
    # Property: too little text is a named error, not a short message.
    with pytest.raises(KeyStoreError):
        select_messages("ABC", seed=1, cipher="x", count=2, letters=5)


def test_read_source_reads_text_and_names_an_unreadable_file(tmp_path: Path) -> None:
    # Property: text comes back whole; a missing or non-UTF-8 file is a KeyStoreError.
    good = tmp_path / "book.txt"
    good.write_text("Hello there", encoding="utf-8")
    assert read_source(good) == "Hello there"
    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"\xff\xfe\x00")
    for path in (bad, tmp_path / "absent.txt"):
        with pytest.raises(KeyStoreError, match="cannot read the messages"):
            read_source(path)
