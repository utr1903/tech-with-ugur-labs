"""Step 6 of the lecture: both solvers aimed at the control, measured.

The same two attacks as steps 1 to 4 run on keystream known from one
place (the first header on the wire, the zero tail of the disk image).
Nothing here judges the result: it records what each solver returned
and how many bits of keystream it reproduces that it was not fitted on.
The same functions accept on an LFSR capture and on an LCG capture,
which is how the tests show the trace is not empty.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.arith.berlekamp_massey import Register
from app.arith.bits import to_bits
from app.attacks.known import header_keystream, tail_keystream
from app.attacks.known_solve import KnownSolve, solve_known
from app.keystream.generator import keystream
from app.net.capture import Captured
from app.net.format import HEADER
from app.xor.core import xor_bytes

# Bytes 257 to 262 of a ustar header are the format's name and a zero: a
# fact about the file format that anyone knows, not about this folder.
TAR_MAGIC = b"ustar\x00"
TAR_MAGIC_AT = 257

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


@dataclass(frozen=True)
class ControlFinding:
    """The trace of the wire and of the disk image."""

    wire: SolverTrace
    disk: SolverTrace


def _agreeing_bits(a: bytes, b: bytes) -> int:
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


def _held_out_wire(solved: KnownSolve, frames: Sequence[Captured]) -> tuple[int, int]:
    """Counts the header bits of the other frames the solvers reproduce."""
    others = [(f.offset, header_keystream(f, HEADER)) for f in frames[1:]]
    total = 8 * len(HEADER) * len(others)
    if solved.key is not None:
        # The generator is run to each frame's own offset.
        matched = sum(
            _agreeing_bits(keystream(solved.key, offset, len(HEADER)), actual)
            for offset, actual in others
        )
        return total, matched
    # No generator accepted: the shortest register for the first header,
    # whether accepted or not, is run forward from where that header ends
    # to each other header that lies within FORWARD_LIMIT_BITS.
    start = 8 * (frames[0].offset + len(HEADER))
    reach = [
        (8 * offset - start, to_bits(actual))
        for offset, actual in others
        if 8 * offset - start + 8 * len(HEADER) <= FORWARD_LIMIT_BITS
    ]
    ahead = max((gap + len(bits) for gap, bits in reach), default=0)
    predicted = extend_register(solved.fit.register, solved.bits, ahead)
    matched = sum(
        sum(p == a for p, a in zip(predicted[gap : gap + len(bits)], bits, strict=True))
        for gap, bits in reach
    )
    return total, matched


def wire_trace(frames: Sequence[Captured]) -> SolverTrace:
    """Aims both solvers at the first header of a capture."""
    z = header_keystream(frames[0], HEADER)
    solved = solve_known(z, frames[0].offset, public_modulus=True)
    total, matched = _held_out_wire(solved, frames)
    return _trace(len(z), solved, total, matched)


def disk_trace(image: bytes) -> SolverTrace:
    """Aims both solvers at the zero tail of an image and checks the tar magic."""
    offset, tail = tail_keystream(image)
    solved = solve_known(tail, offset, public_modulus=False)
    seen = image[TAR_MAGIC_AT : TAR_MAGIC_AT + len(TAR_MAGIC)]
    # m = c XOR z at the magic's bytes. With no generator Eve has no
    # keystream for them, so the bytes are taken as they are (z = 0): the
    # count is of ciphertext bits that happen to equal the magic's bits.
    if solved.key is None:
        guess = seen
    else:
        guess = xor_bytes(seen, keystream(solved.key, TAR_MAGIC_AT, len(TAR_MAGIC)))
    return _trace(
        len(tail), solved, 8 * len(TAR_MAGIC), _agreeing_bits(guess, TAR_MAGIC)
    )


def _trace(known: int, solved: KnownSolve, total: int, matched: int) -> SolverTrace:
    """Collects the numbers of one run into a trace."""
    return SolverTrace(
        known_bytes=known,
        lcg_gcd=solved.modulus.gcd,
        lcg_modulus=solved.modulus.modulus,
        lfsr_length=solved.fit.register.length,
        lfsr_accepted=solved.fit.accepted,
        held_out_bits=total,
        held_out_matched=matched,
    )
