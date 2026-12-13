"""Checks for byte frequencies and the bit statistics built on them."""

from __future__ import annotations

import math

import pytest

from app.errors import AttackError
from app.stats.byte_model import (
    bit_probabilities,
    build_byte_model,
    expected_hamming_per_byte,
)
from app.tuning import UNSEEN_SHARE


def test_counts_and_log_probabilities() -> None:
    # Property: "aab" gives p(a) = 2/3 and an unseen byte UNSEEN_SHARE / 3.
    model = build_byte_model(b"aab")
    assert model.total == 3
    assert len(model.counts) == len(model.log_prob) == 256
    assert model.counts[ord("a")] == 2
    assert model.log_prob[ord("a")] == math.log(2 / 3)
    assert model.log_prob[ord("z")] == math.log(UNSEEN_SHARE / 3)


def test_bit_probabilities_follow_the_bits() -> None:
    # Property: bytes 0 and 255 set each bit half the time.
    assert bit_probabilities(build_byte_model(bytes([0, 255]))) == (0.5,) * 8


def test_expected_hamming_per_byte() -> None:
    # Property: sum_b 2 p_b (1 - p_b) is 4.0 for fair bits and 0.0 for constant ones.
    assert expected_hamming_per_byte(build_byte_model(bytes([0, 255]))) == 4.0
    assert expected_hamming_per_byte(build_byte_model(bytes([0]))) == 0.0


def test_empty_text_is_refused() -> None:
    # Property: no bytes means no frequencies, so it is a named failure.
    with pytest.raises(AttackError):
        build_byte_model(b"")
