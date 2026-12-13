"""Steps 1 to 3 of the lecture: what one known header gives Eve.

Every message starts with the public header, so under the first
captured message z = c XOR m is keystream for as many bytes as the
header is long. The frame's offset travels in clear, so she also knows
where in the keystream those bytes sit.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.errors import AttackError
from app.generators.lcg import WORD_BYTES
from app.net.capture import Captured
from app.xor.core import xor_bytes

# The furthest keystream byte a capture may reach before Eve refuses it.
# A session of this lab is about 2,000 bytes, and a secret-modulus key is
# never used past 4 * 2^16 bytes, so 2^24 (16 MiB) leaves room for
# thousands of reruns under the public modulus while keeping every
# generator Eve runs to a few seconds at most.
MAX_CAPTURE_OFFSET = 2**24


def check_offsets(frames: Sequence[Captured]) -> None:
    """Refuses a capture whose offsets lie outside what the lab produces."""
    # Eve steps a generator up to each offset, so an absurd offset would
    # mean an absurd amount of work. Gaps between frames are allowed:
    # only the range matters.
    for frame in frames:
        end = frame.offset + len(frame.ciphertext)
        if frame.offset < 0 or end > MAX_CAPTURE_OFFSET:
            raise AttackError(
                f"a captured message sits at keystream byte {frame.offset}, "
                f"outside 0..{MAX_CAPTURE_OFFSET}: the capture is not one this "
                "lab produces"
            )


def header_keystream(frame: Captured, header: bytes) -> bytes:
    """Returns z = c XOR m for the header bytes at the start of `frame`."""
    # A message shorter than the header gives only part of it, and the
    # solvers are measured for the whole header.
    if len(frame.ciphertext) < len(header):
        raise AttackError(
            f"the first captured message is {len(frame.ciphertext)} bytes, "
            f"shorter than the known header of {len(header)} bytes"
        )
    # z_i = c_i XOR m_i on the bytes where m is known.
    return xor_bytes(frame.ciphertext[: len(header)], header)


def whole_words(keystream: bytes, offset: int) -> tuple[int, tuple[int, ...]]:
    """Cuts keystream bytes starting at byte `offset` into whole LCG words.

    Returns (q, words): words[0] is keystream word q, which is rho_{q+1}.
    """
    # Byte offset o lies in word o // 4. If o is not a multiple of 4, the
    # first (-o) mod 4 bytes are the tail of a word whose front Eve never
    # saw, so they are skipped: the first whole word starts at o + skip.
    skip = (-offset) % WORD_BYTES
    first = (offset + skip) // WORD_BYTES
    usable = keystream[skip:]
    # Every word is four bytes, most significant first; a partial word at
    # the end is dropped for the same reason as the one at the front.
    count = len(usable) // WORD_BYTES
    words = tuple(
        int.from_bytes(usable[i * WORD_BYTES : (i + 1) * WORD_BYTES], "big")
        for i in range(count)
    )
    return first, words
