from __future__ import annotations

import hashlib
import json

import pytest

from app.commands import coding
from app.errors import CheckFailedError
from app.hermes.fakes_test import (
    Scripted,
    ScriptedRun,
    hermes,
    run_completed,
    tool_call,
    tool_message,
)
from app.logging_setup import get_logger

_NONCE = "0123456789abcdef"
_DIGEST = hashlib.sha256(_NONCE.encode()).hexdigest()


def _run(tool: str, tool_output: str, answer: str) -> ScriptedRun:
    envelope = json.dumps({"output": tool_output, "exit_code": 0, "error": None})
    return ScriptedRun(
        events=(*tool_call(0, tool, "python3 digest.py"), run_completed(2, answer)),
        messages=(tool_message(tool, envelope),),
    )


def test_coding_checks_digest(capsys: pytest.CaptureFixture[str]) -> None:
    fake = Scripted((_run("terminal", _DIGEST + "\n", _DIGEST),))

    coding.run(hermes=hermes(fake), log=get_logger(), nonce=_NONCE)

    out = capsys.readouterr().out
    assert out.count("PASS") == 3
    assert f"`{_NONCE}`" in fake.prompts[0]


def test_coding_accepts_execute_code() -> None:
    fake = Scripted((_run("execute_code", _DIGEST, _DIGEST),))

    coding.run(hermes=hermes(fake), log=get_logger(), nonce=_NONCE)


def test_coding_fails_on_wrong_digest() -> None:
    wrong = hashlib.sha256(b"other").hexdigest()
    fake = Scripted((_run("terminal", wrong, wrong),))

    with pytest.raises(CheckFailedError, match="digest"):
        coding.run(hermes=hermes(fake), log=get_logger(), nonce=_NONCE)


def test_coding_fails_without_code_tool() -> None:
    # Right answer, but no code was run: the check must not pass.
    fake = Scripted((ScriptedRun(events=(run_completed(0, _DIGEST),)),))

    with pytest.raises(CheckFailedError, match="terminal"):
        coding.run(hermes=hermes(fake), log=get_logger(), nonce=_NONCE)


def test_coding_random_nonce_by_default() -> None:
    fake = Scripted((_run("terminal", "x", "x"),))

    with pytest.raises(CheckFailedError):
        coding.run(hermes=hermes(fake), log=get_logger())

    assert _NONCE not in fake.prompts[0]
