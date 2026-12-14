"""Checks for turning a known header into keystream words."""

from __future__ import annotations

import pytest

from app.attacks.known import (
    MAX_CAPTURE_OFFSET,
    check_offsets,
    header_keystream,
    tail_keystream,
    whole_words,
)
from app.errors import AttackError
from app.generators.lcg import LcgKey, lcg_bytes, lcg_words
from app.net.capture import Captured
from app.net.format import HEADER
from app.tuning import ZERO_TAIL_BYTES
from app.xor.core import xor_bytes

# A small key with a modulus below 2^32, so words have a varied top byte.
_KEY = LcgKey(1_103_515_245, 12345, 3_999_999_979, 7)


def test_the_header_gives_the_keystream_under_it() -> None:
    # Property: z = c XOR m on the header bytes, the rest of the frame unused.
    z = lcg_bytes(_KEY, 0, 100)
    message = HEADER + b"x" * 36
    frame = Captured(0, xor_bytes(message, z))
    assert header_keystream(frame, HEADER) == z[: len(HEADER)]


def test_a_frame_shorter_than_the_header_is_refused() -> None:
    # Property: too short a first message is one reader line, not a slice error.
    with pytest.raises(AttackError, match="shorter than the known header"):
        header_keystream(Captured(0, b"\x00" * 10), HEADER)


@pytest.mark.parametrize("offset", range(8))
def test_whole_words_are_the_generator_states_at_every_alignment(offset: int) -> None:
    # Property: word number q of the result is rho_{q+1}; the partial word
    # in front is dropped, and every whole word the bytes hold is kept.
    z = lcg_bytes(_KEY, offset, len(HEADER))
    first, words = whole_words(z, offset)
    skip = (-offset) % 4
    assert first == (offset + skip) // 4
    assert len(words) == (len(HEADER) - skip) // 4
    assert words == lcg_words(_KEY, first, len(words))


def test_offsets_the_lab_produces_are_accepted() -> None:
    # Property: offsets from 0 up to the bound pass without a word.
    check_offsets((Captured(0, b"ab"), Captured(MAX_CAPTURE_OFFSET - 2, b"cd")))


def test_a_negative_offset_is_refused() -> None:
    # Property: no keystream byte has a negative number.
    with pytest.raises(AttackError, match="never negative"):
        check_offsets((Captured(0, b"ab"), Captured(-1, b"cd")))


def test_an_offset_past_the_bound_is_refused_with_the_way_out() -> None:
    # Property: a capture ending past the bound names the bound and make keys.
    with pytest.raises(AttackError) as caught:
        check_offsets((Captured(0, b"ab"), Captured(MAX_CAPTURE_OFFSET, b"cd")))
    message = str(caught.value)
    assert f"ends at keystream byte {MAX_CAPTURE_OFFSET + 2}" in message
    assert f"({MAX_CAPTURE_OFFSET})" in message
    assert message.endswith("run `make keys` to start fresh")


def test_the_tail_is_the_last_bytes_and_where_they_start() -> None:
    # Property: offset + length is the end of the image, and the bytes
    # returned are the image's own last ZERO_TAIL_BYTES.
    image = bytes(range(256)) * 12
    offset, tail = tail_keystream(image)
    assert offset == len(image) - ZERO_TAIL_BYTES
    assert tail == image[offset:] and len(tail) == ZERO_TAIL_BYTES
