"""Checks for choosing the sender's messages."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.errors import KeyStoreError
from app.keys.messages import SESSIONS, read_source, select_messages
from app.net.format import HEADER
from app.net.sessions import SESSIONS as WIRE_SESSIONS
from app.tuning import MESSAGE_COUNT, MESSAGE_LONGEST, MESSAGE_SHORTEST


@pytest.fixture(scope="module")
def source(messages_text: str) -> bytes:
    """The whitespace-collapsed book."""
    return " ".join(messages_text.split()).encode()


def test_there_is_one_definition_of_the_sessions() -> None:
    # Property: the messages module offers the wire's own tuple, not a copy.
    assert SESSIONS is WIRE_SESSIONS


def test_messages_are_repeatable_and_differ_per_session(source: bytes) -> None:
    # Property: same seed and session, same messages; another session or seed differs.
    first = select_messages(source, seed=1, session="lcg")
    assert first == select_messages(source, seed=1, session="lcg")
    assert first != select_messages(source, seed=1, session="lfsr")
    assert first != select_messages(source, seed=2, session="lcg")


def test_every_message_is_the_header_and_a_body_in_range(source: bytes) -> None:
    # Property: eight whole messages, each HEADER + a body of 120..240 bytes.
    for session in SESSIONS:
        messages = select_messages(source, seed=4, session=session)
        assert len(messages) == MESSAGE_COUNT
        for message in messages:
            assert message.startswith(HEADER)
            assert MESSAGE_SHORTEST <= len(message) - len(HEADER) <= MESSAGE_LONGEST


def test_bodies_are_ordered_disjoint_windows_of_the_book(source: bytes) -> None:
    # Property: each body occurs once in the book, after the previous one ends.
    end = 0
    for message in select_messages(source, seed=3, session="control"):
        body = message[len(HEADER) :]
        assert source.count(body) == 1
        start = source.index(body)
        assert start >= end
        end = start + len(body)


def test_the_source_has_whitespace_runs_collapsed(tmp_path: Path) -> None:
    # Property: runs of spaces and line breaks become one space, ends stripped.
    path = tmp_path / "book.txt"
    path.write_text("  one \n\n two\t three  ")
    assert read_source(path) == b"one two three"


def test_an_unreadable_source_is_a_key_store_error(tmp_path: Path) -> None:
    # Property: a missing file is one reader line, not a raw OSError.
    with pytest.raises(KeyStoreError, match="cannot read"):
        read_source(tmp_path / "missing.txt")


def test_a_source_too_short_for_the_messages_is_refused() -> None:
    # Property: eight windows must fit; otherwise one reader line.
    with pytest.raises(KeyStoreError, match="cannot cut"):
        select_messages(b"short", seed=1, session="lcg")
