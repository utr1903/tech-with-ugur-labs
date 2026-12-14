"""`make verify` for steps 1 to 3: a wire finding next to alice's truth.

The rebuilt generator is compared with the key over every keystream byte
alice has used and the bytes she will use next; every message Eve read
with the one alice sent; and the bytes Eve predicted with the keystream
at the offset where alice's next session will start. The verifier only
compares: it never runs a solver itself.
"""

from __future__ import annotations

from app.attacks.wire_break import WireFinding
from app.errors import VerificationError
from app.generators.lcg import LcgKey
from app.generators.lfsr import LfsrKey
from app.keystream.generator import keystream
from app.tuning import PREDICTED_BYTES
from app.verify.key_checks import lcg_checks, lfsr_checks, row, short_hash
from app.verify.report import Check, TargetResult, stale_hint
from app.verify.truth import WireTruth

# The wire breaks, and the generator each one rebuilds.
WIRE_TARGETS = ("lcg", "lcg-secret", "lfsr")


def _key_rows(
    target: str, truth: WireTruth, found: WireFinding, span: int
) -> tuple[tuple[Check, ...], tuple[str, ...]]:
    """The rows comparing Eve's generator with the session's key."""
    if target == "lfsr" and isinstance(truth.key, LfsrKey):
        return lfsr_checks(target, "", truth.key, found.key, span=span), ()
    if target != "lfsr" and isinstance(truth.key, LcgKey):
        # Only the secret modulus can leave several multipliers.
        multipliers = found.multipliers if target == "lcg-secret" else None
        return lcg_checks(
            target, "", truth.key, found.key, multipliers=multipliers, span=span
        )
    raise VerificationError(f"the {target} key is of the wrong family; run `make keys`")


def _messages_row(target: str, truth: WireTruth, found: WireFinding) -> Check:
    """How many of the sent messages Eve read exactly, as "k of n"."""
    sent = truth.sent.messages
    # 0 of 0 would agree about nothing: a record without messages fails.
    if not sent:
        return Check(
            target, "messages", "nothing was sent", f"{len(found.messages)} read", False
        )
    expected = f"{len(sent)} of {len(sent)}"
    if found.key is None:
        return row(target, "messages", expected, None)
    # Message i of the finding against message i of the record, byte for byte.
    equal = sum(m == s for m, s in zip(found.messages, sent, strict=False))
    seen = f"{equal} of {len(sent)}"
    if len(found.messages) != len(sent):
        seen += f" ({len(found.messages)} read)"
    return row(target, "messages", expected, seen)


def _prediction_row(target: str, truth: WireTruth, found: WireFinding) -> Check:
    """Eve's predicted bytes against the keystream where alice goes on next."""
    end = truth.used + PREDICTED_BYTES - 1
    name = f"prediction, bytes {truth.used}..{end}"
    expected = short_hash(keystream(truth.key, truth.used, PREDICTED_BYTES))
    if found.key is None:
        return row(target, name, expected, None)
    # Bytes predicted from another offset are not the next bytes alice uses.
    if found.predicted_offset != truth.used:
        return row(target, name, expected, f"from byte {found.predicted_offset}")
    return row(target, name, expected, short_hash(found.predicted))


def wire_result(target: str, truth: WireTruth, found: WireFinding) -> TargetResult:
    """Every row of one wire break, with a hint if the finding looks old."""
    # Every byte alice has used, and the next ones: sum(len(m)) + PREDICTED_BYTES.
    span = truth.used + PREDICTED_BYTES
    keys, notes = _key_rows(target, truth, found, span)
    session = (
        _messages_row(target, truth, found),
        _prediction_row(target, truth, found),
    )
    checks = (*keys, *session)
    # Nothing matches, or the key matches but Eve's capture ended where an
    # earlier send ended: the finding was left before the last draw or send.
    moved = found.key is not None and found.predicted_offset != truth.used
    old = all(not c.passed for c in checks) or (all(c.passed for c in keys) and moved)
    hint = (stale_hint(target, "send"),) if old else ()
    return TargetResult(target, checks, (*notes, *hint), ran=True)
