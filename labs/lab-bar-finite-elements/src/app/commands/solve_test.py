"""Tests for the solve command."""

from __future__ import annotations

import pytest

from app.cases import CASE_NAMES
from app.commands.invoke import Invoke
from app.settings import Settings


def test_no_case_lists_the_cases(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: exit 0, one heading line ending in ':' then one case name per line.
    assert invoke(settings, "solve") == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].endswith(":")
    assert tuple(lines[1:]) == CASE_NAMES


@pytest.mark.parametrize(
    ("argv", "named"),
    [
        (("bar-x",), "bar-own-weight"),
        (("bar-own-weight", "--order", "3"), "1 or 2"),
        (("bar-own-weight", "--elements", "0"), "1 to 1024"),
        (("bar-own-weight", "--elements", "abc"), "1 to 1024"),
        (("bar-own-weight", "--elements", "1025"), "1 to 1024"),
        (("bar-own-weight", "--order", "x"), "1 or 2"),
    ],
)
def test_solve_command_rejects(
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
    argv: tuple[str, ...],
    named: str,
) -> None:
    # Property: a missing value is one plain line naming the valid ones, exit 1.
    assert invoke(settings, "solve", *argv) == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert named in lines[0]
    assert "Traceback" not in lines[0]


def test_solve_prints_every_section(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: a 2-element quadratic own-weight solve prints k_e, K, C, d, N_h and R0.
    assert (
        invoke(settings, "solve", "bar-own-weight", "--elements", "2", "--order", "2")
        == 0
    )
    out = capsys.readouterr().out
    for text in (
        "k_e of element 2",
        "K [kN/mm]",
        "C [sqrt(kN/mm)]",
        "u_h - key",
        "N_h - key",
        "R0",
    ):
        assert text in out
    assert "RL" not in out


def test_large_matrices_are_skipped_with_their_entry_count(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: 16 elements: k_e, K and C are not printed; K has 17 x 17 = 289 entries.
    assert invoke(settings, "solve", "bar-own-weight", "--elements", "16") == 0
    out = capsys.readouterr().out
    assert "K: not printed, 289 entries" in out
    assert "k_e: not printed" in out
    assert "K [kN/mm]" not in out


def test_zero_unknowns_prints(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: the fixed-fixed ramp on 1 linear element solves with 0 unknowns.
    assert invoke(settings, "solve", "bar-fixed-fixed-ramp", "--elements", "1") == 0
    out = capsys.readouterr().out
    assert "unknowns  0" in out
    assert "RL" in out
    assert "C [sqrt(kN/mm)]:\n  (no unknowns)" in out


def test_nodes_are_numbered_from_one(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: the displacement table counts nodes 1..3 for 2 linear elements.
    assert invoke(settings, "solve", "bar-own-weight", "--elements", "2") == 0
    rows = capsys.readouterr().out.split("against the key [mm]:")[1].splitlines()
    assert [row.split()[0] for row in rows[2:5]] == ["1", "2", "3"]
