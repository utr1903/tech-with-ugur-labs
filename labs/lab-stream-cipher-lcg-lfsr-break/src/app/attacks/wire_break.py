"""Steps 1 to 3 of the lecture: a rebuilt generator read over the whole capture.

Whatever solver produced the key, the payoff is the same: decrypt every
captured message, count how many of the other messages' headers come
out right (the check Eve can do without any truth), and write down the
keystream bytes that alice will use next.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.attacks.known import check_offsets
from app.generators.lcg import LcgKey
from app.generators.lfsr import LfsrKey
from app.keystream.generator import keystream
from app.net.capture import Captured
from app.net.encrypt import decrypt_frame
from app.tuning import PREDICTED_BYTES


@dataclass(frozen=True)
class WireFinding:
    """What Eve found in one captured session, and what she predicts."""

    session: str
    key: LcgKey | LfsrKey | None  # None: no generator was accepted
    known_bytes: int  # header bytes used
    # 0: no generator accepted; 1: a unique one; N > 1: that many multipliers fit
    multipliers: int
    messages: tuple[bytes, ...]  # every frame decrypted with the key
    headers_reproduced: int  # frames after the first that start with the header
    predicted_offset: int  # first keystream byte after the capture
    predicted: bytes  # PREDICTED_BYTES bytes from there


def capture_end(frames: Sequence[Captured]) -> int:
    """Returns the first keystream byte no captured message used."""
    # Each message spends offset .. offset + len(c) - 1.
    return max(f.offset + len(f.ciphertext) for f in frames)


def read_with(
    key: LcgKey | LfsrKey,
    frames: Sequence[Captured],
    header: bytes,
    *,
    session: str,
    known_bytes: int,
    multipliers: int,
) -> WireFinding:
    """Decrypts every frame with `key` and predicts the bytes after the capture."""
    # Refuse an absurd offset before stepping the generator to it.
    check_offsets(frames)
    # m = c XOR z, with z taken at the offset each frame carries.
    messages = tuple(decrypt_frame(key, f) for f in frames)
    # The first header was the known plaintext; the others are the check.
    reproduced = sum(m.startswith(header) for m in messages[1:])
    end = capture_end(frames)
    return WireFinding(
        session=session,
        key=key,
        known_bytes=known_bytes,
        multipliers=multipliers,
        messages=messages,
        headers_reproduced=reproduced,
        predicted_offset=end,
        predicted=keystream(key, end, PREDICTED_BYTES),
    )


def nothing_found(
    frames: Sequence[Captured], *, session: str, known_bytes: int
) -> WireFinding:
    """The finding when no generator was accepted: nothing read, nothing predicted."""
    return WireFinding(
        session=session,
        key=None,
        known_bytes=known_bytes,
        multipliers=0,
        messages=(),
        headers_reproduced=0,
        predicted_offset=capture_end(frames),
        predicted=b"",
    )
