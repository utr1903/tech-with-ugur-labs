"""Checks for the period of a byte sequence."""

from __future__ import annotations

import pytest

from app.ciphers.periodicity import smallest_period
from app.errors import AttackError


def test_smallest_period() -> None:
    # Property: the least p with block[i] == block[i - p]; partial tail allowed.
    assert smallest_period(b"abcabcabca") == 3
    assert smallest_period(b"aaaa") == 1
    assert smallest_period(b"abcd") == 4


def test_smallest_period_rejects_an_empty_block() -> None:
    # Property: an empty block has no period.
    with pytest.raises(AttackError):
        smallest_period(b"")
