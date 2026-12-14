"""Step 4 of the lecture: an image read from its last sector to its first.

With the generator solved at the tail, Eve steps it in reverse. The
archive under the tail is zeros (that is how the keystream was read), so
she only has to produce the keystream for the bytes in front of it, last
word or bit first, and XOR it onto the image: m = c XOR z.
"""

from __future__ import annotations

import hashlib
import io
import tarfile
from dataclasses import dataclass

from app.attacks.disk_solve import TailSolve, solve_tail
from app.attacks.known import tail_keystream
from app.generators.lcg import WORD_BYTES, LcgKey, lcg_previous
from app.generators.lfsr import LfsrKey, lfsr_previous
from app.tuning import ZERO_TAIL_BYTES

# Bytes 257 to 262 of a ustar header: the format's own name and a zero.
_MAGIC = b"ustar\x00"
_MAGIC_AT = 257


@dataclass(frozen=True)
class ImageFinding:
    """What Eve found in one disk image."""

    family: str  # "lcg" or "lfsr"
    key: LcgKey | LfsrKey | None  # positioned at byte 0; None: nothing accepted
    multipliers: int  # 1 unless the LCG congruence had several solutions
    archive_sha256: str  # of the decrypted image; "" if key is None
    files: tuple[str, ...]  # entry names read from the decrypted archive
    magic_ok: bool  # bytes 257..262 of the decryption read "ustar\0"


@dataclass(frozen=True)
class ImageBreak:
    """One image broken: the solve at the tail, what it decrypted, the finding."""

    solved: TailSolve
    plain: bytes  # the decrypted image; empty when nothing was accepted
    finding: ImageFinding


@dataclass(frozen=True)
class DiskFinding:
    """Both images of step 4."""

    lcg: ImageFinding
    lfsr: ImageFinding


def _back_lcg(image: bytes, key: LcgKey, end: int) -> tuple[bytes, LcgKey]:
    """Decrypts bytes 0 .. end-1 by running an LCG back from word end/4 - 1."""
    # key.start is rho_q, the state before the tail's first word q, so it
    # is word q - 1 itself: the last word in front of the tail.
    state = key.start
    words: list[bytes] = []
    for index in range(end // WORD_BYTES - 1, -1, -1):
        z = state.to_bytes(WORD_BYTES, "big")
        cipher = image[index * WORD_BYTES : (index + 1) * WORD_BYTES]
        words.append(bytes(c ^ k for c, k in zip(cipher, z, strict=True)))
        # rho_i = alpha^-1 * (rho_{i+1} - beta) mod mu
        state = lcg_previous(key, state)
    # After q steps back the state is rho_0, the key's start.
    start = LcgKey(key.multiplier, key.increment, key.modulus, state)
    return b"".join(reversed(words)), start


def _back_lfsr(image: bytes, key: LfsrKey, end: int) -> tuple[bytes, LfsrKey]:
    """Decrypts bytes 0 .. end-1 by running an LFSR back from bit 8 * end."""
    window = key.state
    top = key.length - 1
    plain = bytearray(end)
    for byte in range(end - 1, -1, -1):
        # Byte b holds sigma_{8b} (the high bit) to sigma_{8b+7}, so
        # going down the first bit met is the lowest one.
        z = 0
        for shift in range(8):
            # W_{i-1} from W_i; its top bit is sigma_{i-1}.
            window = lfsr_previous(key, window)
            z |= (window >> top) << shift
        plain[byte] = image[byte] ^ z
    # After 8 * end steps back the window is sigma_0 .. sigma_{L-1}.
    return bytes(plain), LfsrKey(key.length, key.polynomial, window)


def walk_back(
    image: bytes, tail_key: LcgKey | LfsrKey
) -> tuple[bytes, LcgKey | LfsrKey]:
    """Returns the decrypted image and the key reached at byte 0."""
    end, _ = tail_keystream(image)
    # The archive under the tail is zeros: m = 0 there, whatever z is.
    if isinstance(tail_key, LcgKey):
        plain, start = _back_lcg(image, tail_key, end)
        return plain + bytes(ZERO_TAIL_BYTES), start
    plain, start_lfsr = _back_lfsr(image, tail_key, end)
    return plain + bytes(ZERO_TAIL_BYTES), start_lfsr


def read_archive(plain: bytes) -> tuple[tuple[str, ...], bool]:
    """Returns the entry names of a tar archive and whether it says ustar."""
    # The standard library reads the names; nothing is extracted to disk.
    # Mode "r:" reads a plain tar only: the decrypted bytes come from an
    # image Eve did not write, so nothing in them is ever decompressed.
    try:
        with tarfile.open(fileobj=io.BytesIO(plain), mode="r:") as tar:
            names = tuple(member.name for member in tar.getmembers())
    except (tarfile.TarError, EOFError):
        return (), False
    return names, plain[_MAGIC_AT : _MAGIC_AT + len(_MAGIC)] == _MAGIC


def finding_from(
    solved: TailSolve, plain: bytes, start: LcgKey | LfsrKey
) -> ImageFinding:
    """Builds the finding for an image that was decrypted."""
    names, magic_ok = read_archive(plain)
    return ImageFinding(
        family=solved.family,
        key=start,
        multipliers=solved.multipliers,
        archive_sha256=hashlib.sha256(plain).hexdigest(),
        files=names,
        magic_ok=magic_ok,
    )


def nothing_found(family: str) -> ImageFinding:
    """The finding when no generator was accepted: nothing decrypted."""
    return ImageFinding(family, None, 0, "", (), False)


def break_image(image: bytes, family: str) -> ImageBreak:
    """Solves the generator at the tail and reads the image backwards."""
    solved = solve_tail(image, family)
    # Nothing accepted at the tail: there is nothing to decrypt.
    if solved.key is None:
        return ImageBreak(solved, b"", nothing_found(family))
    # The whole image from the last sector to the first, by stepping back.
    plain, start = walk_back(image, solved.key)
    return ImageBreak(solved, plain, finding_from(solved, plain, start))
