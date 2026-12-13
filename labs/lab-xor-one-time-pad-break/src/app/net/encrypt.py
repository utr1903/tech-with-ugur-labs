"""Steps 1 and 3 of the lecture: a session encrypted under a pad, and back.

Alice encrypts each message as c = m XOR k, taking k from the pad by
the session's policy: `otp` takes the next unused bytes and refuses
when they run out, `restart` takes the first bytes every time. Bob
decrypts a frame with the same pad and the offset the frame carries.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.errors import FrameError, PadExhaustedError
from app.keys.store import Refusal
from app.keystream.pad import take_restart, take_strict
from app.net.capture import Captured
from app.xor.core import xor_bytes


@dataclass(frozen=True)
class Encrypted:
    """What one session will carry, and what it costs the pad."""

    # The plaintexts that fit, in order; frame i encrypts message i.
    messages: tuple[bytes, ...]
    frames: tuple[Captured, ...]
    # Strict pad bytes spent once these frames are sent.
    used: int
    # The first message that did not fit, or None if all of them did.
    refusal: Refusal | None


def encrypt_strict(pad: bytes, used: int, messages: Sequence[bytes]) -> Encrypted:
    """Encrypts messages under unused pad bytes until the next does not fit."""
    frames: list[Captured] = []
    refusal: Refusal | None = None
    for m in messages:
        try:
            take = take_strict(pad, used, len(m))
        except PadExhaustedError as err:
            # A stored offset past the pad's end gives a negative count;
            # nothing is left, so say 0.
            # Stop at the first message that does not fit: sending it
            # would mean reusing pad bytes, the one thing a pad forbids.
            refusal = Refusal(needed=err.needed, left=max(0, err.left))
            break
        # c = m XOR pad[offset : offset + len(m)]
        frames.append(Captured(take.offset, xor_bytes(m, take.key)))
        used = take.offset + len(m)
    return Encrypted(tuple(messages[: len(frames)]), tuple(frames), used, refusal)


def encrypt_restart(pad: bytes, messages: Sequence[bytes]) -> Encrypted:
    """Encrypts every message from pad offset 0: the mistake of step 3."""
    frames: list[Captured] = []
    for m in messages:
        take = take_restart(pad, len(m))
        # c_i = m_i XOR pad[0 : len(m_i)], the same key bytes every time.
        frames.append(Captured(take.offset, xor_bytes(m, take.key)))
    # Nothing is marked as spent: a restarting sender thinks it never is.
    return Encrypted(tuple(messages), tuple(frames), 0, None)


def decrypt_frame(pad: bytes, frame: Captured) -> bytes:
    """Returns the message a frame carries, using the pad it names."""
    end = frame.offset + len(frame.ciphertext)
    # A slice past the pad's end would silently give a short key; a frame
    # that points outside the pad is malformed, so refuse it.
    if end > len(pad):
        raise FrameError(
            f"the frame reaches pad byte {end}, beyond the {len(pad)}-byte pad"
        )
    # m = c XOR pad[offset : offset + len(c)]
    return xor_bytes(frame.ciphertext, pad[frame.offset : end])
