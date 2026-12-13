"""`make verify`, the control group: what each attack got from the pad used properly.

Step 1 of the lecture aims every attack at the one-time pad session and
its disk image. Eve cannot tell whether she failed; the verifier, who
holds the real messages and pad, can. Each function compares one part
of her control finding with the truth.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.attacks.cribdrag import Placement
from app.attacks.findings import ColumnFinding, ControlFinding, CribFinding, DiskFinding
from app.tuning import CONTROL_MAX_ACCURACY, CRIBS
from app.verify.checks import Check, accuracy, same_shape
from app.xor.core import xor_bytes


def _placement_problems(placements: Sequence[Placement], common: int) -> list[str]:
    """Lists why `placements` do not show one honest try of every listed phrase."""
    problems: list[str] = []
    # Exactly one placement per phrase of CRIBS: Eve tried every phrase.
    if sorted(p.crib for p in placements) != sorted(CRIBS):
        problems.append(
            f"{len(placements)} placements, not one for each of the "
            f"{len(CRIBS)} listed phrases"
        )
    # A drag is defined only where both messages exist (c_1 XOR c_2 over
    # the common length); a placement outside reveals nothing, so it
    # cannot count as a failure to reveal.
    outside = [
        p
        for p in placements
        if len(p.revealed) != len(p.crib)
        or p.offset < 0
        or p.offset + len(p.crib) > common
    ]
    if outside:
        problems.append(f"{len(outside)} placements lie outside the two messages")
    return problems


def check_crib_fails(finding: CribFinding, messages: Sequence[bytes]) -> Check:
    """Checks that every phrase was tried and none revealed true message bytes."""
    name = "crib-drag fails"
    if len(messages) < 2:
        return Check(name, False, "fewer than two one-time-pad messages were sent")
    first, second = messages[0], messages[1]
    placements = finding.placements
    problems = _placement_problems(placements, min(len(first), len(second)))
    if problems:
        return Check(name, False, "; ".join(problems))
    # m_i[offset, offset + l) = revealed would mean the drag worked.
    hits = [
        p
        for p in placements
        if p.revealed
        in (
            first[p.offset : p.offset + len(p.revealed)],
            second[p.offset : p.offset + len(p.revealed)],
        )
    ]
    if hits:
        return Check(
            name,
            False,
            f"{len(hits)} of {len(placements)} placements reveal true message bytes",
        )
    return Check(
        name,
        True,
        f"none of {len(placements)} placements reveals either message's bytes",
    )


def check_column_fails(finding: ColumnFinding, messages: Sequence[bytes]) -> Check:
    """Checks that the column solve stayed at chance on the one-time pad."""
    score = accuracy(finding.plaintexts, messages)
    # An empty finding scores 0 by default, which would pass for doing
    # nothing; Eve must have made a guess as long as every message.
    shaped = same_shape(finding.plaintexts, messages)
    passed = shaped and score <= CONTROL_MAX_ACCURACY
    total = sum(map(len, messages))
    # The measured share depends on the random pad, so a passing row
    # states only the bound; a failing one shows the number.
    detail = (
        f"accuracy at most {CONTROL_MAX_ACCURACY:.0%} over {total} bytes"
        if passed
        else f"accuracy {score:.1%} over {total} bytes "
        f"(at most {CONTROL_MAX_ACCURACY:.0%})"
    )
    if not shaped:
        detail += f", guessed {len(finding.plaintexts)} of {len(messages)} messages"
    return Check("column solve fails", passed, detail)


def check_no_key_length(finding: DiskFinding) -> Check:
    """Checks that no key length was reported as confident on the pad image."""
    return Check(
        "no key length",
        not finding.confident,
        "key length not confident" if not finding.confident else "confident",
    )


def check_no_padding_key(finding: DiskFinding) -> Check:
    """Checks that the last sector of the pad image showed no short period."""
    found = finding.padding_key is not None
    return Check(
        "no padding key",
        not found,
        "a key was read from the padding" if found else "no short period, no key",
    )


def check_decoy(finding: ControlFinding, ciphertext: bytes, pad: bytes) -> Check:
    """Checks that c XOR k' = m' and that k' is not the real pad."""
    name = "decoy key"
    key = finding.decoy_key
    # XOR needs equal lengths; a decoy key of another length opens nothing.
    if len(key) != len(ciphertext) or len(finding.decoy) != len(ciphertext):
        return Check(name, False, "decoy and key are not as long as the ciphertext")
    # c XOR k' = m': the decoy key opens the same ciphertext to the decoy.
    opens = xor_bytes(ciphertext, key) == finding.decoy
    # The real pad bytes of this frame; equal would mean the decoy is the message.
    real = key == pad
    parts = (
        "c XOR k' = m'" if opens else "c XOR k' is not the decoy",
        "k' is the real pad" if real else "k' differs from the real pad",
    )
    return Check(name, opens and not real, f"{', '.join(parts)} ({len(key)} bytes)")
