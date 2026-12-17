"""Checks that the figures' data is the hand examples, from the lab's generators."""

from __future__ import annotations

from functools import reduce
from operator import xor

import pytest

from app.errors import CipherError
from app.figures.examples import (
    LCG_EXAMPLE,
    LCG_PLAINTEXT,
    LFSR_EXAMPLE,
    LFSR_PLAINTEXT,
    lcg_steps,
    lfsr_frames,
    xor_rows,
)
from app.generators.lcg import lcg_bytes
from app.generators.lfsr import lfsr_bits, lfsr_bytes
from app.net.format import HEADER


def test_lfsr_frames_match_the_hand_example() -> None:
    # Property: the four frames are the post's register, step by step.
    frames = lfsr_frames(LFSR_EXAMPLE, 4)
    assert [f.cells for f in frames] == [
        (1, 0, 1, 1),
        (0, 1, 1, 1),
        (1, 1, 1, 1),
        (1, 1, 1, 0),
    ]
    assert [f.output_bit for f in frames] == [1, 0, 1, 1]
    assert [f.feedback_bit for f in frames] == [1, 1, 0, 0]
    assert all(f.taps == (0, 1) for f in frames)


def test_every_frame_comes_from_the_lab_generator() -> None:
    # Property: cells, output and feedback are the generator's own bits,
    # and the feedback is the XOR of the tapped cells.
    for f in lfsr_frames(LFSR_EXAMPLE, 8):
        assert f.cells == lfsr_bits(LFSR_EXAMPLE, f.step, 4)
        assert f.output_bit == f.cells[0]
        assert f.feedback_bit == lfsr_bits(LFSR_EXAMPLE, f.step + 4, 1)[0]
        assert f.feedback_bit == reduce(xor, (f.cells[r] for r in f.taps))


def test_lfsr_xor_rows_match_the_post() -> None:
    # Property: "Fr" XOR the first two keystream bytes bc 4d is fa 3f.
    rows = xor_rows(LFSR_PLAINTEXT, lfsr_bytes(LFSR_EXAMPLE, 0, 2))
    assert rows.keystream.hex() == "bc4d"
    assert rows.ciphertext.hex() == "fa3f"


def test_lcg_steps_and_bytes_match_the_post() -> None:
    # Property: the states 6, 1, 8, 11 and the ciphertext of "From: al".
    steps = lcg_steps(LCG_EXAMPLE, 4)
    assert [(s.before, s.product_sum, s.after) for s in steps] == [
        (7, 38, 6),
        (6, 33, 1),
        (1, 8, 8),
        (8, 43, 11),
    ]
    assert [s.index for s in steps] == [0, 1, 2, 3]
    assert b"".join(s.word for s in steps[:2]) == lcg_bytes(LCG_EXAMPLE, 0, 8)
    rows = xor_rows(LCG_PLAINTEXT, lcg_bytes(LCG_EXAMPLE, 0, 8))
    assert rows.ciphertext.hex() == "46726f6b3a20616d"


def test_xor_rows_refuse_unequal_lengths() -> None:
    # Property: a keystream shorter than the message is refused, not cut.
    with pytest.raises(CipherError):
        xor_rows(b"ab", b"a")


def test_the_plaintexts_are_the_start_of_the_lab_header() -> None:
    # Property: the figures' messages are the public header every message
    # starts with, taken from the lab, so the prose stays true.
    assert HEADER[: len(LCG_PLAINTEXT)] == LCG_PLAINTEXT == b"From: al"
    assert HEADER[: len(LFSR_PLAINTEXT)] == LFSR_PLAINTEXT == b"Fr"
