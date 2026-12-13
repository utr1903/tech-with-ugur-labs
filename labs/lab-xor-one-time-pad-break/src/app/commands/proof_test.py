"""Checks for `app proof`, the exact-counting step of the lecture."""

from __future__ import annotations

import pytest

from app.commands.invoke import Invoke
from app.settings import Settings


def test_proof_prints_the_three_results(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: exit 0, both key spaces, the counts, the witness and the two-byte count.
    assert invoke(settings, "proof") == 0
    out = capsys.readouterr().out
    assert "256 keys" in out and "128 keys" in out
    assert "65536" in out
    assert "witness" in out.lower()
    assert "prior" in out and "posterior" in out
    assert "256 of 65536" in out


def test_proof_output_is_deterministic(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: no timings or randomness, so two runs print the same text.
    invoke(settings, "proof")
    first = capsys.readouterr().out
    invoke(settings, "proof")
    assert capsys.readouterr().out == first
