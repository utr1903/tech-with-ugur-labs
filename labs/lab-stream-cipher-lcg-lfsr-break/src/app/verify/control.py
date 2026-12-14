"""`make verify` for step 6: the control finding read as a record, and one measurement.

Both solvers were aimed at a hash-counter keystream; Eve's finding
records what they returned, the held-out bits her predictor produced
and how many of them she says matched. The verifier does not run
solvers. It checks what it can against the truth: that the held-out
bits counted are the ones the session and the image provide, that the
matched count lies between 0 and them, that the count is what her
predicted bits give against the true keystream at those positions
(regenerated here from the control key), and that no piece of either
control key is anywhere in the file. An honest count passes whether it
is near half or every bit: what the solvers returned is printed as
recorded, next to what guessing would give, and an accepted generator
that matched every bit would be printed as such, not hidden.

One row is about the comparison keystream itself: the shortest register
that produces its first CONTROL_BITS bits, computed here from the true
key, held to a band around half that length.
"""

from __future__ import annotations

from app.arith.berlekamp_massey import berlekamp_massey
from app.arith.bits import to_bits
from app.attacks.control_trace import (
    DISK_FIT_BYTES,
    ControlFinding,
    SolverTrace,
    agreeing_bits,
)
from app.keystream.generator import GeneratorKey, keystream
from app.net.format import HEADER
from app.tuning import CONTROL_BITS, CONTROL_TOLERANCE, ZERO_TAIL_BYTES
from app.verify.report import Check, TargetResult, stale_hint
from app.verify.truth import ControlTruth

# The row that searches the findings file for key material.
KEY_ROW = "control key bytes in the file"

# Bytes per piece of a key searched for: eight bytes, sixteen hex digits,
# far too many to turn up in the file by chance.
_PIECE = 8

# Every row of the control target is under this name.
_TARGET = "control"


# Where held-out keystream sits: (byte offset, length) pairs, in the
# order Eve compared them.
type Positions = tuple[tuple[int, int], ...]


def held_out_positions(truth: ControlTruth) -> dict[str, Positions]:
    """The keystream each medium holds out, from what was sent and sealed."""
    # The second half of the image's last ZERO_TAIL_BYTES bytes.
    disk_at = truth.archive_bytes - ZERO_TAIL_BYTES + DISK_FIT_BYTES
    return {
        # The header of every message after the first, in the order sent.
        "wire": tuple((offset, len(HEADER)) for offset in truth.offsets[1:]),
        "disk": ((disk_at, ZERO_TAIL_BYTES - DISK_FIT_BYTES),),
    }


def held_out_bits(truth: ControlTruth) -> dict[str, int]:
    """The bits each medium holds out: 8 bits per held-out byte."""
    return {
        medium: 8 * sum(length for _, length in positions)
        for medium, positions in held_out_positions(truth).items()
    }


def recomputed_row(
    medium: str, key: GeneratorKey, positions: Positions, trace: SolverTrace
) -> Check:
    """Eve's matched count next to the count her predicted bits really give."""
    name = f"{medium}: held-out bits matched: recomputed from the key"
    # The true keystream at the held-out positions, from the true key.
    true = b"".join(keystream(key, offset, length) for offset, length in positions)
    predicted = trace.held_out_predicted
    # Predicted bits of another length are not a prediction of these bits.
    if len(predicted) != len(true):
        return Check(
            _TARGET,
            name,
            f"{8 * len(true)} predicted bits",
            f"{8 * len(predicted)} predicted bits",
            False,
        )
    # matched = number of i with predicted_i = z_i, counted here again.
    recomputed = agreeing_bits(predicted, true)
    return Check(
        _TARGET,
        name,
        str(recomputed),
        str(trace.held_out_matched),
        recomputed == trace.held_out_matched,
    )


