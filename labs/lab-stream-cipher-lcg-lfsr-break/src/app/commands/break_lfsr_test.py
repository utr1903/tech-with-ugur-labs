"""Checks for Eve's LFSR break, run through the command on a live channel."""

from __future__ import annotations

import json

import pytest

from app.attacks.findings import read_finding
from app.attacks.findings_codec import decode
from app.attacks.wire_break import WireFinding
from app.commands import break_lfsr, break_wire
from app.commands.invoke import Invoke
from app.generators.lfsr import LfsrKey
from app.keys.store import load_key, load_sent, wire_key_name
from app.keystream.generator import keystream
from app.logging_setup import Logger
from app.net.capture import read_capture
from app.net.format import HEADER
from app.settings import Settings
from app.tuning import BM_MARGIN_BITS, LFSR_LENGTHS, PREDICTED_BYTES

_VERDICTS = ("fails", "secure", "unbreakable")


def test_without_a_capture_one_line_names_the_send_step(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: breaking before sending gives one reader line naming `make lfsr`.
    assert invoke(settings, "break", "lfsr") == 1
    out = capsys.readouterr().out
    assert len(out.splitlines()) == 1, out
    assert "make lfsr`" in out


@pytest.mark.parametrize("seed", range(1, len(LFSR_LENGTHS) + 1))
def test_every_message_is_read_and_the_next_bytes_predicted(
    seed: int,
    live: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: for each register length, in a first session and a rerun
    # that starts deep in the keystream, the key, every message, every
    # other header and the predicted bytes are exact.
    length = LFSR_LENGTHS[(seed - 1) % len(LFSR_LENGTHS)]
    assert invoke(live, "keys", "--seed", str(seed)) == 0
    for _ in range(2):
        assert invoke(live, "send", "lfsr") == 0
        capsys.readouterr()
        assert invoke(live, "break", "lfsr") == 0
        out = capsys.readouterr().out
        finding = decode("lfsr", read_finding("lfsr", live.findings_dir, log=log))
        assert isinstance(finding, WireFinding)
        sent = load_sent("lfsr", live.keys_dir, log=log)
        assert finding.key == load_key(wire_key_name("lfsr"), live.keys_dir, log=log)
        assert finding.messages == sent.messages
        assert finding.headers_reproduced == len(sent.messages) - 1
        end = finding.predicted_offset
        assert finding.predicted == keystream(finding.key, end, PREDICTED_BYTES)
        n = len(finding.messages) - 1
        assert f"reproduces the header of {n} of {n} other messages" in out
        assert f"key: 2L = {2 * length} bits (taps and state)" in out
        assert "known plaintext used: 64 bytes of one header" in out
        assert "= sigma_0 .. sigma_{L-1}" in out
        assert f"2L + {BM_MARGIN_BITS} = {2 * length + BM_MARGIN_BITS} <= 512" in out
        assert not [v for v in _VERDICTS if v in out.lower()]
    # The rerun starts after the first session's bytes, and the state line
    # says how many steps back that was: 8 per byte of offset.
    offset = read_capture(live.capture_dir, "lfsr")[0].offset
    assert offset > 0
    assert f"stepping the register back {8 * offset} times (8 x byte {offset})" in out


def test_a_second_break_writes_the_same_file(live: Settings, invoke: Invoke) -> None:
    # Property: no clock and no entropy, so the finding is byte-identical.
    assert invoke(live, "keys", "--seed", "1") == 0
    assert invoke(live, "send", "lfsr") == 0
    assert invoke(live, "break", "lfsr") == 0
    path = live.findings_dir / "lfsr.json"
    first = path.read_bytes()
    assert invoke(live, "break", "lfsr") == 0
    assert path.read_bytes() == first


def test_too_few_known_bits_leave_no_key_and_say_how_many_were_needed(
    live: Settings,
    invoke: Invoke,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: with 20 header bytes (160 bits) a register of length 61
    # needs 186, so it is found but refused: key None, exit 0, counts shown.
    assert invoke(live, "keys", "--seed", "1") == 0
    assert invoke(live, "send", "lfsr") == 0
    capsys.readouterr()
    short = HEADER[:20]
    monkeypatch.setattr(break_wire, "HEADER", short)
    monkeypatch.setattr(break_lfsr, "HEADER", short)
    assert invoke(live, "break", "lfsr") == 0
    out = capsys.readouterr().out
    assert "Known keystream bits: 160" in out
    assert "has length 61" in out and "2L + 64 = 186" in out and "160 were known" in out
    assert "No generator was accepted" in out
    assert not [v for v in _VERDICTS if v in out.lower()]
    payload = json.loads((live.findings_dir / "lfsr.json").read_text("utf-8"))
    assert payload["key"] is None and payload["multipliers"] == 0
    finding = decode("lfsr", payload)
    assert isinstance(finding, WireFinding) and finding.key is None
    assert not isinstance(finding.key, LfsrKey)


def test_a_header_at_keystream_bit_zero_needs_no_steps_back(
    live: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: in a first session the state line says no step was taken.
    assert invoke(live, "keys", "--seed", "1") == 0
    assert invoke(live, "send", "lfsr") == 0
    capsys.readouterr()
    assert invoke(live, "break", "lfsr") == 0
    out = capsys.readouterr().out
    assert "no steps back: the header starts at keystream bit 0" in out
