"""Checks for choosing the sender's messages and the crib truth."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.errors import KeyStoreError
from app.keys.messages import (
    SESSIONS,
    CribTruth,
    crib_truth,
    read_source,
    select_messages,
)
from app.tuning import MESSAGE_COUNT, MESSAGE_LONGEST, MESSAGE_SHORTEST


@pytest.fixture(scope="module")
def source(messages_text: str) -> bytes:
    """The prose-normalised book."""
    return " ".join(messages_text.split()).encode()


def test_messages_are_repeatable_and_differ_per_session(source: bytes) -> None:
    # Property: same seed and session, same messages; another session differs.
    first = select_messages(source, seed=1, session="otp")
    assert first == select_messages(source, seed=1, session="otp")
    assert first != select_messages(source, seed=1, session="restart")
    assert first != select_messages(source, seed=2, session="otp")
    assert select_messages(source, seed=1, session="report")


def test_windows_do_not_overlap_and_respect_the_length_range(source: bytes) -> None:
    # Property: in order, disjoint windows of the source, lengths in range.
    for session in SESSIONS:
        messages = select_messages(source, seed=4, session=session)
        assert len(messages) == MESSAGE_COUNT
        assert all(MESSAGE_SHORTEST <= len(m) <= MESSAGE_LONGEST for m in messages)
        # Each window occurs once in the book, so its start is exact; a
        # window starting before the previous one ended would overlap.
        end = 0
        for message in messages:
            assert source.count(message) == 1
            start = source.index(message)
            assert start >= end
            end = start + len(message)


def test_restart_pair_always_has_a_true_crib(source: bytes) -> None:
    # Property: the crib bytes really sit at the stated offset of the holder.
    for seed in range(1, 6):
        pair = select_messages(source, seed=seed, session="restart")[:2]
        truth = crib_truth(*pair)
        assert truth is not None
        found = pair[truth.holder][truth.offset : truth.offset + len(truth.crib)]
        assert found == truth.crib
        assert truth.crib not in pair[1 - truth.holder]


def test_crib_truth_rules() -> None:
    # Property: once in one message, never in the other, inside the common length.
    assert crib_truth(b"xx Elizabeth yy", b"zzzzzzzzzzzzzzzzzzzz") is not None
    assert crib_truth(b"a Elizabeth b Elizabeth", b"zzzzzzzzzzzzzzzzzzzzzzzz") is None
    assert crib_truth(b"a Elizabeth", b"b Elizabeth") is None
    # Past the shorter message's end there is nothing to drag against.
    assert crib_truth(b"xxxxxxxxxxxxxxxxxxxx Elizabeth", b"z" * 12) is None


def test_crib_may_end_exactly_at_the_common_length() -> None:
    # Property: offset + len(crib) == common length is inside; one byte more is not.
    first = b"x Elizabeth"
    assert crib_truth(first, b"z" * len(first)) is not None
    assert crib_truth(first, b"z" * (len(first) - 1)) is None


def test_crib_in_the_second_message_names_holder_one() -> None:
    # Property: the holder is the index of the message that holds the crib.
    truth = crib_truth(b"z" * 20, b"xx Elizabeth yy")
    assert truth == CribTruth(crib=b" Elizabeth", offset=2, holder=1)


def test_source_without_any_crib_gives_up_after_the_cap() -> None:
    # Property: the restart redraw is bounded and ends in a plain KeyStoreError.
    no_crib = b"z" * (MESSAGE_COUNT * MESSAGE_LONGEST)
    with pytest.raises(KeyStoreError, match="no pair of messages"):
        select_messages(no_crib, seed=1, session="restart")


def test_source_too_short_for_the_messages_is_refused() -> None:
    # Property: a book too short to cut the windows from is a KeyStoreError.
    with pytest.raises(KeyStoreError, match="cannot cut"):
        select_messages(b"z" * 100, seed=1, session="otp")


def test_unreadable_source_names_the_path(tmp_path: Path) -> None:
    # Property: a missing book is a KeyStoreError, not a raw OSError.
    with pytest.raises(KeyStoreError, match="cannot read"):
        read_source(tmp_path / "nope.txt")


def test_read_source_collapses_whitespace(tmp_path: Path) -> None:
    # Property: whitespace runs become one space, as in the wire messages.
    path = tmp_path / "b.txt"
    path.write_text("a  b\n\nc ")
    assert read_source(path) == b"a b c"
