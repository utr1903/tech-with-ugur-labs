"""Tests for the check command."""

from __future__ import annotations

import pytest

from app.cases.catalogue import case_named, solve_case
from app.checks.model import CheckLine
from app.commands import check as check_command
from app.commands.invoke import Invoke
from app.logging_setup import Logger
from app.settings import Settings


def test_check_counts_every_line(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: exit 0 and the last line reads "<n> of <n> checks passed".
    assert invoke(settings, "check") == 0
    lines = capsys.readouterr().out.splitlines()
    count, _, rest = lines[-1].partition(" of ")
    assert rest == f"{count} checks passed"
    assert int(count) > 100
    assert "  solve_bvp" in "\n".join(lines)


def test_a_failed_line_fails_the_command(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    settings: Settings,
    invoke: Invoke,
    log: Logger,
) -> None:
    # Property: one line that does not hold gives exit 1 and a lower count.
    case = case_named("bar-tip-force")
    solution = solve_case(case, "bar", log=log)
    lines = (
        CheckLine("residual", "N' + q", "0", passed=True),
        CheckLine("residual", "made up", "1", passed=False),
    )
    monkeypatch.setattr(
        check_command, "check_all", lambda **_kwargs: ((case, solution, lines),)
    )
    assert invoke(settings, "check") == 1
    out = capsys.readouterr().out
    assert "1 of 2 checks passed" in out
    assert "made up: 1  (does not hold)" in out
