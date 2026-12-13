"""Checks for `app verify` and `app check-isolation` end to end."""

from __future__ import annotations

import io
import json
import sys

import pytest

from app.attacks.findings import DiskFinding, read_finding, write_finding
from app.commands.invoke import Invoke
from app.keys.store import load_pad, load_sent
from app.logging_setup import Logger
from app.settings import Settings

_SEED = 1

# Every row of the table, in order: (group, check).
_ROWS = (
    ("works", "otp wire"),
    ("works", "otp disk"),
    ("works", "snapshot disk"),
    ("works", "repeat disk"),
    ("works", "restart wire"),
    ("breaks", "crib-drag"),
    ("breaks", "many-time pad"),
    ("breaks", "snapshots"),
    ("breaks", "key length"),
    ("breaks", "key"),
    ("breaks", "zero padding"),
    ("control", "crib-drag fails"),
    ("control", "column solve fails"),
    ("control", "no key length"),
    ("control", "no padding key"),
    ("control", "decoy key"),
    ("theory", "uniform key"),
    ("theory", "one bit fixed"),
    ("theory", "one-byte key"),
    ("theory", "pad cancels"),
    ("theory", "Hamming distance"),
)

_ISOLATED = {
    "services": {
        "eve": {
            "network_mode": "none",
            "volumes": [
                {"type": "volume", "source": n, "target": f"/app/{n}", "read_only": ro}
                for n, ro in (("capture", True), ("disk", True), ("findings", False))
            ],
        },
        "wire": {"volumes": []},
    }
}


def _walk(live: Settings, invoke: Invoke) -> None:
    """Runs every step of the lecture: send, seal and break."""
    steps = (
        ("keys", "--seed", str(_SEED)),
        ("send", "otp"),
        ("seal", "otp"),
        ("break", "otp"),
        ("send", "restart"),
        ("break", "cribdrag"),
        ("break", "restart"),
        ("seal", "snapshot"),
        ("break", "snapshot"),
        ("seal", "repeat"),
        ("break", "disk"),
    )
    for step in steps:
        assert invoke(live, *step) == 0, step


def _rows(out: str) -> dict[str, list[str]]:
    """The table's rows by check name, each split into its columns."""
    rows: dict[str, list[str]] = {}
    for line in out.splitlines():
        cells = [c.strip() for c in line.split("  ") if c.strip()]
        # Only table rows carry a verdict in the third column.
        if len(cells) >= 3 and cells[2] in ("PASS", "FAIL"):
            rows[cells[1]] = cells
    return rows


def test_verify_passes_every_check_after_the_whole_walk(
    live: Settings, invoke: Invoke, log: Logger, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a complete walk passes all 21 checks in lecture order, and
    # the table shows no pad byte and no message text.
    _walk(live, invoke)
    capsys.readouterr()
    assert invoke(live, "verify") == 0
    out = capsys.readouterr().out
    rows = _rows(out)
    assert [(r[0], name) for name, r in rows.items()] == list(_ROWS)
    assert all(r[2] == "PASS" for r in rows.values()), out
    assert out.splitlines()[-1] == "21 of 21 checks passed"
    pad = load_pad("restart-wire", live.keys_dir, log=log)
    assert pad[:8].hex() not in out
    message = load_sent("restart", live.keys_dir, log=log).messages[2]
    assert message[20:50].decode() not in out


def test_verify_fails_a_tampered_or_missing_finding_and_nothing_else(
    live: Settings, invoke: Invoke, log: Logger, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: one wrong key byte fails exactly the key checks; a deleted
    # finding fails its checks naming the step to run, with no traceback.
    _walk(live, invoke)
    disk = read_finding("disk", live.findings_dir, log=log)
    assert isinstance(disk, DiskFinding)
    wrong = bytes([disk.key[0] ^ 1]) + disk.key[1:]
    write_finding(
        "disk", DiskFinding(disk.length, True, wrong, wrong), live.findings_dir, log=log
    )
    (live.findings_dir / "restart.json").unlink()
    capsys.readouterr()
    assert invoke(live, "verify") == 1
    out = capsys.readouterr().out
    failed = {name for name, r in _rows(out).items() if r[2] == "FAIL"}
    assert failed == {"key", "zero padding", "many-time pad"}
    assert "run `make break-restart` first" in _rows(out)["many-time pad"][3]
    assert "Traceback" not in out
    assert out.splitlines()[-2] == "18 of 21 checks passed"


def test_verify_before_any_step_fails_each_check_naming_its_step(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: missing inputs are FAIL rows that name a step, never a crash;
    # only the counting checks, which need no step, pass.
    assert invoke(settings, "verify") == 1
    out = capsys.readouterr().out
    rows = _rows(out)
    assert len(rows) == len(_ROWS)
    passing = {name for name, r in rows.items() if r[2] == "PASS"}
    assert passing == {"uniform key", "one bit fixed", "one-byte key"}
    for name, r in rows.items():
        assert name in passing or "run `make" in r[3], r
    assert "Traceback" not in out


def test_check_isolation_passes_a_sound_configuration(
    settings: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: a sound configuration on stdin passes every isolation check.
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(_ISOLATED)))
    assert invoke(settings, "check-isolation") == 0
    assert "10 of 10 checks passed" in capsys.readouterr().out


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
