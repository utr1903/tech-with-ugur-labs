from __future__ import annotations

import pytest

from app.errors import CheckFailedError
from app.verdict import expect


def test_expect_pass_writes_line(capsys: pytest.CaptureFixture[str]) -> None:
    expect(True, "health ok", detail="version 0.23.6")

    assert capsys.readouterr().out == "PASS  health ok (version 0.23.6)\n"


def test_expect_fail_writes_line_and_raises(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(CheckFailedError, match="health ok"):
        expect(False, "health ok", detail="version 0.1")

    assert capsys.readouterr().out == "FAIL  health ok (version 0.1)\n"
