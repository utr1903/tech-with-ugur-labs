"""Checks for encrypting a session under a pad and decrypting one frame."""

from __future__ import annotations

import pytest

from app.errors import FrameError
from app.keys.store import Refusal
from app.net.capture import Captured
from app.net.encrypt import decrypt_frame, encrypt_restart, encrypt_strict
from app.xor.core import xor_bytes

_PAD = bytes(range(256)) * 2
_MESSAGES = (b"a" * 100, b"b" * 150, b"c" * 200, b"d" * 50)


def test_strict_offsets_are_consecutive_and_disjoint() -> None:
    # Property: each message starts where the previous one ended, from `used`.
    out = encrypt_strict(_PAD, 20, _MESSAGES)
    assert [f.offset for f in out.frames] == [20, 120, 270]
    assert out.used == 20 + 100 + 150 + 200
    assert out.messages == _MESSAGES[:3]


def test_strict_refuses_the_first_message_that_does_not_fit() -> None:
    # Property: the refusal names what the next message needed and what was left.
    out = encrypt_strict(_PAD, 20, _MESSAGES)
    assert out.refusal == Refusal(needed=50, left=len(_PAD) - 470)


def test_strict_with_an_offset_past_the_pad_reports_zero_left() -> None:
    # Property: a stored offset beyond the pad never reports a negative "left".
    out = encrypt_strict(_PAD, len(_PAD) + 30, _MESSAGES)
    assert out.refusal == Refusal(needed=100, left=0)


def test_strict_with_room_for_everything_refuses_nothing() -> None:
    # Property: a pad long enough for the session ends without a refusal.
    out = encrypt_strict(_PAD * 2, 0, _MESSAGES)
    assert out.refusal is None
    assert len(out.frames) == len(_MESSAGES)


def test_strict_on_a_spent_pad_sends_nothing() -> None:
    # Property: when not even the first message fits, nothing is encrypted.
    out = encrypt_strict(_PAD, len(_PAD) - 20, _MESSAGES)
    assert out.frames == () and out.messages == ()
    assert out.used == len(_PAD) - 20
    assert out.refusal == Refusal(needed=100, left=20)


def test_strict_ciphertext_is_message_xor_its_pad_slice() -> None:
    # Property: c = m XOR pad[offset : offset + len(m)].
    out = encrypt_strict(_PAD, 7, _MESSAGES[:1])
    assert out.frames[0].ciphertext == xor_bytes(_MESSAGES[0], _PAD[7:107])


def test_restart_starts_every_message_at_offset_zero() -> None:
    # Property: under `restart` every key is the start of the pad.
    out = encrypt_restart(_PAD, _MESSAGES)
    assert all(f.offset == 0 for f in out.frames)
    assert out.frames[1].ciphertext == xor_bytes(_MESSAGES[1], _PAD[:150])
    assert out.refusal is None


def test_decrypt_undoes_encrypt() -> None:
    # Property: m = c XOR pad[offset : offset + len(c)] gives every message back.
    out = encrypt_strict(_PAD, 3, _MESSAGES)
    assert tuple(decrypt_frame(_PAD, f) for f in out.frames) == out.messages


@pytest.mark.parametrize("frame", [Captured(510, b"abc"), Captured(512, b"a")])
def test_decrypt_past_the_end_of_the_pad_is_a_frame_error(frame: Captured) -> None:
    # Property: an offset or length beyond the pad is refused, never a short key.
    with pytest.raises(FrameError, match="beyond"):
        decrypt_frame(_PAD, frame)
