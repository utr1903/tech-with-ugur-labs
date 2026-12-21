"""Checks that the files copied from part 2 are still byte for byte copies."""

from __future__ import annotations

from pathlib import Path

import pytest

LAB = Path(__file__).resolve().parents[2]
PART_2 = LAB.parent / "lab-bar-finite-elements"


def test_answer_key_and_cholesky_are_part_2_copies() -> None:
    # Property: when part 2 sits beside this lab, answer_key/ and cholesky.py match it.
    if not PART_2.is_dir():
        pytest.skip("part 2 is not beside this lab")
    key = sorted((LAB / "src" / "answer_key").glob("*.py"))
    assert key
    pairs = [(p, PART_2 / p.relative_to(LAB)) for p in key]
    pairs.append(
        (
            LAB / "src/app/numeric/cholesky.py",
            PART_2 / "src/app/numeric/cholesky.py",
        )
    )
    for mine, theirs in pairs:
        assert mine.read_bytes() == theirs.read_bytes(), mine.name
    mine_names = {p.name for p in key}
    theirs_names = {p.name for p in (PART_2 / "src/answer_key").glob("*.py")}
    assert mine_names == theirs_names
