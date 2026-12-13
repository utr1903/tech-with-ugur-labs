"""Steps 1, 3, 4 and 5 of the lecture: the three ways a sender takes key bytes.

`strict` never reuses pad bytes (the one-time pad of step 1), `restart`
begins the pad again for every message (the mistake of step 3, made on
the disk in step 4) and `repeat` cycles a short key (the mistake of
step 5).
"""

from __future__ import annotations

from dataclasses import dataclass

from app.errors import CipherError, PadExhaustedError

# The policy names a sender may be started with.
POLICIES = ("strict", "restart", "repeat")


@dataclass(frozen=True)
class Take:
    """Key bytes handed out for one message, and where in the pad they began."""

    offset: int
    key: bytes


def take_strict(pad: bytes, used: int, length: int) -> Take:
    """Takes the next `length` unused pad bytes after the first `used`."""
    # A negative count would slice from the wrong end of the pad.
    if length < 0 or used < 0:
        raise CipherError("the length and the used count cannot be negative")
    # A message longer than what remains must be refused: reusing pad
    # bytes is exactly what breaks the scheme.
    left = len(pad) - used
    if length > left:
        raise PadExhaustedError(length, left)
    # key = pad[used : used + length]
    return Take(used, pad[used : used + length])


def take_restart(pad: bytes, length: int) -> Take:
    """Takes the first `length` pad bytes again, whatever was used before."""
    # A negative length would slice from the wrong end of the pad.
    if length < 0:
        raise CipherError("the length cannot be negative")
    # Even a restarting sender cannot stretch the pad; all of it is unused.
    if length > len(pad):
        raise PadExhaustedError(length, len(pad))
    # key = pad[0 : length], the same bytes for every message
    return Take(0, pad[:length])


def take_repeat(key: bytes, length: int) -> Take:
    """Cycles the short `key` from its first byte up to `length` bytes."""
    # A negative length would build a wrong, empty key without a word.
    if length < 0:
        raise CipherError("the length cannot be negative")
    # key_i = key[i mod len(key)]; a short key is stretched, not extended.
    if not key:
        raise CipherError("the key is empty, so it cannot be repeated")
    return Take(0, bytes(key[i % len(key)] for i in range(length)))
