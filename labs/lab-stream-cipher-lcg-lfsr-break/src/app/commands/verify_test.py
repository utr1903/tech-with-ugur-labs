"""Checks for `make verify`, run through the program on real breaks."""

from __future__ import annotations

import json
import re
from collections.abc import Callable

import pytest

from app.attacks.findings import Payload
from app.commands.invoke import Invoke
from app.keys.store import save_key, wire_key_name
from app.logging_setup import Logger
from app.settings import Settings
from app.verify.key_checks_test import shared_factor_key

# Words that would state a verdict instead of a comparison.
_VERDICTS = ("secure", "broken", "safe", "success")


def _run(settings: Settings, invoke: Invoke, *steps: tuple[str, ...]) -> None:
    """Runs each step as `app <step>`, each of which must succeed."""
    for step in steps:
        assert invoke(settings, *step) == 0, step


def _unmatched(out: str) -> list[str]:
    """The table rows whose last cell is "no"."""
    return [line.strip() for line in out.splitlines() if line.endswith("  no")]


def _edit(settings: Settings, target: str, change: Callable[[Payload], None]) -> None:
    """Rewrites one findings file through `change(payload)`."""
    path = settings.findings_dir / f"{target}.json"
    payload = json.loads(path.read_text("utf-8"))
    change(payload)
    path.write_text(json.dumps(payload), "utf-8")


def test_with_no_findings_one_line_names_a_break_and_the_exit_is_not_zero(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: nothing to compare is one reader line and a failed exit.
    _run(settings, invoke, ("keys", "--seed", "2"))
    capsys.readouterr()
    assert invoke(settings, "verify") == 1
    out = capsys.readouterr().out
    assert len(out.splitlines()) == 1, out
    assert "make break-lcg" in out


def test_one_break_is_compared_and_the_others_are_not_run(
    live: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: the lcg rows all match; every other target is one "not run"
    # line, neither passed nor failed, and the totals say so.
    _run(live, invoke, ("keys", "--seed", "2"), ("send", "lcg"), ("break", "lcg"))
    capsys.readouterr()
    assert invoke(live, "verify") == 0
    out = capsys.readouterr().out
    assert "lfsr: not run (make break-lfsr)" in out
    assert out.splitlines()[-1] == (
        "checks passed: 6 of 6; targets not run: lcg-secret, lfsr, disk, control"
    )
    assert _unmatched(out) == []


def test_every_break_matches_and_each_edited_field_fails_only_its_row(
    live: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: honest findings of every step match in full; then one
    # message byte, one predicted byte, the count of multipliers or the
    # archive's digest changed fails exactly the row comparing it.
    _run(live, invoke, ("keys", "--seed", "3"))
    for target in ("lcg", "lcg-secret", "lfsr"):
        _run(live, invoke, ("send", target), ("break", target))
    _run(live, invoke, ("seal", "disk"), ("break", "disk"))
    _run(live, invoke, ("send", "control"), ("seal", "control"), ("break", "control"))
    capsys.readouterr()
    assert invoke(live, "verify") == 0
    out = capsys.readouterr().out
    assert _unmatched(out) == [] and "targets not run: none" in out
    assert not [word for word in _VERDICTS if word in out.lower()]
    edits: dict[tuple[str, str], Callable[[Payload], None]] = {
        ("lcg", "messages"): lambda p: p["messages"].__setitem__(
            2, ("00" if p["messages"][2][:2] != "00" else "01") + p["messages"][2][2:]
        ),
        ("lcg-secret", "prediction"): lambda p: p.__setitem__(
            "predicted",
            ("00" if p["predicted"][:2] != "00" else "01") + p["predicted"][2:],
        ),
        ("disk", "lcg image: archive sha256"): lambda p: p["lcg"].__setitem__(
            "archive_sha256", "0" * 64
        ),
    }
    for (target, row), change in edits.items():
        original = (live.findings_dir / f"{target}.json").read_text("utf-8")
        _edit(live, target, change)
        assert invoke(live, "verify") == 1
        unmatched = _unmatched(capsys.readouterr().out)
        assert len(unmatched) == 1 and unmatched[0].startswith(row), unmatched
        (live.findings_dir / f"{target}.json").write_text(original, "utf-8")
    _edit(
        live, "lcg-secret", lambda p: p.__setitem__("multipliers", p["multipliers"] + 1)
    )
    assert invoke(live, "verify") == 1
    unmatched = _unmatched(capsys.readouterr().out)
    assert len(unmatched) == 1 and unmatched[0].startswith("multipliers = gcd")


def test_a_break_left_before_the_last_send_fails_its_session_rows(
    live: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: after a second send the old finding's key still matches;
    # the seed sends the same bodies again, so the messages match too, but
    # the prediction is of bytes alice has now used, and the hint names the
    # break to run again.
    _run(live, invoke, ("keys", "--seed", "4"), ("send", "lfsr"), ("break", "lfsr"))
    _run(live, invoke, ("send", "lfsr"))
    capsys.readouterr()
    assert invoke(live, "verify") == 1
    out = capsys.readouterr().out
    assert [row.split()[0] for row in _unmatched(out)] == ["prediction,"]
    assert "run make break-lfsr again" in out


def test_a_control_finding_without_a_sent_record_names_make_control(
    live: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: the truth the finding is compared with is missing: the run
    # fails with one closing reader line that names the step to run, and
    # no traceback.
    _run(live, invoke, ("keys", "--seed", "2"))
    _run(live, invoke, ("send", "control"), ("seal", "control"), ("break", "control"))
    (live.keys_dir / "sent-control.json").unlink()
    capsys.readouterr()
    assert invoke(live, "verify") == 1
    out = capsys.readouterr().out
    last = out.splitlines()[-1]
    assert "make control" in last and last.startswith("The command 'verify' failed")
    assert "Traceback" not in out


def test_a_secret_modulus_with_six_fitting_multipliers_matches_every_row(
    live: Settings,
    invoke: Invoke,
    silent_log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: a key with g = gcd(Delta_0, mu) = 6 written into the key
    # store goes through the real send, break and verify; Eve's multiplier
    # need not be alice's, and every row still matches, g included.
    _run(live, invoke, ("keys", "--seed", "2"))
    key = shared_factor_key()
    save_key(wire_key_name("lcg-secret"), key, live.keys_dir, log=silent_log)
    _run(live, invoke, ("send", "lcg-secret"), ("break", "lcg-secret"))
    capsys.readouterr()
    assert invoke(live, "verify") == 0
    out = capsys.readouterr().out
    assert _unmatched(out) == []
    assert re.search(r"multipliers = gcd\(Delta_0, mu\) +6 +6 +yes$", out, re.M)
    # alpha is asked for only modulo mu / g, and Eve's agrees there.
    residue = f"{key.multiplier % (key.modulus // 6)} mod {key.modulus // 6}"
    assert re.search(rf"alpha mod mu/g +{residue} +{residue} +yes$", out, re.M)
    assert out.splitlines()[-1].startswith("checks passed: 7 of 7;")
