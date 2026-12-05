from __future__ import annotations

import pytest

from app.errors import CheckFailedError
from app.verdict import Verdict, expect, expect_all


def test_expect_pass_writes_line(capsys: pytest.CaptureFixture[str]) -> None:
    expect(True, "health ok", detail="version 0.23.6")

    assert capsys.readouterr().out == "PASS  health ok (version 0.23.6)\n"


def test_expect_fail_writes_line_and_raises(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(CheckFailedError, match="health ok"):
        expect(False, "health ok", detail="version 0.1")

    assert capsys.readouterr().out == "FAIL  health ok (version 0.1)\n"


def test_expect_all_prints_every_line_then_raises(
    capsys: pytest.CaptureFixture[str],
) -> None:
    verdicts = [
        Verdict(False, "first", "bad"),
        Verdict(True, "second", "good"),
        Verdict(False, "third", "bad too"),
    ]

    with pytest.raises(CheckFailedError, match="first, third"):
        expect_all(verdicts)

    assert capsys.readouterr().out == (
        "FAIL  first (bad)\nPASS  second (good)\nFAIL  third (bad too)\n"
    )


def test_expect_all_passes(capsys: pytest.CaptureFixture[str]) -> None:
    expect_all([Verdict(True, "one", "ok")])

    assert capsys.readouterr().out == "PASS  one (ok)\n"
