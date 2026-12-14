"""Checks for the tables `make verify` prints and the totals under them."""

from __future__ import annotations

import pytest

from app.verify.report import (
    Check,
    TargetResult,
    VerifyReport,
    not_run,
    stale_hint,
    write_report,
)


def _result(target: str, *passed: bool) -> TargetResult:
    """A target whose checks pass or fail as listed."""
    checks = tuple(
        Check(target, f"check {i}", "1", "1" if ok else "2", ok)
        for i, ok in enumerate(passed)
    )
    return TargetResult(target, checks, ("a note",), ran=True)


def test_each_target_is_a_table_of_check_expected_found_and_match(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: a header row, one aligned row per check with yes or no,
    # the target's notes, then the totals computed from the rows.
    write_report(VerifyReport((_result("lcg", True, False),)))
    assert capsys.readouterr().out.splitlines() == [
        "lcg",
        "  check    expected  found  match",
        "  check 0  1         1      yes",
        "  check 1  1         2      no",
        "  a note",
        "checks passed: 1 of 2; targets not run: none",
    ]


def test_a_target_without_findings_is_one_line_and_named_in_the_totals(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: "not run" names the make step and counts as neither pass
    # nor fail; the totals list it.
    report = VerifyReport((_result("lcg", True), not_run("lfsr"), not_run("disk")))
    write_report(report)
    out = capsys.readouterr().out.splitlines()
    assert "lfsr: not run (make break-lfsr)" in out
    assert out[-1] == "checks passed: 1 of 1; targets not run: lfsr, disk"
    assert report.all_matched


def test_the_report_matches_only_if_something_ran_and_every_check_passed() -> None:
    # Property: one failed check, or no target run at all, is not a match.
    assert not VerifyReport((_result("lcg", True, False),)).all_matched
    assert not VerifyReport((not_run("lcg"), not_run("lfsr"))).all_matched
    assert VerifyReport((_result("lcg", True), not_run("lfsr"))).ran
    assert not VerifyReport((not_run("lcg"),)).ran


def test_the_counts_cover_every_check_of_every_target() -> None:
    # Property: passed and total are summed over all targets that ran.
    report = VerifyReport((_result("lcg", True, False), _result("lfsr", True, True)))
    assert (report.passed, len(report.checks)) == (3, 4)
    assert report.not_run == ()


def test_the_stale_hint_names_the_step_and_the_break_to_run_again() -> None:
    # Property: the hint names what can have happened since the break
    # (findings do not survive `make keys`) and the target's own break.
    assert stale_hint("lcg-secret", "send") == (
        "these findings may be from before the last send; "
        "run make break-lcg-secret again"
    )
    assert stale_hint("disk", "seal").startswith(
        "these findings may be from before the last seal;"
    )
