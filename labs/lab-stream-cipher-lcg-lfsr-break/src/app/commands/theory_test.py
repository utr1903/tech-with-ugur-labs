"""Checks for `app theory`, the exact counting step."""

from __future__ import annotations

import dataclasses

import pytest

from app.commands.invoke import Invoke
from app.settings import Settings
from app.theory.gcd_rate import GcdRate
from app.theory.lcg_count import PeriodCount, count_full_period
from app.theory.lfsr_count import TapCount, count_maximal


def test_the_command_prints_the_five_sections_in_order(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: five numbered headings, in order, and exit code 0.
    assert invoke(settings, "theory") == 0
    out = capsys.readouterr().out
    headings = [
        line for line in out.splitlines() if line[:2] in {"1.", "2.", "3.", "4.", "5."}
    ]
    assert [h[:2] for h in headings] == ["1.", "2.", "3.", "4.", "5."]
    assert "changes from run to run" in out


def test_every_section_ends_with_a_computed_check_and_the_totals(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: items 1 to 4 are checks; when they hold the last line counts
    # four of four.
    assert invoke(settings, "theory") == 0
    out = capsys.readouterr().out
    assert out.splitlines()[-1] == "theory checks that held: 4 of 4"
    assert "pair by pair: yes" in out
    assert "at every length: yes" in out


def test_a_false_period_count_fails_the_step_and_names_item_one(
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: a count that disagrees with Hull-Dobell prints "no", counts
    # three of four and exits non-zero with one closing line naming item 1.
    def wrong(modulus: int) -> PeriodCount:
        return dataclasses.replace(count_full_period(modulus), disagreements=3)

    monkeypatch.setattr("app.commands.theory_counts.count_full_period", wrong)
    assert invoke(settings, "theory") == 1
    out = capsys.readouterr().out
    assert "pair by pair: no" in out
    assert "theory checks that held: 3 of 4" in out
    last = out.splitlines()[-1]
    assert last == "The command 'theory' failed: theory check 1 did not hold"


def test_a_false_tap_count_fails_the_step_and_names_item_two(
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: one length whose maximal count differs from the prediction
    # fails item 2 only.
    def wrong(length: int) -> TapCount:
        return dataclasses.replace(count_maximal(length), maximal=0)

    monkeypatch.setattr("app.commands.theory_counts.count_maximal", wrong)
    assert invoke(settings, "theory") == 1
    out = capsys.readouterr().out
    assert "at every length: no" in out
    assert out.splitlines()[-1].endswith("theory check 2 did not hold")


def test_the_gcd_rate_is_reported_and_never_decides_the_exit_code(
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Property: item 5 is an estimate, not a check: rates above 1/zeta(h)
    # get their computed sentence, no yes/no line, and the step exits 0.
    def above(terms: int, trials: int, seed: int) -> GcdRate:
        del seed
        return GcdRate(terms, trials, trials, 0.5)

    monkeypatch.setattr("app.commands.theory_trials.gcd_rate", above)
    assert invoke(settings, "theory") == 0
    out = capsys.readouterr().out
    section = out.split("5. How often h gcd terms give the modulus")[1]
    assert "The measured rate is not below 1/zeta(h) in every row." in section
    assert not any(line.endswith((": yes", ": no")) for line in section.splitlines())
    assert out.splitlines()[-1] == "theory checks that held: 4 of 4"
