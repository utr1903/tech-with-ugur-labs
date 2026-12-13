"""`make verify`, the control group: against the pad used properly, nothing works.

Step 6 of the lecture aims every attack at the one-time pad session and
its disk image. Eve cannot tell whether she failed; the verifier, who
holds the real messages and pad, can. Each function compares one part
of her control finding with the truth.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.attacks.findings import ColumnFinding, ControlFinding, CribFinding, DiskFinding
from app.tuning import CONTROL_MAX_ACCURACY
from app.verify.checks import Check, accuracy, same_shape
from app.xor.core import xor_bytes


def _reveals(revealed: bytes, offset: int, message: bytes) -> bool:
    """Tells whether `revealed` equals `message`'s bytes at `offset`."""
    window = message[offset : offset + len(revealed)]
    # Past a message's end there is nothing to reveal, so no match.
    return len(window) == len(revealed) and window == revealed


def check_crib_fails(finding: CribFinding, messages: Sequence[bytes]) -> Check:
    """Checks that no placement revealed true bytes of either first message."""
    name = "crib-drag fails"
    # A finding that dragged nothing tried nothing; it cannot count as a failure.
    if not finding.placements:
        return Check(name, False, "the control finding holds no placement")
    hits = [
        p
        for p in finding.placements
        if any(_reveals(p.revealed, p.offset, m) for m in messages[:2])
    ]
    count = len(finding.placements)
    if hits:
        return Check(
            name, False, f"{len(hits)} of {count} placements reveal true message bytes"
        )
    return Check(
        name, True, f"none of {count} placements reveals either message's bytes"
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
