"""`make verify` for step 6: the control finding read as a record, not a result.

Both solvers were aimed at a hash-counter keystream; Eve's finding
records what they returned. The verifier cannot recompute how many
held-out bits her predictor matched without running it, and it does not
run solvers. So it checks what it can check against the truth: that the
counts are counts (between 0 and the bits compared) and that no piece
of either control key is anywhere in the file. What the solvers returned
is printed as recorded, next to what guessing would give; an accepted
generator that matched every bit would be printed as such, not hidden.
"""

from __future__ import annotations

from app.attacks.control_trace import ControlFinding, SolverTrace
from app.verify.report import Check, TargetResult, stale_hint
from app.verify.truth import ControlTruth

# The row that searches the findings file for key material.
KEY_ROW = "control key bytes in the file"

# Bytes per piece of a key searched for: eight bytes, sixteen hex digits,
# far too many to turn up in the file by chance.
_PIECE = 8

# Every row of the control target is under this name.
_TARGET = "control"


def _range_row(medium: str, trace: SolverTrace) -> Check:
    """Checks that the held-out count lies between 0 and the bits compared."""
    bits, matched = trace.held_out_bits, trace.held_out_matched
    return Check(
        _TARGET,
        f"{medium}: held-out bits matched, in range",
        f"0..{bits}",
        str(matched),
        0 <= matched <= bits,
    )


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
    # Hex in either case counts, so the search is on the lowered text.
    lowered = text.lower()
    found = sum(piece in lowered for piece in pieces)
    return Check(
        _TARGET, KEY_ROW, f"0 of {len(pieces)}", f"{found} of {len(pieces)}", found == 0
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
    media = (("wire", found.wire), ("disk", found.disk))
    checks = (*(_range_row(m, t) for m, t in media), _key_row(truth, text))
    notes = [note for medium, trace in media for note in _notes(medium, trace)]
    # Not one row matches: the file is not a record this break wrote.
    if all(not check.passed for check in checks):
        notes.append(stale_hint(_TARGET))
    return TargetResult(_TARGET, checks, tuple(notes), ran=True)
