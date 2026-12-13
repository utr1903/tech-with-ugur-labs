"""Checks for the "theory matches measurement" group."""

from __future__ import annotations

import random

import pytest

from app.net.capture import Captured
from app.stats.english import English
from app.stats.prose import to_prose
from app.tuning import HAMMING_TOLERANCE
from app.verify.theory import (
    LENGTHS,
    HammingPoint,
    check_hamming,
    check_one_bit_fixed,
    check_one_byte_key,
    check_pad_cancels,
    check_uniform_key,
    hamming_experiment,
)
from app.xor.core import xor_bytes

_PAD = random.Random("theory-pad").randbytes(40)
_MESSAGES = (b"It is a truth universally known.", b"Yes, Mr. Darcy said so.")


def _frames(messages: tuple[bytes, ...]) -> tuple[Captured, ...]:
    """Each message under the same pad from offset 0, as the restart wire sends."""
    return tuple(Captured(0, xor_bytes(m, _PAD[: len(m)])) for m in messages)


def test_counting_checks_pass_on_the_corpus_prior(english: English) -> None:
    # Property: 65,536 equal pairs under 256 keys; under 128 keys only the
    # never-seen bytes stay equal; 256 messages fit every two-byte ciphertext.
    counts = english.bytes_model.counts
    uniform = check_uniform_key(counts)
    assert uniform.passed
    assert "65536 of 65536" in uniform.detail
    assert check_one_bit_fixed(counts).passed
    assert check_one_byte_key().passed


def test_one_bit_fixed_passes_with_no_pair_equal_when_every_byte_occurs() -> None:
    # Property: with a prior on every byte no pair keeps its prior (256 x 0).
    result = check_one_bit_fixed(tuple(range(1, 257)))
    assert result.passed
    assert "0 of 65536" in result.detail


def test_counting_checks_fail_on_a_prior_they_cannot_use() -> None:
    # Property: a prior of the wrong size is a failure, never an exception.
    assert not check_uniform_key((1, 2)).passed
    assert not check_one_bit_fixed((1, 2)).passed


def test_pad_cancels_on_frames_under_one_pad() -> None:
    # Property: c_1 XOR c_2 = m_1 XOR m_2 over the shorter length.
    result = check_pad_cancels(_frames(_MESSAGES), _MESSAGES)
    assert result.passed
    assert "23 bytes" in result.detail


def test_pad_cancels_fails_when_the_frames_use_different_pads() -> None:
    # Property: frames under different pad bytes do not cancel.
    frames = _frames(_MESSAGES)
    moved = (frames[0], Captured(1, xor_bytes(_MESSAGES[1], _PAD[1:24])))
    assert not check_pad_cancels(moved, _MESSAGES).passed
    assert not check_pad_cancels(frames[:1], _MESSAGES[:1]).passed


def test_pad_cancels_never_passes_on_nothing_or_on_a_truncated_frame() -> None:
    # Property: zero bytes compared, or a frame shorter than its message, fails.
    empty = (b"", _MESSAGES[1])
    assert not check_pad_cancels(_frames(empty), empty).passed
    frames = _frames(_MESSAGES)
    cut = (frames[0], Captured(0, frames[1].ciphertext[:10]))
    result = check_pad_cancels(cut, _MESSAGES)
    assert not result.passed
    assert "length" in result.detail


@pytest.fixture(scope="module")
def prose(messages_text: str) -> bytes:
    """About 3,500 bytes of prose, the size of one restart session."""
    return to_prose(messages_text)[10_000:13_500]


def test_hamming_experiment_matches_the_formula_on_prose(prose: bytes) -> None:
    # Property: E[d_H] = sum_b 2 p_b (1 - p_b) at multiples of L, 4 elsewhere.
    points = hamming_experiment(prose, 1)
    assert tuple(p.length for p in points) == LENGTHS
    for p in points:
        assert abs(p.on_multiples - p.expected) <= HAMMING_TOLERANCE
        assert abs(p.elsewhere - 4.0) <= HAMMING_TOLERANCE
        assert p.expected < 3.0
    assert check_hamming(points).passed


def test_hamming_experiment_is_the_same_for_one_seed(prose: bytes) -> None:
    # Property: the keys come from the seed alone, so the numbers repeat.
    assert hamming_experiment(prose[:800], 2) == hamming_experiment(prose[:800], 2)


def test_hamming_check_fails_outside_the_tolerance() -> None:
    # Property: straying past HAMMING_TOLERANCE fails, at either kind of shift.
    good = HammingPoint(4, 2.6, 4.0, 2.62)
    far = 2.62 + HAMMING_TOLERANCE + 0.01
    assert check_hamming((good,)).passed
    assert not check_hamming((HammingPoint(4, far, 4.0, 2.62),)).passed
    assert not check_hamming((HammingPoint(4, 2.6, 3.5, 2.62),)).passed
    assert not check_hamming(()).passed


def test_hamming_check_fails_when_the_two_claims_cannot_be_told_apart() -> None:
    # Property: 4 - E[d_H] must exceed 2 x HAMMING_TOLERANCE; a plaintext with
    # no structure (random bytes) has E[d_H] near 4, so its check fails.
    noise = random.Random("noise").randbytes(3500)
    points = hamming_experiment(noise, 1)
    assert all(abs(p.on_multiples - p.expected) <= HAMMING_TOLERANCE for p in points)
    result = check_hamming(points)
    assert not result.passed
    assert "apart" in result.detail
