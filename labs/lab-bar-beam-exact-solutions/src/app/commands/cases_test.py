"""Checks for the cases command."""

from __future__ import annotations

import pytest

from app.cases.catalogue import CASES, theories_of
from app.commands.invoke import Invoke
from app.settings import Settings


def test_cases_lists_one_line_per_case(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: each line is the case name, two spaces, the theories.
    assert invoke(settings, "cases") == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == [f"{c.name}  {','.join(theories_of(c))}" for c in CASES]
    assert "bar-tip-force  bar" in lines
    assert "beam-cantilever-tip-force  euler-bernoulli,timoshenko" in lines
