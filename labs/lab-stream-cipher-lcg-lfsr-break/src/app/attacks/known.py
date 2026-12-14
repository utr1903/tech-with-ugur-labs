"""Steps 1 to 4 of the lecture: what known plaintext gives Eve.

Every message starts with the public header, so under the first
captured message z = c XOR m is keystream for as many bytes as the
header is long. The frame's offset travels in clear, so she also knows
where in the keystream those bytes sit. On a disk image the known
plaintext is the zero blocks that end every tar archive: there
z = c XOR 0 = c.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.errors import AttackError
from app.generators.lcg import WORD_BYTES
from app.net.capture import Captured
from app.tuning import ZERO_TAIL_BYTES
from app.vault.sectors import SECTOR
from app.xor.core import xor_bytes

# The furthest keystream byte a capture may reach before Eve refuses it.
# A session of this lab is about 2,000 bytes, and a secret-modulus key is
# never used past 4 * 2^16 bytes, so 2^20 (1 MiB) leaves room for
# hundreds of reruns under the public modulus. The bound is set by the
# slowest generator: an LFSR is stepped one bit at a time, so reaching
# byte 2^20 (or stepping back from it to bit 0) is 2^23 steps, a matter
# of seconds; an LCG gets there in 2^18 word steps.
MAX_CAPTURE_OFFSET = 2**20


def check_offsets(frames: Sequence[Captured]) -> None:
    """Refuses a capture whose offsets lie outside what the lab produces."""
    # Eve steps a generator up to each offset, so an absurd offset would
    # mean an absurd amount of work. Gaps between frames are allowed:
    # only the range matters.
    for frame in frames:
        end = frame.offset + len(frame.ciphertext)
        if frame.offset < 0:
            raise AttackError(
                f"a captured message sits at keystream byte {frame.offset}: "
                "a keystream offset is never negative"
            )
        if end > MAX_CAPTURE_OFFSET:
            # Many sends without `make keys` walk the keystream this far.
            raise AttackError(
                f"a captured message ends at keystream byte {end}, further along "
                f"the keystream than eve steps a generator in this lab "
                f"({MAX_CAPTURE_OFFSET}): run `make keys` to start fresh"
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


def tail_keystream(image: bytes) -> tuple[int, bytes]:
    """Returns (offset, bytes): the last ZERO_TAIL_BYTES of a sealed image.

    The archive under the image ends in zeros, and c = m XOR z with
    m = 0 gives c = z, so these bytes are keystream bytes at `offset`.
    """
    # An image is whole sectors, and the tail must leave at least one
    # sector of archive in front of it, or there is nothing to read.
    if len(image) % SECTOR != 0:
        raise AttackError(
            f"the image is {len(image)} bytes, not a whole number of "
            f"{SECTOR}-byte sectors"
        )
    if len(image) < ZERO_TAIL_BYTES + SECTOR:
        raise AttackError(
            f"the image is {len(image)} bytes; at least {ZERO_TAIL_BYTES + SECTOR} "
            f"are needed (the {ZERO_TAIL_BYTES}-byte zero tail and a sector before it)"
        )
    offset = len(image) - ZERO_TAIL_BYTES
    return offset, image[offset:]
