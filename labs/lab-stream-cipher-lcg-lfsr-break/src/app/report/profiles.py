"""Closing step of the lecture: the linear complexity profile of four keystreams.

The profile of a bit string lists, for n = 1, 2, 3, ..., the length of the
shortest LFSR that produces its first n bits (Berlekamp-Massey keeps this
number as it goes). A register of length L stops climbing at L; random
bits climb like n / 2. The profiles are measured on fresh keys, never on
the keys of a session.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.arith.berlekamp_massey import complexity_profile
from app.arith.bits import to_bits
from app.errors import ReportError
from app.generators.hashctr import HashKey
from app.generators.lcg import LcgKey
from app.generators.lfsr import LfsrKey
from app.keys.draw import Entropy, draw_hash, draw_lcg_secret, draw_lfsr
from app.keystream.generator import keystream
from app.tuning import REPORT_LFSR_LENGTH


@dataclass(frozen=True)
class Profile:
    """One keystream's linear complexity after 1, 2, ... bits."""

    label: str
    complexity: tuple[int, ...]


def keystream_profiles(
    lfsr: LfsrKey,
    lcg: LcgKey,
    control: HashKey,
    random_bytes: bytes,
    bits: int,
) -> tuple[Profile, ...]:
    """Returns the profiles of the first `bits` bits of four keystreams.

    In order: the LFSR, the LCG (its bytes read as bits), the SHA-256
    counter keystream and `random_bytes`.
    """
    # The keystreams are cut in bytes, so the bit count must be whole bytes.
    if bits <= 0 or bits % 8 != 0 or len(random_bytes) * 8 < bits:
        raise ReportError(
            f"the profiles need a positive number of whole bytes of bits "
            f"({bits} asked, {len(random_bytes)} random bytes given)"
        )
    size = bits // 8
    # Every line is measured on the first bits of its keystream from byte 0.
    streams = (
        (f"LFSR, length L = {lfsr.length}", keystream(lfsr, 0, size)),
        ("LCG, secret modulus (its bytes as bits)", keystream(lcg, 0, size)),
        ("SHA-256 counter keystream", keystream(control, 0, size)),
        ("operating-system random bytes", random_bytes[:size]),
    )
    return tuple(
        Profile(label, complexity_profile(to_bits(data))) for label, data in streams
    )


def draw_profiles(entropy: Entropy, bits: int) -> tuple[Profile, ...]:
    """Draws fresh keys and random bytes from `entropy` and profiles them."""
    # The secret-modulus tier is the LCG of the profile: its bytes are the
    # ones Eve works from when the modulus is hidden.
    return keystream_profiles(
        draw_lfsr(REPORT_LFSR_LENGTH, entropy),
        draw_lcg_secret(entropy),
        draw_hash(entropy),
        entropy(bits // 8),
        bits,
    )
