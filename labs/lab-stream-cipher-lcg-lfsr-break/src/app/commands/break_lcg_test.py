"""Checks for Eve's two LCG breaks, run through the commands on a live channel."""

from __future__ import annotations

import pytest

from app.attacks.findings import read_finding
from app.attacks.findings_codec import decode
from app.attacks.wire_break import WireFinding, read_with
from app.commands.invoke import Invoke
from app.generators.lcg import LcgKey
from app.keys.store import load_key, load_sent, wire_key_name
from app.keystream.generator import keystream
from app.logging_setup import Logger
from app.net.capture import Captured, append_capture, read_capture, start_capture
from app.net.format import HEADER
from app.settings import Settings
from app.tuning import PREDICTED_BYTES
from app.xor.core import xor_bytes

# A seed whose lcg session length is not a multiple of four, so the
# second session starts in the middle of a keystream word.
_SEED = 1
_TARGETS = ("lcg", "lcg-secret")
_VERDICTS = ("fails", "secure", "unbreakable")


@pytest.mark.parametrize("target", _TARGETS)
def test_without_a_capture_one_line_names_the_send_step(
    target: str, settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: breaking before sending gives one reader line naming `make <target>`.
    assert invoke(settings, "break", target) == 1
    out = capsys.readouterr().out
    assert len(out.splitlines()) == 1, out
    assert f"make {target}`" in out


def _check_finding(live: Settings, target: str, log: Logger) -> WireFinding:
    """Compares Eve's finding with the truth only the test holds."""
    finding = decode(target, read_finding(target, live.findings_dir, log=log))
    assert isinstance(finding, WireFinding)
    sent = load_sent(target, live.keys_dir, log=log)
    key = load_key(wire_key_name(target), live.keys_dir, log=log)
    assert finding.messages == sent.messages
    assert finding.headers_reproduced == len(sent.messages) - 1
    expected = keystream(key, finding.predicted_offset, PREDICTED_BYTES)
    assert finding.predicted == expected
    return finding


@pytest.mark.parametrize("target", _TARGETS)
def test_both_sessions_are_read_and_the_next_bytes_predicted(
    target: str,
    live: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: every message, every other header and the predicted bytes
    # are exact, for a first session and for a rerun that starts unaligned.
    assert invoke(live, "keys", "--seed", str(_SEED)) == 0
    for _ in range(2):
        assert invoke(live, "send", target) == 0
        capsys.readouterr()
        assert invoke(live, "break", target) == 0
        out = capsys.readouterr().out
        finding = _check_finding(live, target, log)
        n = len(finding.messages) - 1
        assert f"reproduces the header of {n} of {n} other messages" in out
        assert "known plaintext used: 64 bytes of one header" in out
        assert not [v for v in _VERDICTS if v in out.lower()]
    # The rerun started inside a word, the case the alignment rule is for.
    assert read_capture(live.capture_dir, target)[0].offset % 4 != 0


@pytest.mark.parametrize("target", _TARGETS)
def test_a_second_break_writes_the_same_file(
    target: str, live: Settings, invoke: Invoke
) -> None:
    # Property: no clock and no entropy, so the finding is byte-identical.
    assert invoke(live, "keys", "--seed", str(_SEED)) == 0
    assert invoke(live, "send", target) == 0
    assert invoke(live, "break", target) == 0
    path = live.findings_dir / f"{target}.json"
    first = path.read_bytes()
    assert invoke(live, "break", target) == 0
    assert path.read_bytes() == first


def test_the_true_key_reads_a_live_capture(
    live: Settings, invoke: Invoke, log: Logger
) -> None:
    # Property: read_with and the real key give back what alice sent.
    assert invoke(live, "keys", "--seed", str(_SEED)) == 0
    assert invoke(live, "send", "lcg-secret") == 0
    frames = read_capture(live.capture_dir, "lcg-secret")
    key = load_key(wire_key_name("lcg-secret"), live.keys_dir, log=log)
    assert isinstance(key, LcgKey)
    finding = read_with(
        key, frames, HEADER, session="lcg-secret", known_bytes=64, multipliers=1
    )
    assert finding.messages == load_sent("lcg-secret", live.keys_dir, log=log).messages
    assert finding.headers_reproduced == len(frames) - 1
    end = frames[-1].offset + len(frames[-1].ciphertext)
    assert finding.predicted == keystream(key, end, PREDICTED_BYTES)


def test_equal_words_leave_alpha_open_and_no_generator_is_accepted(
    settings: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: a keystream of one repeated word fits every alpha, so the
    # public break reports the count, accepts nothing and writes key None.
    word = bytes.fromhex("01020304")
    z = word * (len(HEADER) // len(word))
    start_capture(settings.capture_dir, "lcg")
    append_capture(settings.capture_dir, "lcg", Captured(0, xor_bytes(HEADER, z)))
    assert invoke(settings, "break", "lcg") == 0
    out = capsys.readouterr().out
    assert "4294967296 multipliers fit" in out and "not determined" in out
    assert "No generator was accepted" in out
    finding = decode("lcg", read_finding("lcg", settings.findings_dir, log=log))
    assert isinstance(finding, WireFinding)
    assert finding.key is None and finding.multipliers == 0
