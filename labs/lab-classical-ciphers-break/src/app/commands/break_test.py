"""Checks for Eve's attacks run end to end through the commands."""

from __future__ import annotations

import shutil

import pytest

from app.attacks.findings import read_finding
from app.commands.invoke import Invoke
from app.keys.generate import generate_keys
from app.logging_setup import Logger
from app.settings import Settings

_SEED = 4


def _sent(live: Settings, invoke: Invoke, *ciphers: str) -> None:
    """Draws keys for _SEED and sends one session per cipher."""
    assert invoke(live, "keys", "--seed", str(_SEED)) == 0
    for cipher in ciphers:
        assert invoke(live, "send", cipher) == 0


def test_break_before_send_prints_one_line_and_exits_1(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: no capture gives one reader line naming the step, no traceback.
    assert invoke(settings, "break", "caesar") == 1
    out = capsys.readouterr().out
    assert len(out.splitlines()) == 1
    assert "make caesar" in out
    assert "Traceback" not in out


def test_break_caesar_recovers_the_true_key(
    live: Settings, invoke: Invoke, log: Logger, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: Eve's finding holds the key alice used, and the output shows it.
    _sent(live, invoke, "caesar")
    capsys.readouterr()
    assert invoke(live, "break", "caesar") == 0
    finding = read_finding("caesar", live.findings_dir, log=log)
    assert finding.key == (generate_keys(_SEED).shift,)
    assert "runner-up" in capsys.readouterr().out


def test_break_vigenere_recovers_key_and_prints_the_table(
    live: Settings, invoke: Invoke, log: Logger, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: the true key comes back with its length marked in the table.
    _sent(live, invoke, "vigenere")
    capsys.readouterr()
    assert invoke(live, "break", "vigenere") == 0
    finding = read_finding("vigenere", live.findings_dir, log=log)
    assert finding.key == generate_keys(_SEED).vigenere
    assert finding.confident
    assert "<- chosen" in capsys.readouterr().out


def test_break_control_reports_no_confident_key_length(
    live: Settings, invoke: Invoke, log: Logger, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: the one-time pad shows no key length and the reader is warned.
    _sent(live, invoke, "control")
    capsys.readouterr()
    assert invoke(live, "break", "control") == 0
    assert not read_finding("control", live.findings_dir, log=log).confident
    out = capsys.readouterr().out
    assert "No key length stands out" in out
    assert "should not be trusted" in out


def test_break_control_explains_a_chance_crossing_on_thin_columns(
    live: Settings, invoke: Invoke, log: Logger, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a length that looks English only on thin columns is not trusted.
    # Seed 26's control crosses the threshold at L = 16, on 12-letter columns.
    assert invoke(live, "keys", "--seed", "26") == 0
    assert invoke(live, "send", "control") == 0
    capsys.readouterr()
    assert invoke(live, "break", "control") == 0
    assert not read_finding("control", live.findings_dir, log=log).confident
    out = capsys.readouterr().out
    assert "columns of 12 letters, too few to trust" in out
    assert "should not be trusted" in out


def test_break_substitution_recovers_the_true_key(
    live: Settings, invoke: Invoke, log: Logger
) -> None:
    # Property: hill climbing on captured text finds alice's substitution table.
    _sent(live, invoke, "substitution")
    assert invoke(live, "break", "substitution") == 0
    finding = read_finding("substitution", live.findings_dir, log=log)
    assert finding.key == generate_keys(_SEED).substitution


def test_break_seed_depends_only_on_ciphertext(live: Settings, invoke: Invoke) -> None:
    # Property: two runs on the same capture write identical finding files.
    _sent(live, invoke, "substitution")
    invoke(live, "break", "substitution")
    first = (live.findings_dir / "substitution.json").read_bytes()
    (live.findings_dir / "substitution.json").unlink()
    invoke(live, "break", "substitution")
    assert (live.findings_dir / "substitution.json").read_bytes() == first


def test_break_needs_nothing_but_the_capture(
    live: Settings, invoke: Invoke, log: Logger
) -> None:
    # Property: the attack needs nothing but the capture, even with no key store.
    _sent(live, invoke, "caesar")
    shutil.rmtree(live.keys_dir)
    assert invoke(live, "break", "caesar") == 0
    assert read_finding("caesar", live.findings_dir, log=log).key == (
        generate_keys(_SEED).shift,
    )
