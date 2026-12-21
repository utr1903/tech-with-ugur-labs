"""Checks for the printed form of one check line."""

from __future__ import annotations

from app.checks.model import CheckResult, line_of, record, sci


def result(*, passed: bool) -> CheckResult:
    """A check line for the patch case on a 4x4 Q4 mesh."""
    return CheckResult(
        check="patch",
        case="patch",
        element="q4",
        meshes="4x4",
        computed="largest nodal error",
        value=3e-14,
        shown=sci(3e-14),
        limit="1.0e-11",
        passed=passed,
    )


def test_a_line_names_value_and_limit() -> None:
    # Property: a passing line shows what was computed, its value and its limit.
    assert line_of(result(passed=True)) == (
        "patch: patch, q4, 4x4: largest nodal error = 3.0e-14 (limit 1.0e-11)"
    )


def test_a_failing_line_says_so() -> None:
    # Property: a line whose value is outside its limit ends "(does not hold)".
    assert line_of(result(passed=False)).endswith("(does not hold)")


def test_a_line_without_an_element_leaves_it_out() -> None:
    # Property: an empty element or mesh field is dropped from the line.
    line = line_of(
        record("link", "part 1 beam", "", "L = 1 m", "c", 1.5, limit="1.5", passed=True)
    )
    assert line == "link: part 1 beam, L = 1 m: c = 1.5e+00 (limit 1.5)"


def test_a_line_without_a_limit_says_so() -> None:
    # Property: a line not held to a limit names that instead of a limit.
    line = line_of(
        record(
            "locking",
            "cantilever-end-moment",
            "t3",
            "1x1",
            "zeta",
            0.5,
            limit="no closed form",
            passed=True,
            held_to_limit=False,
            shown="0.500",
        )
    )
    assert line == (
        "locking: cantilever-end-moment, t3, 1x1: "
        "zeta = 0.500 (no limit: no closed form)"
    )
