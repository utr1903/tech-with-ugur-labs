"""Checks for loading the English statistics from a text file."""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from app.errors import AttackError
from app.logging_setup import Logger
from app.stats.english import English, load_english
from app.tuning import NGRAM_ORDER


def test_load_english_builds_all_three_statistics(tmp_path: Path, log: Logger) -> None:
    # Property: punctuation and case are dropped before counting; "AAB"
    # followed by "BA" gives letters A A B B A, so p(A) = 3/5.
    path = tmp_path / "text.txt"
    path.write_text("aab, Ba!", encoding="utf-8")
    model = load_english(path, log=log)
    assert model.letters.probabilities[0] == 3 / 5
    assert model.ngrams.order == NGRAM_ORDER
    # counts A=3, B=2 -> (3*2 + 2*1) / (5*4) = 8/20 = 0.4
    assert model.index == 0.4


def test_missing_file_is_an_attack_error(tmp_path: Path, log: Logger) -> None:
    # Property: an unreadable corpus is a named failure, not an OSError.
    with pytest.raises(AttackError):
        load_english(tmp_path / "absent.txt", log=log)


def test_text_shorter_than_one_ngram_is_refused(tmp_path: Path, log: Logger) -> None:
    # Property: a corpus too short for an n-gram cannot be a model.
    path = tmp_path / "tiny.txt"
    path.write_text("ab", encoding="utf-8")
    with pytest.raises(AttackError):
        load_english(path, log=log)


def test_corpus_model_has_english_letter_shape(english: English) -> None:
    # Property: E is the most common letter and Z one of the rarest.
    p = english.letters.probabilities
    assert p[4] == max(p)
    assert p[25] < 0.005
    assert math.isclose(sum(p), 1.0)
