"""Checks for the derive and cases commands."""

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


def test_derive_prints_the_derivation(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: a valid derivation exits 0 and prints the reactions.
    assert invoke(settings, "derive", "bar-tip-force") == 0
    assert "Reactions" in capsys.readouterr().out


def test_derive_latex(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: --format latex prints $$ blocks.
    code = invoke(settings, "derive", "beam-cantilever-tip-force", "--format", "latex")
    assert code == 0
    assert "$$" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("argv", "listed"),
    [
        (("derive", "nothing"), "beam-propped-uniform"),
        (("derive", "bar-tip-force", "--theory", "timoshenko"), "bar"),
        (("derive", "bar-tip-force", "--format", "pdf"), "latex"),
        (("derive", "beam-propped-uniform", "--theory", "bar"), "timoshenko"),
    ],
)
def test_bad_values_fail_with_one_line(
    argv: tuple[str, ...],
    listed: str,
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
) -> None:
    # Property: an unknown case, theory or format exits 1 with one line of valid values.
    assert invoke(settings, *argv) == 1
    out = capsys.readouterr().out.strip().splitlines()
    assert len(out) == 1
    assert listed in out[0]
