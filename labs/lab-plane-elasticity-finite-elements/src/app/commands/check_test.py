"""Tests for the check command."""

from __future__ import annotations

import re

import pytest

from app.checks.model import record
from app.commands import check as check_command
from app.commands.invoke import Invoke
from app.logging_setup import Logger
from app.settings import Settings


def test_check_command_counts_and_exit_code(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: one line per record, every line holds, the last counts them, exit 0.
    assert invoke(settings, "check") == 0
    lines = capsys.readouterr().out.splitlines()
    assert re.fullmatch(r"(\d+) of \1 checks passed", lines[-1])
    assert len(lines) == int(lines[-1].split()[0]) + 1
    assert all("does not hold" not in line for line in lines)
    assert lines[0].startswith("solver: patch, q4, fixed mesh: largest |K_ij - K_ji|")
    assert lines[-2].startswith("link: part 1 beam, L = 1 m:")


def test_check_command_exits_1_when_a_check_fails(
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: one failing record is marked, counted, and the exit code is 1.
    failing = record(
        "energy",
        "patch",
        "q4",
        "fixed mesh",
        "|U_h - U| / U",
        1.0,
        limit="1e-10",
        passed=False,
    )

    def run_checks(*, log: Logger) -> tuple[object, ...]:
        del log
        return (failing,)

    monkeypatch.setattr(check_command, "run_checks", run_checks)
    assert invoke(settings, "check") == 1
    out = capsys.readouterr().out
    assert "(does not hold)" in out
    assert "0 of 1 checks passed" in out
