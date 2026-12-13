"""Checks for loading the English statistics from a text file."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.errors import AttackError
from app.logging_setup import Logger
from app.stats.english import English, load_english
from app.tuning import CRIB_NGRAM_ORDER


def test_load_english_builds_both_models(tmp_path: Path, log: Logger) -> None:
    # Property: whitespace is normalised first, so "ab\n\nb" is the bytes "ab b".
    path = tmp_path / "text.txt"
    path.write_text("ab\n\nb", encoding="utf-8")
    english = load_english(path, log=log)
    assert english.bytes_model.total == 4
    assert english.bytes_model.counts[ord("b")] == 2
    assert english.bytes_model.counts[ord(" ")] == 1
    assert english.ngrams.order == CRIB_NGRAM_ORDER


def test_missing_file_is_an_attack_error(tmp_path: Path, log: Logger) -> None:
    # Property: an unreadable corpus is a named failure, not an OSError.
    with pytest.raises(AttackError):
        load_english(tmp_path / "absent.txt", log=log)


def test_text_shorter_than_one_ngram_is_refused(tmp_path: Path, log: Logger) -> None:
    # Property: a corpus too short for a 3-gram cannot be a model.
    path = tmp_path / "tiny.txt"
    path.write_text("ab", encoding="utf-8")
    with pytest.raises(AttackError):
        load_english(path, log=log)


def test_corpus_model_has_english_shape(english: English) -> None:
    # Property: the space is the commonest byte and prose is far from uniform.
    counts = english.bytes_model.counts
    assert counts[ord(" ")] == max(counts)
    assert english.bytes_model.total > 500_000


def test_empty_file_is_an_attack_error(tmp_path: Path, log: Logger) -> None:
    # Property: an empty corpus is a named failure, not a division by zero.
    path = tmp_path / "empty.txt"
    path.write_text("", encoding="utf-8")
    with pytest.raises(AttackError):
        load_english(path, log=log)
