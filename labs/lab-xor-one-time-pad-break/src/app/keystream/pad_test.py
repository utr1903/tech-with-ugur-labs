"""Checks for the three ways a sender may take key bytes."""

from __future__ import annotations

import pytest

from app.errors import CipherError, PadExhaustedError
from app.keystream.pad import POLICIES, take_repeat, take_restart, take_strict


def test_policies_are_named() -> None:
    # Property: the lab knows exactly strict, restart and repeat.
    assert POLICIES == ("strict", "restart", "repeat")


def test_strict_take_runs_out_with_the_numbers() -> None:
    # Property: asking for more than remains reports needed and left.
    with pytest.raises(PadExhaustedError) as caught:
        take_strict(bytes(8), 6, 4)
    assert caught.value.needed == 4
    assert caught.value.left == 2
    assert "4" in str(caught.value) and "2" in str(caught.value)


def test_strict_takes_never_overlap() -> None:
    # Property: two successive strict takes use disjoint pad bytes.
    pad = bytes(range(16))
    first = take_strict(pad, 0, 5)
    second = take_strict(pad, first.offset + len(first.key), 5)
    assert first.key == pad[0:5]
    assert second.key == pad[5:10]
    assert second.offset == 5


def test_restart_always_begins_at_offset_zero() -> None:
    # Property: a restarted pad reuses its first bytes every time.
    pad = bytes(range(16))
    assert take_restart(pad, 4).offset == 0
    assert take_restart(pad, 4).key == take_restart(pad, 4).key == pad[:4]
    with pytest.raises(PadExhaustedError):
        take_restart(pad, 17)


def test_repeat_cycles_a_short_key() -> None:
    # Property: key "abc" stretched to 7 bytes is "abcabca".
    take = take_repeat(b"abc", 7)
    assert take.key == b"abcabca"
    assert take.offset == 0


def test_negative_sizes_are_refused() -> None:
    # Property: a negative length or used count is a CipherError, never a slice.
    with pytest.raises(CipherError):
        take_strict(bytes(8), 0, -1)
    with pytest.raises(CipherError):
        take_strict(bytes(8), -1, 2)
    with pytest.raises(CipherError):
        take_restart(bytes(8), -1)
    with pytest.raises(CipherError):
        take_repeat(b"k", -1)
