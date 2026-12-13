"""Checks for the n-gram model and the fitness score built on it."""

from __future__ import annotations

import math
import random

import pytest

from app.ciphers.alphabet import normalise, to_symbols
from app.errors import AttackError, CipherError
from app.stats.english import English
from app.stats.ngrams import NgramModel, build_ngram_model, fitness


def test_model_is_indexed_by_base_26_number() -> None:
    # Property: "ABAB", order 2, has bigrams AB, BA, AB, so p(AB) = 2/3.
    # AB reads as 0*26 + 1 = 1; BA reads as 1*26 + 0 = 26.
    model = build_ngram_model(to_symbols("ABAB"), 2)
    assert len(model.log_probabilities) == 26**2
    assert model.log_probabilities[1] == math.log(2 / 3)
    assert model.log_probabilities[26] == math.log(1 / 3)


def test_fitness_is_the_sum_of_window_log_probabilities() -> None:
    # Property: "ABA" has windows AB and BA, so F = log(2/3) + log(1/3).
    model = build_ngram_model(to_symbols("ABAB"), 2)
    expected = math.log(2 / 3) + math.log(1 / 3)
    assert fitness(to_symbols("ABA"), model) == pytest.approx(expected)


def test_unseen_ngram_scores_the_floor_not_minus_infinity() -> None:
    # Property: floor = log(0.01 / 3), finite and below every seen n-gram.
    model = build_ngram_model(to_symbols("ABAB"), 2)
    assert model.floor == math.log(0.01 / 3)
    assert model.floor < math.log(1 / 3)
    # "CC" is never seen, so its single window scores exactly the floor.
    assert model.log_probabilities[2 * 26 + 2] == model.floor
    assert fitness(to_symbols("CC"), model) == model.floor
    assert math.isfinite(fitness(to_symbols("CCCC"), model))


def test_short_input_is_refused() -> None:
    # Property: fewer symbols than the order has no window to score.
    with pytest.raises(AttackError):
        build_ngram_model((0,), 2)
    model = build_ngram_model(to_symbols("ABAB"), 2)
    with pytest.raises(AttackError):
        fitness((0,), model)


def test_symbols_outside_the_letters_are_refused() -> None:
    # Property: the base-26 index is only meaningful for symbols 0..25.
    model = build_ngram_model(to_symbols("ABAB"), 2)
    with pytest.raises(CipherError):
        fitness((0, 26), model)
    with pytest.raises(CipherError):
        fitness((-1, 0), model)
    with pytest.raises(CipherError):
        build_ngram_model((0, 26, 1), 2)


def test_order_must_be_positive() -> None:
    # Property: an n-gram has at least one letter.
    with pytest.raises(AttackError):
        build_ngram_model(to_symbols("ABAB"), 0)
    # A model that was built by hand with order 0 is refused by fitness too.
    with pytest.raises(AttackError):
        fitness((0, 1), NgramModel(0, (), 0.0))


def test_fitness_prefers_english_to_shuffled_text(
    english: English, messages_text: str
) -> None:
    # Property: held-out English text outscores the same letters shuffled.
    letters = list(to_symbols(normalise(messages_text)[:2000]))
    shuffled = letters.copy()
    random.Random(1).shuffle(shuffled)
    assert fitness(letters, english.ngrams) > fitness(shuffled, english.ngrams)