def _count_rows(medium: str, trace: SolverTrace, expected: int) -> tuple[Check, ...]:
    """The bits counted against the truth, and the matched count within them."""
    bits, matched = trace.held_out_bits, trace.held_out_matched
    counted = Check(
        _TARGET,
        f"{medium}: held-out bits counted",
        str(expected),
        str(bits),
        bits == expected,
    )
    # 0 <= matched <= bits, and no bits at all is not a measurement.
    in_range = Check(
        _TARGET,
        f"{medium}: held-out bits matched, in range",
        f"0..{bits}" if bits > 0 else "some bits compared",
        str(matched),
        bits > 0 and 0 <= matched <= bits,
    )
    return counted, in_range


def _pieces(secrets: tuple[bytes, ...]) -> list[str]:
    """Every run of _PIECE consecutive bytes of every secret, as hex."""
    return [
        secret[i : i + _PIECE].hex()
        for secret in secrets
        for i in range(len(secret) - _PIECE + 1)
    ]


def _key_row(truth: ControlTruth, text: str) -> Check:
    """Counts the pieces of the control keys that appear in the file's text."""
    pieces = _pieces(truth.secrets)
    # The findings codec writes bytes as hex, so hex is what is searched
    # for; either case counts, hence the lowered text.
    lowered = text.lower()
    found = sum(piece in lowered for piece in pieces)
    return Check(
        _TARGET, KEY_ROW, f"0 of {len(pieces)}", f"{found} of {len(pieces)}", found == 0
    )


def complexity_row(medium: str, key: GeneratorKey) -> Check:
    """The shortest register for CONTROL_BITS bits of `key`'s keystream."""
    bits = to_bits(keystream(key, 0, CONTROL_BITS // 8))
    length = berlekamp_massey(bits).length
    half = CONTROL_BITS // 2
    # |Lambda - n/2| <= CONTROL_TOLERANCE, with n = CONTROL_BITS.
    return Check(
        _TARGET,
        f"{medium}: shortest register for {CONTROL_BITS} keystream bits",
        f"{half} give or take {CONTROL_TOLERANCE}",
        str(length),
        abs(length - half) <= CONTROL_TOLERANCE,
    )


def _notes(medium: str, trace: SolverTrace) -> tuple[str, ...]:
    """What the solvers returned on one medium, as recorded."""
    modulus = "none" if trace.lcg_modulus is None else str(trace.lcg_modulus)
    accepted = "yes" if trace.lfsr_accepted else "no"
    bits = trace.held_out_bits
    return (
        f"{medium}: modulus from the gcd rule: {modulus} (gcd {trace.lcg_gcd})",
        f"{medium}: LFSR register accepted: {accepted} (length {trace.lfsr_length})",
        # A coin flip per bit would match about half of them.
        f"{medium}: held-out bits matched: {trace.held_out_matched} of {bits}; "
        f"guessing gives about {bits // 2}",
    )


def control_result(
    truth: ControlTruth, found: ControlFinding, text: str
) -> TargetResult:
    """The rows and the recorded numbers of the control finding."""
    media = (("wire", truth.wire, found.wire), ("disk", truth.disk, found.disk))
    expected = held_out_bits(truth)
    positions = held_out_positions(truth)
    # Per medium: bits counted, matched in range, matched recomputed.
    counts = tuple(
        row
        for medium, key, trace in media
        for row in (
            *_count_rows(medium, trace, expected[medium]),
            recomputed_row(medium, key, positions[medium], trace),
        )
    )
    checks = (
        *counts,
        _key_row(truth, text),
        complexity_row("wire", truth.wire),
        complexity_row("disk", truth.disk),
    )
    notes = [note for medium, _, trace in media for note in _notes(medium, trace)]
    # Only the count rows depend on the record: the other three are
    # computed from the true keys or search for them, and pass for any
    # record. If none of the counts matches, the file is not a record
    # this break wrote for this session.
    if all(not check.passed for check in counts):
        notes.append(stale_hint(_TARGET, "send or seal"))
    return TargetResult(_TARGET, checks, tuple(notes), ran=True)
