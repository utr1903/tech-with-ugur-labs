"""Tests for the solve command."""

from __future__ import annotations

import pytest

from app.cases import CASE_NAMES
from app.commands.invoke import Invoke
from app.commands.solve_format import sig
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
        (("plate",), "cantilever-end-shear"),
        (("patch", "--element", "q8"), "q4"),
        (("cantilever-end-shear", "--mesh", "0x4"), "NXxNZ"),
        (("cantilever-end-shear", "--mesh", "4"), "NXxNZ"),
        (("cantilever-end-shear", "--mesh", "axb"), "NXxNZ"),
        (("cantilever-end-shear", "--mesh", "40x40"), "1300"),
        (("patch", "--mesh", "4x4"), "fixed"),
    ],
)
def test_solve_command_rejects(
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
    argv: tuple[str, ...],
    named: str,
) -> None:
    # Property: a value that does not exist is one plain line naming the valid
    # ones, exit 1.
    assert invoke(settings, "solve", *argv) == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert named in lines[0]
    assert "Traceback" not in lines[0]


def test_solve_command_prints_sections(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: a patch solve with Q4 prints the mesh, k_e, nodes, stresses,
    # reactions and the solve time.
    assert invoke(settings, "solve", "patch", "--element", "q4") == 0
    out = capsys.readouterr().out
    for text in ("unknowns", "k_e", "1e9", "centroid", "reactions", "solve time:"):
        assert text in out


def test_negative_zero_prints_as_zero() -> None:
    # Property: -0.0 prints "0", a real negative value keeps its sign.
    assert sig(-0.0, 3) == "0"
    assert sig(-1.5e-20, 3) == "-1.5e-20"
