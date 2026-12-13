"""Checks for the control group: what each attack got from the pad used properly."""

from __future__ import annotations

import random

from app.attacks.cribdrag import Placement
from app.attacks.decoy import decoy_key
from app.attacks.findings import ColumnFinding, ControlFinding, CribFinding, DiskFinding
from app.tuning import CRIBS
from app.verify.control import (
    check_column_fails,
    check_crib_fails,
    check_decoy,
    check_no_key_length,
    check_no_padding_key,
)
from app.xor.core import xor_bytes

_MESSAGES = (b"It is a truth universally known.", b"Yes, Mr. Darcy said it to me.")
_PAD = random.Random("control-pad").randbytes(len(_MESSAGES[0]))
_CIPHERTEXT = xor_bytes(_MESSAGES[0], _PAD)
# A decoy as long as the first message (32 bytes).
_DECOY = b"The weather was mild, so we too!"
_NO_DISK = DiskFinding(8, False, b"", None)


def _control(key: bytes | None = None) -> ControlFinding:
    """A control finding whose decoy key is `key`, by default the honest one."""
    honest = decoy_key(_CIPHERTEXT, _DECOY)
    return ControlFinding(
        CribFinding(()),
        ColumnFinding(()),
        _NO_DISK,
        _DECOY,
        honest if key is None else key,
    )


def _tried(*changed: Placement) -> CribFinding:
    """One placement per listed phrase at offset 0, revealing control bytes,
    with `changed` replacing the placement of the same phrase."""
    by_crib = {c: Placement(c, 0, b"\x01" * len(c), -9.0) for c in CRIBS}
    by_crib.update({p.crib: p for p in changed})
    return CribFinding(tuple(by_crib.values()))


def test_crib_drag_fails_when_no_placement_reveals_true_bytes() -> None:
    # Property: every phrase tried, none revealing either message, passes.
    result = check_crib_fails(_tried(), _MESSAGES)
    assert result.passed, result.detail
    assert result.name == "crib-drag fails"
    assert f"none of {len(CRIBS)}" in result.detail


def test_crib_drag_fails_is_failed_by_a_true_reveal_in_either_message() -> None:
    # Property: a placement whose bytes equal either message at its offset fails.
    for message in _MESSAGES:
        hit = Placement(b" Mr. Darcy", 5, message[5:15], -1.0)
        assert not check_crib_fails(_tried(hit), _MESSAGES).passed


def test_crib_drag_fails_needs_one_placement_per_listed_phrase() -> None:
    # Property: a phrase missing, or tried twice, means Eve did not try every one.
    every = _tried().placements
    assert not check_crib_fails(CribFinding(every[1:]), _MESSAGES).passed
    assert not check_crib_fails(CribFinding((*every, every[0])), _MESSAGES).passed
    assert not check_crib_fails(CribFinding(()), _MESSAGES).passed


def test_crib_drag_fails_refuses_a_placement_outside_the_two_messages() -> None:
    # Property: a placement past the shorter message's end compares nothing,
    # so it cannot count as a failure to reveal; nor can a wrong-sized one.
    outside = Placement(b" Mr. Darcy", 25, b"\x01" * 10, -1.0)
    result = check_crib_fails(_tried(outside), _MESSAGES)
    assert not result.passed
    assert "outside" in result.detail
    short = Placement(b" Mr. Darcy", 0, b"\x01" * 3, -1.0)
    assert not check_crib_fails(_tried(short), _MESSAGES).passed


def test_column_solve_fails_at_chance_and_not_above() -> None:
    # Property: accuracy at most CONTROL_MAX_ACCURACY passes; a good guess fails.
    truth = (b"a" * 50, b"b" * 50)
    chance = ColumnFinding((b"a" * 5 + b"z" * 45, b"z" * 50))
    assert check_column_fails(chance, truth).passed
    assert not check_column_fails(ColumnFinding(truth), truth).passed


def test_column_solve_fails_needs_a_guess_of_the_right_shape() -> None:
    # Property: an empty or short guess fails rather than passing for doing nothing.
    assert not check_column_fails(ColumnFinding(()), (b"abc",)).passed
    assert not check_column_fails(ColumnFinding((b"zz",)), (b"abc",)).passed


def test_no_key_length_and_no_padding_key() -> None:
    # Property: not confident and None pass; confident or a padding key fail.
    assert check_no_key_length(_NO_DISK).passed
    assert not check_no_key_length(DiskFinding(8, True, b"k" * 8, None)).passed
    assert check_no_padding_key(_NO_DISK).passed
    assert not check_no_padding_key(DiskFinding(8, False, b"", b"k" * 8)).passed


def test_decoy_key_opens_the_ciphertext_to_the_decoy() -> None:
    # Property: c XOR k' = m' and k' differs from the real pad bytes.
    result = check_decoy(_control(), _CIPHERTEXT, _PAD)
    assert result.passed, result.detail
    assert result.name == "decoy key"


def test_decoy_key_equal_to_the_real_pad_fails() -> None:
    # Property: a decoy key that is the real pad proves nothing, so it fails.
    finding = ControlFinding(
        CribFinding(()), ColumnFinding(()), _NO_DISK, _MESSAGES[0], _PAD
    )
    result = check_decoy(finding, _CIPHERTEXT, _PAD)
    assert not result.passed
    assert "real pad" in result.detail


def test_decoy_key_that_does_not_open_to_the_decoy_fails() -> None:
    # Property: c XOR k' must give m' exactly, and lengths must agree.
    tampered = _control(bytes(len(_CIPHERTEXT)))
    assert not check_decoy(tampered, _CIPHERTEXT, _PAD).passed
    short = _control(b"\x00\x01")
    assert not check_decoy(short, _CIPHERTEXT, _PAD).passed
