"""Checks for the "it works" group: the real pads open what went out."""

from __future__ import annotations

import random

from app.keys.store import Refusal, Sent
from app.net.capture import Captured
from app.vault.sectors import SECTOR, apply_pad, apply_repeat
from app.verify.works import check_disk, check_otp_wire, check_restart_wire
from app.xor.core import xor_bytes

_PAD = random.Random("works-pad").randbytes(64)
_MESSAGES = (b"first message", b"second one", b"third")


def _strict() -> tuple[Sent, tuple[Captured, ...], int]:
    """A sound strict session: offsets back to back, a refusal recorded."""
    offsets: list[int] = []
    frames: list[Captured] = []
    used = 0
    for m in _MESSAGES:
        offsets.append(used)
        frames.append(Captured(used, xor_bytes(m, _PAD[used : used + len(m)])))
        used += len(m)
    sent = Sent("otp", _MESSAGES, tuple(offsets), Refusal(needed=40, left=36))
    return sent, tuple(frames), used


def test_otp_wire_passes_on_a_sound_session() -> None:
    # Property: decrypts to the sent messages, contiguous offsets, all bytes
    # accounted for, a refusal recorded.
    sent, frames, used = _strict()
    result = check_otp_wire(sent, frames, _PAD, used)
    assert result.passed, result.detail
    assert result.name == "otp wire"
    assert "3 messages" in result.detail


def test_otp_wire_fails_on_a_reused_offset() -> None:
    # Property: a frame that starts on pad bytes already used fails.
    sent, frames, used = _strict()
    m = _MESSAGES[1]
    reused = (frames[0], Captured(0, xor_bytes(m, _PAD[: len(m)])), frames[2])
    sent = Sent("otp", sent.messages, (0, 0, sent.offsets[2]), sent.refusal)
    result = check_otp_wire(sent, reused, _PAD, used)
    assert not result.passed
    assert "offset" in result.detail


def test_otp_wire_fails_without_a_refusal_or_with_a_wrong_count() -> None:
    # Property: no refusal, or spent bytes not equal to bytes sent, fails.
    sent, frames, used = _strict()
    no_refusal = Sent("otp", sent.messages, sent.offsets, None)
    assert not check_otp_wire(no_refusal, frames, _PAD, used).passed
    assert not check_otp_wire(sent, frames, _PAD, used + 1).passed


def test_otp_wire_fails_on_a_refusal_that_does_not_match_the_pad() -> None:
    # Property: the refusal must report left = len(pad) - used, and a
    # message that needed more than that.
    sent, frames, used = _strict()
    wrong_left = Sent("otp", sent.messages, sent.offsets, Refusal(needed=40, left=35))
    result = check_otp_wire(wrong_left, frames, _PAD, used)
    assert not result.passed
    assert "36 left" in result.detail
    fitted = Sent("otp", sent.messages, sent.offsets, Refusal(needed=36, left=36))
    assert not check_otp_wire(fitted, frames, _PAD, used).passed


def test_otp_wire_fails_when_a_message_differs() -> None:
    # Property: one decrypted message unlike the record fails.
    sent, frames, used = _strict()
    other = Sent("otp", (b"first messagE", *_MESSAGES[1:]), sent.offsets, sent.refusal)
    assert not check_otp_wire(other, frames, _PAD, used).passed


def test_otp_wire_fails_on_an_empty_session() -> None:
    # Property: nothing sent proves nothing, so it cannot pass.
    empty = Sent("otp", (), (), Refusal(needed=1, left=0))
    assert not check_otp_wire(empty, (), _PAD, 0).passed


def test_restart_wire_passes_when_every_offset_is_zero() -> None:
    # Property: every frame from offset 0 decrypting to the record passes.
    frames = tuple(Captured(0, xor_bytes(m, _PAD[: len(m)])) for m in _MESSAGES)
    sent = Sent("restart", _MESSAGES, (0, 0, 0), None)
    assert check_restart_wire(sent, frames, _PAD).passed


def test_restart_wire_fails_on_a_nonzero_offset() -> None:
    # Property: a frame that does not restart at 0 fails.
    frames = tuple(Captured(0, xor_bytes(m, _PAD[: len(m)])) for m in _MESSAGES)
    m = _MESSAGES[2]
    moved = (*frames[:2], Captured(1, xor_bytes(m, _PAD[1 : 1 + len(m)])))
    sent = Sent("restart", _MESSAGES, (0, 0, 1), None)
    result = check_restart_wire(sent, moved, _PAD)
    assert not result.passed
    assert "offset" in result.detail


def test_disk_passes_with_the_real_pad_and_fails_with_another() -> None:
    # Property: the real pad unseals every image into its archive; any other does not.
    archive = bytes(range(256)) * (2 * SECTOR // 256)
    pad = random.Random("disk-pad").randbytes(len(archive))
    image = apply_pad(archive, pad)
    assert check_disk("otp disk", ((image, archive),), pad, repeat=False).passed
    other = bytes(len(pad))
    assert not check_disk("otp disk", ((image, archive),), other, repeat=False).passed


def test_disk_under_a_short_key_and_two_snapshots() -> None:
    # Property: the repeat image opens with its key; both snapshots must open.
    archive = bytes(range(256)) * (2 * SECTOR // 256)
    key = b"\x01\x02\x03"
    repeat = apply_repeat(archive, key)
    assert check_disk("repeat disk", ((repeat, archive),), key, repeat=True).passed
    pad = random.Random("snap-pad").randbytes(len(archive))
    pairs = ((apply_pad(archive, pad), archive), (apply_pad(archive, pad), b"x"))
    assert not check_disk("snapshot disk", pairs, pad, repeat=False).passed
