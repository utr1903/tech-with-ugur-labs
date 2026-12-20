"""Tests for the check command."""

from __future__ import annotations

import re

import pytest

from app.checks.model import CheckResult
from app.commands import check as check_command
from app.commands.invoke import Invoke
from app.settings import Settings


def test_check_command_counts_and_exit_code(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: every line passes, the last line counts them, exit 0.
    assert invoke(settings, "check") == 0
    lines = capsys.readouterr().out.splitlines()
    assert re.fullmatch(r"(\d+) of \1 checks passed", lines[-1])
    assert len(lines) == int(lines[-1].split()[0]) + 1
    assert all("does not hold" not in line for line in lines)
    assert "solver: bar-tip-force, p=1, 2 elements:" in "\n".join(lines)


def test_check_command_exits_1_when_a_check_fails(
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: one failing record is marked, counted, and the exit code is 1.
    failing = CheckResult(
        check="energy",
        case="bar-x",
        order=1,
        meshes="4",
        computed="largest (U_h - U) / U",
        value=1.0,
        shown="1.0e+00",
        limit="1e-12",
        passed=False,
    )
    monkeypatch.setattr(check_command, "run_checks", lambda _studies: (failing,))
    assert invoke(settings, "check") == 1
    out = capsys.readouterr().out
    assert "(does not hold)" in out
    assert "0 of 1 checks passed" in out
