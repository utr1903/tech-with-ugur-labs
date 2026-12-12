"""Checks for the traffic sweep: shape, range and repeatability."""

from __future__ import annotations

import pytest

from app.keys.generate import generate_keys
from app.logging_setup import Logger
from app.report.sweep import ATTACKS, run_sweep, session_messages
from app.stats.english import English
from app.tuning import MESSAGE_LETTERS

# A reduced list keeps the suite fast; the lab's own list has seven sizes.
_SIZES = (50, 400)


def test_sweep_has_a_row_per_attack_and_size(
    messages_text: str, english: English, log: Logger
) -> None:
    # Property: every (attack, size) pair is measured exactly once, in order.
    rows = run_sweep(messages_text, english, generate_keys(3), sizes=_SIZES, log=log)
    assert [(r.attack, r.letters) for r in rows] == [
        (a, s) for s in _SIZES for a in ATTACKS
    ]


def test_sweep_accuracy_is_between_0_and_1(
    messages_text: str, english: English, log: Logger
) -> None:
    # Property: accuracy is a share of letters, so it never leaves [0, 1].
    rows = run_sweep(messages_text, english, generate_keys(3), sizes=_SIZES, log=log)
    assert all(0.0 <= r.accuracy <= 1.0 for r in rows)


def test_sweep_is_repeatable_and_easy_attacks_win_with_enough_text(
    messages_text: str, english: English, log: Logger
) -> None:
    # Property: same seed, same rows; and 400 letters break Caesar outright.
    keys = generate_keys(3)
    first = run_sweep(messages_text, english, keys, sizes=(400,), log=log)
    second = run_sweep(messages_text, english, keys, sizes=(400,), log=log)
    assert first == second
    assert next(r for r in first if r.attack == "caesar").accuracy == 1.0


def test_an_attack_with_too_little_text_scores_zero(
    messages_text: str, english: English, log: Logger
) -> None:
    # Property: a refusal from the attack is a result of 0.0, not an error.
    rows = run_sweep(messages_text, english, generate_keys(3), sizes=(2,), log=log)
    substitution = next(r for r in rows if r.attack == "substitution")
    assert substitution.accuracy == 0.0


@pytest.mark.parametrize("size", [50, 250, 3200, 1, 200])
def test_session_holds_exactly_size_letters_in_messages_of_at_most_one_lecture(
    messages_text: str, size: int
) -> None:
    # Property: the row's label is the truth, whatever the size.
    messages = session_messages(messages_text, 3, size)
    assert len("".join(messages)) == size
    assert all(0 < len(m) <= MESSAGE_LETTERS for m in messages)
