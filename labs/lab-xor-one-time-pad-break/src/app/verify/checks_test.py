"""Checks for the "it breaks" group: each finding against the truth."""

from __future__ import annotations

import dataclasses

from app.attacks.cribdrag import Placement
from app.attacks.findings import ColumnFinding, CribFinding, DiskFinding
from app.attacks.snapshot_diff import SnapshotFinding
from app.vault.sectors import SECTOR
from app.verify.checks import (
    accuracy,
    check_crib_drag,
    check_key,
    check_key_length,
    check_many_time_pad,
    check_snapshots,
    check_zero_padding,
    same_shape,
)

# Two restart messages; " Mr. Darcy" sits in the second at offset 4.
_MESSAGES = (b"It is a truth universally known.", b"Yes, Mr. Darcy said it to me.")
_CRIB = b" Mr. Darcy"
_REVEALED = _MESSAGES[0][4 : 4 + len(_CRIB)]
_KEY = b"\x10\x20\x30\x40\x50"


def _placements(offset: int = 4, revealed: bytes = _REVEALED) -> CribFinding:
    """Eve's placements: a wrong phrase first, then the true phrase."""
    return CribFinding(
        (
            Placement(b" Elizabeth", 0, b"xxxxxxxxxx", -1.0),
            Placement(_CRIB, offset, revealed, -2.0),
        )
    )


def test_accuracy_counts_matching_bytes_over_all_messages() -> None:
    # Property: accuracy = equal bytes / all bytes, over every message.
    assert accuracy((b"abcd", b"xy"), (b"abce", b"xy")) == 5 / 6


def test_accuracy_counts_missing_bytes_as_errors() -> None:
    # Property: a shorter or longer guess cannot score full marks.
    assert accuracy((b"abc",), (b"abcd",)) == 0.75
    assert accuracy((b"abcde",), (b"abcd",)) == 0.8


def test_same_shape_refuses_empty_and_truncated_guesses() -> None:
    # Property: nothing, too few, or wrong lengths never count as a guess.
    assert same_shape((b"ab", b"c"), (b"xy", b"z"))
    assert not same_shape((), ())
    assert not same_shape((b"ab",), (b"xy", b"z"))
    assert not same_shape((b"ab", b"cd"), (b"xy", b"z"))


def test_crib_drag_passes_on_the_true_offset_and_bytes() -> None:
    # Property: the true phrase at its offset revealing the other message passes.
    result = check_crib_drag(_placements(), _MESSAGES)
    assert result.passed
    assert result.name == "crib-drag"
    assert "offset 4" in result.detail


def test_crib_drag_fails_on_a_wrong_offset_or_wrong_bytes() -> None:
    # Property: a tampered offset or tampered revealed bytes fail the check.
    assert not check_crib_drag(_placements(offset=5), _MESSAGES).passed
    assert not check_crib_drag(_placements(revealed=b"0123456789"), _MESSAGES).passed


def test_crib_drag_fails_without_a_placement_for_the_true_phrase() -> None:
    # Property: a finding that never dragged the true phrase cannot pass.
    finding = CribFinding(_placements().placements[:1])
    result = check_crib_drag(finding, _MESSAGES)
    assert not result.passed
    assert "no placement" in result.detail


def test_many_time_pad_passes_at_the_bar_and_fails_below() -> None:
    # Property: accuracy at least MIN_COLUMN_ACCURACY passes, a worse guess fails.
    truth = (b"a" * 100, b"b" * 100)
    good = ColumnFinding((b"a" * 100, b"b" * 95 + b"c" * 5))
    bad = ColumnFinding((b"a" * 100, b"b" * 80 + b"c" * 20))
    assert check_many_time_pad(good, truth).passed
    assert "97.5%" in check_many_time_pad(good, truth).detail
    assert not check_many_time_pad(bad, truth).passed


def test_many_time_pad_fails_on_a_wrong_number_of_messages() -> None:
    # Property: a missing message fails, never a vacuous pass.
    result = check_many_time_pad(ColumnFinding((b"a" * 10,)), (b"a" * 10, b"b"))
    assert not result.passed
    assert "1 of 2" in result.detail
    assert not check_many_time_pad(ColumnFinding(()), ()).passed


def _archives() -> tuple[bytes, bytes]:
    """Two archives of four sectors; the second changes sectors 2 and 3."""
    first = bytes(SECTOR) * 4
    second = first[: 2 * SECTOR] + b"\x01" * SECTOR + b"\x02" + bytes(SECTOR - 1)
    return first, second


def test_snapshots_pass_when_sectors_name_and_content_are_exact() -> None:
    # Property: changed sectors, file name and content equal to the truth pass.
    first, second = _archives()
    finding = SnapshotFinding((2, 3), "new-entry.txt", b"note")
    result = check_snapshots(finding, first, second, "new-entry.txt", b"note")
    assert result.passed
    assert "sectors 2-3" in result.detail


def test_snapshots_fail_on_any_wrong_field() -> None:
    # Property: one wrong sector, name or content byte fails the check.
    first, second = _archives()
    right = SnapshotFinding((2, 3), "new-entry.txt", b"note")
    for wrong in (
        dataclasses.replace(right, changed_sectors=(2,)),
        dataclasses.replace(right, name="other.txt"),
        dataclasses.replace(right, content=b"nota"),
    ):
        assert not check_snapshots(
            wrong, first, second, "new-entry.txt", b"note"
        ).passed


# Eve's correct disk finding for _KEY: L, confident, key, padding key.
_DISK = DiskFinding(len(_KEY), True, _KEY, _KEY)


def test_key_length_needs_the_exact_length_and_confidence() -> None:
    # Property: L exact and confident passes; a wrong L or no confidence fails.
    assert check_key_length(_DISK, len(_KEY)).passed
    assert "L = 5" in check_key_length(_DISK, len(_KEY)).detail
    assert not check_key_length(dataclasses.replace(_DISK, length=10), len(_KEY)).passed
    assert not check_key_length(
        dataclasses.replace(_DISK, confident=False), len(_KEY)
    ).passed


def test_key_fails_on_one_wrong_byte() -> None:
    # Property: the key must equal the real key byte for byte.
    assert check_key(_DISK, _KEY).passed
    wrong = dataclasses.replace(_DISK, key=b"\x10\x20\x30\x40\x51")
    result = check_key(wrong, _KEY)
    assert not result.passed
    assert "1 of 5" in result.detail


def test_zero_padding_needs_the_padding_key_to_equal_the_key() -> None:
    # Property: the padding route must give the same key; None or another fails.
    assert check_zero_padding(_DISK, _KEY).passed
    assert not check_zero_padding(
        dataclasses.replace(_DISK, padding_key=None), _KEY
    ).passed
    assert not check_zero_padding(
        dataclasses.replace(_DISK, padding_key=b"\x00" * 5), _KEY
    ).passed
