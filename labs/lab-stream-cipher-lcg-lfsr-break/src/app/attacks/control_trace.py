"""Step 6 of the lecture: both solvers aimed at the control, measured.

The same two attacks as steps 1 to 4 run on keystream known from one
place (the first header on the wire, the zero tail of the disk image).
Nothing here judges the result: it records what each solver returned,
the bits it predicted for keystream it was not fitted on, and how many
of them came out right. The predicted bits are kept so the verifier can
count the matches again against the true keystream. The same functions
accept on an LFSR capture and on an LCG capture, which is how the tests
show the trace is not empty.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.arith.berlekamp_massey import Register
from app.arith.bits import from_bits, to_bits
from app.attacks.known import header_keystream, tail_keystream
from app.attacks.known_solve import KnownSolve, solve_known
from app.generators.lcg import LcgKey
from app.generators.lfsr import LfsrKey
from app.keystream.generator import keystream
from app.net.capture import Captured
from app.net.format import HEADER
from app.xor.core import xor_bytes

# Of the 1,024 known bytes at the end of an image, the solvers are fitted
# on the first half and the second half is held out.
DISK_FIT_BYTES = 512

# How far past the known bits a register is run forward when it is the
# only thing Eve has: 2^17 bits (16 KiB) covers every message of a
# session, which ends within about 2,300 bytes of its first header.
FORWARD_LIMIT_BITS = 2**17


@dataclass(frozen=True)
class SolverTrace:
    """What both solvers returned on one medium, as plain numbers."""

    known_bytes: int
    lcg_gcd: int  # gcd of the terms
    lcg_modulus: int | None  # the divisor of the gcd that fit, or None
    lfsr_length: int  # Lambda of the known bits
    lfsr_accepted: bool
    held_out_bits: int  # bits compared that no solver was fitted on
    held_out_matched: int  # how many of them came out right
    method: str  # what predicted them: "lcg", "lfsr" (accepted) or "none"
    held_out_predicted: bytes  # the predicted bits, in the order compared


@dataclass(frozen=True)
class ControlFinding:
    """The trace of the wire and of the disk image."""

    wire: SolverTrace
    disk: SolverTrace


@dataclass(frozen=True)
class HeldOut:
    """The held-out bits as predicted, and how many matched the keystream."""

    bits: int
    matched: int
    predicted: bytes


def agreeing_bits(a: bytes, b: bytes) -> int:
    """Returns how many of the bits of `a` and `b` are equal."""
    return 8 * len(a) - int.from_bytes(xor_bytes(a, b), "big").bit_count()


def extend_register(register: Register, bits: Sequence[int], count: int) -> list[int]:
    """Runs `register` forward from the end of `bits` and returns `count` more bits."""
    # A register of length 0 produces only zeros.
    if register.length == 0:
        return [0] * count
    length = register.length
    mask = (1 << length) - 1
    # sigma_{i+L} = XOR_j tau_j * sigma_{i+L-j}: the taps of T(X) without
    # the constant term, applied to the window of the last L bits.
    taps = register.polynomial >> 1
    window = 0
    for bit in bits[-length:]:
        window = (window << 1) | bit
    out: list[int] = []
    for _ in range(count):
        new = (window & taps).bit_count() & 1
        out.append(new)
        window = ((window << 1) & mask) | new
    return out


def held_out(
    solved: KnownSolve,
    known_at: int,
    known_len: int,
    segments: Sequence[tuple[int, bytes]],
) -> HeldOut:
    """Predicts keystream the solvers never saw and counts the matching bits.

    `segments` are (byte offset, keystream bytes) after the known bytes,
    which sit at `known_at` and are `known_len` long. With an accepted
    generator every segment is regenerated and compared. Without one the
    shortest register is run forward from the known bits; a segment more
    than FORWARD_LIMIT_BITS away is out of reach and is left out of the
    count and of the predicted bits, not scored as a miss.
    """
    if solved.key is not None:
        guesses = [keystream(solved.key, offset, len(a)) for offset, a in segments]
        matched = sum(
            agreeing_bits(guess, actual)
            for guess, (_, actual) in zip(guesses, segments, strict=True)
        )
        predicted = b"".join(guesses)
        return HeldOut(8 * len(predicted), matched, predicted)
    # Bits between the end of the known bytes and each segment's start.
    start = 8 * (known_at + known_len)
    reach = [
        (8 * offset - start, to_bits(actual))
        for offset, actual in segments
        if 8 * (offset + len(actual)) - start <= FORWARD_LIMIT_BITS
    ]
    ahead = max((gap + len(bits) for gap, bits in reach), default=0)
    forward = extend_register(solved.fit.register, solved.bits, ahead)
    # Each segment's bits are cut from the run at that segment's gap.
    guessed = [forward[gap : gap + len(bits)] for gap, bits in reach]
    matched = sum(
        sum(p == a for p, a in zip(guess, bits, strict=True))
        for guess, (_, bits) in zip(guessed, reach, strict=True)
    )
    predicted = from_bits([bit for guess in guessed for bit in guess])
    return HeldOut(8 * len(predicted), matched, predicted)


def wire_trace(frames: Sequence[Captured]) -> SolverTrace:
    """Aims both solvers at the first header; the other headers are held out."""
    z = header_keystream(frames[0], HEADER)
    solved = solve_known(z, frames[0].offset, public_modulus=True)
    others = [(f.offset, header_keystream(f, HEADER)) for f in frames[1:]]
    held = held_out(solved, frames[0].offset, len(z), others)
    return _trace(len(z), solved, held)


def disk_trace(image: bytes) -> SolverTrace:
    """Fits both solvers on half of the zero tail; the other half is held out."""
    offset, tail = tail_keystream(image)
    fit, rest = tail[:DISK_FIT_BYTES], tail[DISK_FIT_BYTES:]
    solved = solve_known(fit, offset, public_modulus=False)
    held = held_out(solved, offset, len(fit), [(offset + len(fit), rest)])
    return _trace(len(fit), solved, held)


def _trace(known: int, solved: KnownSolve, held: HeldOut) -> SolverTrace:
    """Collects the numbers of one run into a trace."""
    # Which generator was accepted follows from the key that was used.
    method = {LfsrKey: "lfsr", LcgKey: "lcg"}.get(type(solved.key), "none")
    return SolverTrace(
        known_bytes=known,
        lcg_gcd=solved.modulus.gcd,
        lcg_modulus=solved.modulus.modulus,
        lfsr_length=solved.fit.register.length,
        lfsr_accepted=solved.fit.accepted,
        held_out_bits=held.bits,
        held_out_matched=held.matched,
        method=method,
        held_out_predicted=held.predicted,
    )
