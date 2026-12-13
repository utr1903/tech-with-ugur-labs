"""Checks for the byte n-gram model and the fitness score built on it."""

from __future__ import annotations

import math
import random
from pathlib import Path

import pytest

from app.errors import AttackError, CipherError
from app.stats.ngrams import NgramModel, build_ngram_model, fitness
from app.tuning import UNSEEN_SHARE


def test_model_is_indexed_by_base_256_number() -> None:
    # Property: "ABAB", order 2, has bigrams AB, BA, AB, so p(AB) = 2/3.
    # AB reads as 65*256 + 66; BA reads as 66*256 + 65.
    model = build_ngram_model(b"ABAB", 2)
    # Only the two bigrams that occur are stored, not all 65,536.
    assert len(model.log_probabilities) == 2
    assert model.log_probabilities[65 * 256 + 66] == math.log(2 / 3)
    assert model.log_probabilities[66 * 256 + 65] == math.log(1 / 3)


def test_fitness_is_the_sum_of_window_log_probabilities() -> None:
    # Property: "ABA" has windows AB and BA, so F = log(2/3) + log(1/3).
    model = build_ngram_model(b"ABAB", 2)
    expected = math.log(2 / 3) + math.log(1 / 3)
    assert fitness(b"ABA", model) == pytest.approx(expected)


def test_unseen_ngram_scores_the_floor_not_minus_infinity() -> None:
    # Property: floor = log(UNSEEN_SHARE / 3), finite and below every seen n-gram.
    model = build_ngram_model(b"ABAB", 2)
    assert model.floor == math.log(UNSEEN_SHARE / 3)
    assert model.floor < math.log(1 / 3)
    # "CC" is never seen, so its single window scores exactly the floor.
    assert 67 * 256 + 67 not in model.log_probabilities
    assert fitness(b"CC", model) == model.floor
    assert math.isfinite(fitness(b"CCCC", model))


def test_every_byte_value_is_a_symbol() -> None:
    # Property: 0 and 255 are ordinary symbols; the alphabet is all 256 bytes.
    model = build_ngram_model(bytes([0, 255, 0, 255]), 2)
    assert model.log_probabilities[0 * 256 + 255] == math.log(2 / 3)
    assert model.log_probabilities[255 * 256 + 0] == math.log(1 / 3)


def test_short_input_is_refused() -> None:
    # Property: fewer symbols than the order has no window to score.
    with pytest.raises(AttackError):
        build_ngram_model(b"A", 2)
    model = build_ngram_model(b"ABAB", 2)
    with pytest.raises(AttackError):
        fitness(b"A", model)


def test_symbols_outside_a_byte_are_refused() -> None:
    # Property: the base-256 index is only meaningful for symbols 0..255.
    model = build_ngram_model(b"ABAB", 2)
    with pytest.raises(CipherError):
        fitness((0, 256), model)
    with pytest.raises(CipherError):
        fitness((-1, 0), model)
    with pytest.raises(CipherError):
        build_ngram_model((0, 256, 1), 2)


def test_order_must_be_positive() -> None:
    # Property: an n-gram has at least one byte.
    with pytest.raises(AttackError):
        build_ngram_model(b"ABAB", 0)
    # A model that was built by hand with order 0 is refused by fitness too.
    with pytest.raises(AttackError):
        fitness(b"AB", NgramModel(0, {}, 0.0))


def test_fitness_prefers_english_to_shuffled_text(
    statistics_file: Path, messages_text: str
) -> None:
    # Property: held-out English text outscores the same bytes shuffled.
    model = build_ngram_model(statistics_file.read_bytes(), 2)
    text = list(messages_text[:2000].encode("utf-8"))
    shuffled = text.copy()
    random.Random(1).shuffle(shuffled)
    assert fitness(text, model) > fitness(shuffled, model)


def test_order_three_model_stays_small() -> None:
    # Property: a 3-gram model stores only the trigrams that occur, not 256^3.
    model = build_ngram_model(b"ABCABC", 3)
    assert len(model.log_probabilities) == 3
    # "ABCABC" has windows ABC, BCA, CAB, ABC: p(ABC) = 2/4, the others 1/4.
    assert model.log_probabilities[65 * 65536 + 66 * 256 + 67] == math.log(2 / 4)
    assert fitness(b"ABCA", model) == pytest.approx(math.log(2 / 4) + math.log(1 / 4))
