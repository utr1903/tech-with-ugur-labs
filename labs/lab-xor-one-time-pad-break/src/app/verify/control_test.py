"""Checks for the control group: against the pad used properly, nothing works."""

from __future__ import annotations

import random

from app.attacks.cribdrag import Placement
from app.attacks.decoy import decoy_key
from app.attacks.findings import ColumnFinding, ControlFinding, CribFinding, DiskFinding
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


def test_crib_drag_fails_when_no_placement_reveals_true_bytes() -> None:
    # Property: revealed bytes unlike both messages at their offsets pass.
    placements = (Placement(b" Mr. Darcy", 3, b"q#!zz0j..k", -9.0),)
    result = check_crib_fails(CribFinding(placements), _MESSAGES)
    assert result.passed
    assert result.name == "crib-drag fails"


def test_crib_drag_fails_is_failed_by_a_true_reveal_in_either_message() -> None:
    # Property: a placement whose bytes equal either message at its offset fails.
    for message in _MESSAGES:
        hit = Placement(b" Mr. Darcy", 5, message[5:15], -1.0)
        assert not check_crib_fails(CribFinding((hit,)), _MESSAGES).passed


def test_crib_drag_fails_ignores_a_message_too_short_for_the_offset() -> None:
    # Property: past a message's end there is nothing to compare with.
    tail = _MESSAGES[0][25:]
    placement = Placement(b" Mr. Darcy", 25, tail + b"...", -1.0)
    assert check_crib_fails(CribFinding((placement,)), (_MESSAGES[0], b"short")).passed


def test_crib_drag_fails_needs_a_placement() -> None:
    # Property: a finding without placements tried nothing, so it cannot pass.
    assert not check_crib_fails(CribFinding(()), _MESSAGES).passed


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
