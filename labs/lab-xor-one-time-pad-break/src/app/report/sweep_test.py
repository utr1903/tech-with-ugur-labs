"""Checks for the sweep: column-solve accuracy against messages per pad."""

from __future__ import annotations

from pathlib import Path

from app.keys.messages import read_source
from app.report.sweep import SweepRow, run_sweep
from app.stats.english import English


def _rows(messages_file: Path, english: English, seed: int) -> tuple[SweepRow, ...]:
    """Runs the sweep on the test corpus."""
    return run_sweep(read_source(messages_file), english.bytes_model, seed=seed)


def test_sweep_has_one_row_for_each_count_from_two_to_twenty(
    messages_file: Path, english: English
) -> None:
    # Property: 19 rows, one per number of messages sharing the pad.
    rows = _rows(messages_file, english, 1)
    assert [r.messages for r in rows] == list(range(2, 21))


def test_accuracy_is_a_share_of_bytes(messages_file: Path, english: English) -> None:
    # Property: every accuracy lies in [0, 1].
    assert all(0.0 <= r.accuracy <= 1.0 for r in _rows(messages_file, english, 1))


def test_sweep_is_repeatable_for_one_seed(
    messages_file: Path, english: English
) -> None:
    # Property: same seed, same rows; the test pad comes from the seed.
    assert _rows(messages_file, english, 3) == _rows(messages_file, english, 3)


def test_more_messages_recover_more_than_two(
    messages_file: Path, english: English
) -> None:
    # Property: a column of twenty bytes is far easier than one of two.
    rows = _rows(messages_file, english, 1)
    assert rows[-1].accuracy > rows[0].accuracy
