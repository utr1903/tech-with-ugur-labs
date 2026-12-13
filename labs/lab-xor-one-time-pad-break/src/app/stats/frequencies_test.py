"""Checks for letter counts and the letter-frequency model."""

from __future__ import annotations

import pytest

from app.ciphers.alphabet import to_symbols
from app.errors import AttackError, CipherError
from app.stats.frequencies import build_letter_model, counts


def test_counts_tally_each_symbol() -> None:
    # Property: "AAB" over a 3-symbol alphabet has counts (2, 1, 0).
    assert counts((0, 0, 1), 3) == (2, 1, 0)


def test_counts_reject_symbol_outside_alphabet() -> None:
    # Property: a symbol >= n is refused, not silently dropped.
    with pytest.raises(CipherError):
        counts((3,), 3)


def test_letter_model_is_relative_frequency() -> None:
    # Property: "AAB" gives p(A) = 2/3, p(B) = 1/3 and zero elsewhere.
    model = build_letter_model(to_symbols("AAB"))
    assert len(model.probabilities) == 26
    assert model.probabilities[0] == 2 / 3
    assert model.probabilities[1] == 1 / 3
    assert sum(model.probabilities[2:]) == 0.0


def test_letter_model_probabilities_sum_to_one() -> None:
    # Property: relative frequencies always add up to 1.
    model = build_letter_model(to_symbols("THEQUICKBROWNFOX"))
    assert sum(model.probabilities) == pytest.approx(1.0)


def test_letter_model_needs_text() -> None:
    # Property: with no letters there is nothing to take a share of.
    with pytest.raises(AttackError):
        build_letter_model(())
