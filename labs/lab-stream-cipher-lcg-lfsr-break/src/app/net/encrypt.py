"""Steps 1 to 3 and 6 of the lecture: a session encrypted under a keystream, and back.

Alice encrypts each message as c = m XOR z, taking z from the session's
generator at the next unused byte offset, so no keystream byte is ever
used twice. Bob decrypts a frame with the same key and the offset the
frame carries.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.errors import KeystreamExhaustedError
from app.generators.lcg import MAX_MODULUS, WORD_BYTES, LcgKey
from app.keystream.generator import GeneratorKey, keystream, take_next
from app.net.capture import Captured
from app.tuning import PERIOD_BOUND_WORDS
from app.xor.core import xor_bytes


@dataclass(frozen=True)
class Encrypted:
    """What one session will carry, and where the keystream stands afterwards."""

    frames: tuple[Captured, ...]
    # Keystream bytes spent once these frames are sent: the offset after
    # the last message.
    used: int


def _refuse_past_checked_keystream(
    key: GeneratorKey, used: int, total: int, bound_words: int
) -> None:
    """Refuses a session that would pass the keystream known not to repeat."""
    # Only a secret-modulus LCG is checked at key generation: its state
    # was seen not to return to rho_0 within `bound_words` words, i.e.
    # `bound_words * 4` keystream bytes. Past that the lab claims nothing.
    # The public modulus, the LFSR and the control have no such bound in
    # practice (their period is 2^32, 2^L - 1 or beyond reach).
    if not isinstance(key, LcgKey) or key.modulus == MAX_MODULUS:
        return
    limit = bound_words * WORD_BYTES
    if used + total > limit:
        raise KeystreamExhaustedError(
            f"the checked keystream of this key ({limit} bytes) is used up: "
            "draw new keys with `make keys`"
        )


def encrypt_session(
    key: GeneratorKey,
    used: int,
    messages: Sequence[bytes],
    *,
    bound_words: int = PERIOD_BOUND_WORDS,
) -> Encrypted:
    """Encrypts every message under the keystream bytes that follow `used`."""
    # Refuse before taking a single byte, so a refused session changes nothing.
    _refuse_past_checked_keystream(
        key, used, sum(len(m) for m in messages), bound_words
    )
    frames: list[Captured] = []
    for m in messages:
        # Each message starts where the previous one ended: z comes from
        # offset `used`, then `used` moves on by len(m).
        take = take_next(key, used, len(m))
        # c = m XOR z, with z = keystream[offset : offset + len(m)]
        frames.append(Captured(take.offset, xor_bytes(m, take.key)))
        used = take.offset + len(m)
    return Encrypted(tuple(frames), used)


def decrypt_frame(key: GeneratorKey, frame: Captured) -> bytes:
    """Returns the message a frame carries, using the keystream it names."""
    # m = c XOR z, with z = keystream[offset : offset + len(c)]
    z = keystream(key, frame.offset, len(frame.ciphertext))
    return xor_bytes(frame.ciphertext, z)
