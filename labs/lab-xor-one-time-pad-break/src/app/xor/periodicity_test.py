"""Checks for the period of a byte sequence."""

from __future__ import annotations

import pytest

from app.errors import AttackError
from app.xor.periodicity import smallest_period


def test_smallest_period() -> None:
    # Property: the least p with block[i] == block[i - p]; partial tail allowed.
    assert smallest_period(b"abcabcabca") == 3
    assert smallest_period(b"aaaa") == 1
    assert smallest_period(b"abcd") == 4


def test_smallest_period_rejects_an_empty_block() -> None:
    # Property: an empty block has no period.
    with pytest.raises(AttackError):
        smallest_period(b"")


def test_zero_sector_period_is_the_key_length() -> None:
    # Property: MATHS.md section 13, the key a6 b8 5c over zeros has period 3.
    assert smallest_period(bytes.fromhex("a6b85ca6b85c")) == 3
