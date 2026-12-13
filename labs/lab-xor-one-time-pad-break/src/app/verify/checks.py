"""`make verify`, the "it breaks" group: did the breaks of steps 3 to 5 succeed?

The verifier is the one role that holds both the truth and Eve's
findings. Each function here compares one finding with the truth and
returns a `Check`; nothing is printed, and no pad or key byte ever
appears in a detail, only whether they matched.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.attacks.findings import ColumnFinding, CribFinding, DiskFinding
from app.attacks.snapshot_diff import SnapshotFinding
from app.keys.messages import crib_truth
from app.tuning import MIN_COLUMN_ACCURACY
from app.vault.sectors import SECTOR


@dataclass(frozen=True)
class Check:
    """One verdict: its name, whether it passed and why, in a few words."""

    name: str
    passed: bool
    detail: str
    # The table's first column; the isolation audit leaves it empty.
    group: str = ""


def accuracy(recovered: Sequence[bytes], truth: Sequence[bytes]) -> float:
    """Returns the share of bytes, over every message, that `recovered` gets right."""
    # accuracy = |{(i, j) : recovered_i[j] = truth_i[j]}| / total bytes; a
    # missing or extra byte is never a match, so a wrong length cannot score 1.
    total = sum(max(len(r), len(t)) for r, t in zip(recovered, truth, strict=False))
    # Nothing to compare scores nothing.
    if not total:
        return 0.0
    matches = sum(
        a == b
        for r, t in zip(recovered, truth, strict=False)
        for a, b in zip(r, t, strict=False)
    )
    return matches / total


def same_shape(recovered: Sequence[bytes], truth: Sequence[bytes]) -> bool:
    """Tells whether `recovered` has as many messages as `truth`, each as long."""
    # An empty or truncated finding must not pass by having nothing to get wrong.
    return (
        len(truth) > 0
        and len(recovered) == len(truth)
        and all(len(r) == len(t) for r, t in zip(recovered, truth, strict=True))
    )


def check_crib_drag(finding: CribFinding, messages: Sequence[bytes]) -> Check:
    """Checks the placement of the phrase that truly sits in the first two messages."""
    name = "crib-drag"
    truth = crib_truth(messages[0], messages[1]) if len(messages) >= 2 else None
    if truth is None:
        return Check(name, False, "no known phrase occurs in the first two messages")
    placement = next((p for p in finding.placements if p.crib == truth.crib), None)
    phrase = repr(truth.crib.decode("ascii"))
    if placement is None:
        return Check(name, False, f"no placement for {phrase}")
    # The drag reveals the message that does NOT hold the phrase:
    # m_other[i, i+l) = (c_1 XOR c_2)[i, i+l) XOR w
    other = messages[1 - truth.holder]
    expected = other[truth.offset : truth.offset + len(truth.crib)]
    at_offset = placement.offset == truth.offset
    revealed = placement.revealed == expected
    detail = (
        f"{phrase} at offset {placement.offset} (true offset {truth.offset}), "
        f"revealed bytes {'equal' if revealed else 'differ from'} "
        f"message {2 - truth.holder}"
    )
    return Check(name, at_offset and revealed, detail)


def check_many_time_pad(finding: ColumnFinding, messages: Sequence[bytes]) -> Check:
    """Checks the column solve's byte accuracy against MIN_COLUMN_ACCURACY."""
    score = accuracy(finding.plaintexts, messages)
    # The recovered messages must be as many and as long as those sent.
    shaped = same_shape(finding.plaintexts, messages)
    detail = (
        f"accuracy {score:.1%} over {sum(map(len, messages))} bytes "
        f"(needs {MIN_COLUMN_ACCURACY:.0%})"
    )
    if not shaped:
        detail += f", recovered {len(finding.plaintexts)} of {len(messages)} messages"
    return Check("many-time pad", shaped and score >= MIN_COLUMN_ACCURACY, detail)


def changed_sectors(first: bytes, second: bytes) -> tuple[int, ...]:
    """Lists the sectors in which two archives of equal length differ."""
    # Under one pad, c_1 XOR c_2 = m_1 XOR m_2: a sector changes in the
    # images exactly where it changes in the archives.
    return tuple(
        i
        for i in range(min(len(first), len(second)) // SECTOR)
        if first[i * SECTOR : (i + 1) * SECTOR] != second[i * SECTOR : (i + 1) * SECTOR]
    )


def check_snapshots(
    finding: SnapshotFinding, first: bytes, second: bytes, name: str, content: bytes
) -> Check:
    """Checks the changed sectors, the file name and its bytes, all exact."""
    truth = changed_sectors(first, second)
    parts = [
        f"sectors {truth[0]}-{truth[-1]} changed" if truth else "no sector changed",
        "sectors exact" if finding.changed_sectors == truth else "sectors differ",
        "name exact" if finding.name == name else "name differs",
        f"{len(content)} bytes of content "
        + ("exact" if finding.content == content else "differ"),
    ]
    passed = (
        bool(truth)
        and finding.changed_sectors == truth
        and finding.name == name
        and finding.content == content
    )
    return Check("snapshots", passed, ", ".join(parts))


def check_key_length(finding: DiskFinding, length: int) -> Check:
    """Checks that the statistical route found L exactly and is confident."""
    verdict = "confident" if finding.confident else "not confident"
    return Check(
        "key length",
        finding.length == length and finding.confident,
        f"L = {finding.length}, {verdict} (true L = {length})",
    )


def check_key(finding: DiskFinding, key: bytes) -> Check:
    """Checks that the recovered key equals the real key, byte for byte."""
    # Count the wrong positions, never print the bytes themselves.
    wrong = sum(a != b for a, b in zip(finding.key, key, strict=False))
    wrong += abs(len(finding.key) - len(key))
    detail = (
        f"all {len(key)} key bytes match"
        if not wrong
        else f"key differs at {wrong} of {len(key)} positions"
    )
    return Check("key", finding.key == key, detail)


def check_zero_padding(finding: DiskFinding, key: bytes) -> Check:
    """Checks that the zero-padding route read the same key."""
    if finding.padding_key is None:
        return Check("zero padding", False, "no key read from the padding")
    equal = finding.padding_key == key
    return Check(
        "zero padding",
        equal,
        "padding key equals the key" if equal else "padding key differs from the key",
    )
