"""Checks for solving many messages that share one pad, column by column."""

from __future__ import annotations

import math
import random
from pathlib import Path

import pytest

from app.attacks.column_solve import best_pad_byte, solve_columns
from app.errors import AttackError
from app.keys.messages import read_source, select_messages
from app.stats.byte_model import build_byte_model
from app.stats.english import English
from app.tuning import MIN_COLUMN_ACCURACY


def _encrypt(messages: tuple[bytes, ...], pad: bytes) -> tuple[bytes, ...]:
    """Encrypts every message from pad offset 0."""
    return tuple(
        bytes(m ^ k for m, k in zip(msg, pad, strict=False)) for msg in messages
    )


def _accuracy(found: tuple[bytes, ...], truth: tuple[bytes, ...]) -> float:
    """The share of all bytes the solve got right."""
    right = sum(
        a == b
        for f, t in zip(found, truth, strict=True)
        for a, b in zip(f, t, strict=True)
    )
    return right / sum(map(len, truth))


@pytest.mark.parametrize("seed", range(1, 6))
def test_the_solve_reaches_the_accuracy_bar_on_seeds_one_to_five(
    seed: int, english: English, messages_file: Path
) -> None:
    # Property: twenty messages under one pad are recovered above the bar.
    source = read_source(messages_file)
    messages = select_messages(source, seed=seed, session="restart")
    pad = random.Random(seed).randbytes(max(map(len, messages)))
    solution = solve_columns(_encrypt(messages, pad), english.bytes_model)
    assert _accuracy(solution.plaintexts, messages) >= MIN_COLUMN_ACCURACY
    assert len(solution.pad) == max(map(len, messages))


def test_the_plaintexts_do_not_depend_on_which_pad_was_used(
    english: English, messages_file: Path
) -> None:
    # Property: only c_i XOR c_j enters, so the pad cannot change the answer.
    source = read_source(messages_file)
    messages = select_messages(source, seed=2, session="restart")
    length = max(map(len, messages))
    answers = [
        solve_columns(
            _encrypt(messages, random.Random(s).randbytes(length)), english.bytes_model
        )
        for s in (11, 12)
    ]
    assert answers[0].plaintexts == answers[1].plaintexts


def test_one_message_gets_a_guess_of_its_own_length(english: English) -> None:
    # Property: a single ciphertext still yields a same-length guess.
    solution = solve_columns((b"\x01\x02\x03",), english.bytes_model)
    assert len(solution.plaintexts) == 1
    assert len(solution.plaintexts[0]) == 3


def test_no_ciphertexts_is_refused(english: English) -> None:
    # Property: an empty list raises AttackError.
    with pytest.raises(AttackError, match="no ciphertexts"):
        solve_columns((), english.bytes_model)


def test_toy_column_worked_example() -> None:
    # Property: MATHS.md section 9, under p(space) = 0.5, p(e) = 0.3,
    # p(t) = 0.2 the column 61 24 61 is solved as v = 0x41 (-2.590), ahead
    # of v = 0x04 (-3.101).
    model = build_byte_model(b"     eeett")
    column = bytes.fromhex("612461")

    def total(v: int) -> float:
        """Sums log p(c XOR v) over the column."""
        return sum(model.log_prob[c ^ v] for c in column)

    assert best_pad_byte(column, model) == 0x41
    assert math.isclose(total(0x41), -2.590, abs_tol=0.0005)
    assert math.isclose(total(0x04), -3.101, abs_tol=0.0005)
