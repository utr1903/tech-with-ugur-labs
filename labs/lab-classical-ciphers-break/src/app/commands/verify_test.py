"""Checks for `app verify` and `app check-isolation` end to end."""

from __future__ import annotations

import io
import json
import sys

import pytest

from app.attacks.findings import Finding, write_finding
from app.commands.invoke import Invoke
from app.logging_setup import Logger
from app.settings import Settings

_SEED = 8

_ISOLATED = {
    "services": {
        "eve": {
            "network_mode": "none",
            "volumes": [
                {
                    "type": "volume",
                    "source": "findings",
                    "target": "/app/findings",
                    "read_only": False,
                }
            ],
        },
        "wire": {"volumes": []},
    }
}


def _walk(live: Settings, invoke: Invoke) -> None:
    """Runs every step of the lecture, sending, sealing and breaking."""
    assert invoke(live, "keys", "--seed", str(_SEED)) == 0
    for cipher in ("caesar", "substitution", "vigenere", "control"):
        assert invoke(live, "send", cipher) == 0
    assert invoke(live, "seal") == 0
    for target in ("caesar", "substitution", "vigenere", "control", "disk"):
        assert invoke(live, "break", target) == 0


def _lines(capsys: pytest.CaptureFixture[str]) -> list[str]:
    """Everything the last command wrote, as lines."""
    return capsys.readouterr().out.splitlines()


def test_verify_passes_every_check_after_the_whole_walk(
    live: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a complete walk passes every check and prints the summary line.
    _walk(live, invoke)
    capsys.readouterr()
    assert invoke(live, "verify") == 0
    lines = _lines(capsys)
    assert all(line.startswith("PASS") for line in lines[:-1])
    total = len(lines) - 1
    assert lines[-1] == f"{total} of {total} checks passed"
    assert any(line.startswith("PASS  caesar-network") for line in lines)
    assert any("theory-index-period-16" in line for line in lines)


def test_verify_prints_no_key_and_no_plaintext(
    live: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: the table shows accuracies and verdicts, never a key or a message.
    _walk(live, invoke)
    capsys.readouterr()
    invoke(live, "verify")
    out = capsys.readouterr().out
    sent = json.loads((live.keys_dir / "sent-vigenere.json").read_text())
    assert sent["messages"][0][:30] not in out
    assert " ".join(str(k) for k in sent["key"]) not in out


def test_verify_before_any_step_prints_the_full_table_naming_steps(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: missing inputs are FAIL lines that name the step, never a crash.
    assert invoke(settings, "verify") == 1
    lines = _lines(capsys)
    fails = [line for line in lines if line.startswith("FAIL")]
    assert len(fails) >= 15
    assert any("make keys" in line for line in fails)
    assert "Traceback" not in "".join(lines)
    assert lines[-2].endswith("checks passed")


def test_verify_fails_when_a_finding_is_corrupted(
    live: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: one wrong key in Eve's findings fails that check and the exit code.
    _walk(live, invoke)
    write_finding(Finding("caesar", (0,), ("A",), True), live.findings_dir, log=log)
    capsys.readouterr()
    assert invoke(live, "verify") == 1
    out = capsys.readouterr().out
    assert "FAIL  caesar-network" in out
    assert "PASS  vigenere-network" in out


def test_check_isolation_passes_a_sound_configuration(
    settings: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: a sound configuration on stdin passes every isolation check.
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(_ISOLATED)))
    assert invoke(settings, "check-isolation") == 0
    assert "7 of 7 checks passed" in capsys.readouterr().out


def test_check_isolation_rejects_input_that_is_not_json(
    settings: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: unreadable input is one FAIL line and exit code 1.
    monkeypatch.setattr(sys, "stdin", io.StringIO("this is not json"))
    assert invoke(settings, "check-isolation") == 1
    out = capsys.readouterr().out
    assert out.count("FAIL") == 1
    assert "compose-config" in out


def test_check_isolation_catches_a_leak(
    settings: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: a keys volume on eve fails the audit with exit code 1.
    leaky = json.loads(json.dumps(_ISOLATED))
    leaky["services"]["eve"]["volumes"].append(
        {"type": "volume", "source": "keys", "target": "/app/keys", "read_only": True}
    )
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(leaky)))
    assert invoke(settings, "check-isolation") == 1
    assert "FAIL  eve-no-keys-volume" in capsys.readouterr().out
