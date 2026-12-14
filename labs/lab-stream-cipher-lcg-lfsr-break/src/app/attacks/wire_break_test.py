"""Checks for reading a whole capture with a rebuilt generator."""

from __future__ import annotations

import random

import pytest

from app.attacks.wire_break import nothing_found, read_with
from app.errors import AttackError
from app.generators.lcg import LcgKey
from app.keystream.generator import keystream
from app.net.capture import Captured
from app.net.encrypt import encrypt_session
from app.net.format import HEADER
from app.tuning import PREDICTED_BYTES

_KEY = LcgKey(1_103_515_245, 12345, 3_999_999_979, 7)


def _messages() -> tuple[bytes, ...]:
    """Eight messages that start with the header, bodies of varying length."""
    rng = random.Random("wire-break-messages")
    return tuple(HEADER + rng.randbytes(rng.randint(120, 240)) for _ in range(8))


@pytest.mark.parametrize("start", [0, 4, 1, 2_075])
def test_the_right_key_reads_every_message_and_predicts_the_next_bytes(
    start: int,
) -> None:
    # Property: every message comes back, every other header is reproduced,
    # and the prediction is the keystream right after the last message.
    out = encrypt_session(_KEY, start, _messages())
    finding = read_with(
        _KEY, out.frames, HEADER, session="lcg", known_bytes=64, multipliers=1
    )
    assert finding.messages == _messages()
    assert finding.headers_reproduced == len(out.frames) - 1
    assert finding.predicted_offset == out.used
    assert finding.predicted == keystream(_KEY, out.used, PREDICTED_BYTES)
    assert finding.key == _KEY


def test_a_wrong_key_reproduces_no_header() -> None:
    # Property: the header count is computed, so a wrong key shows 0.
    out = encrypt_session(_KEY, 0, _messages())
    wrong = LcgKey(1_103_515_245, 12346, 3_999_999_979, 7)
    finding = read_with(
        wrong, out.frames, HEADER, session="lcg", known_bytes=64, multipliers=1
    )
    assert finding.headers_reproduced == 0


def test_without_a_key_nothing_is_read_or_predicted() -> None:
    # Property: no accepted generator leaves no messages and no prediction.
    out = encrypt_session(_KEY, 0, _messages())
    finding = nothing_found(out.frames, session="lcg-secret", known_bytes=64)
    assert finding.key is None
    assert finding.messages == ()
    assert finding.predicted == b""
    assert finding.predicted_offset == out.used


def test_a_capture_far_beyond_the_lab_is_refused_before_any_keystream() -> None:
    # Property: an offset past the bound is a reader line, not a long loop.
    frames = (Captured(0, b"ab"), Captured(2**40, b"cd"))
    with pytest.raises(AttackError, match="further along the keystream"):
        read_with(_KEY, frames, HEADER, session="lcg", known_bytes=64, multipliers=1)
