"""Checks for the control break: both solvers aimed at the hash-counter keystream."""

from __future__ import annotations

import json

import pytest

from app.attacks.control_trace import (
    ControlFinding,
    SolverTrace,
    disk_trace,
    wire_trace,
)
from app.attacks.findings import read_finding
from app.attacks.findings_codec import decode
from app.commands.invoke import Invoke
from app.logging_setup import Logger
from app.net.capture import read_capture
from app.settings import Settings
from app.tuning import LFSR_LENGTHS
from app.vault.images import IMAGE_NAMES

# Words that would state a verdict; the output states numbers only.
_VERDICTS = (
    "fail",
    "secure",
    "strong",
    "unbreakable",
    "random",
    "safe",
    "nothing to find",
    "unsolvable",
)


def _run_control(live: Settings, invoke: Invoke, seed: int = 1) -> None:
    """Draws keys, sends the control session and seals the control image."""
    assert invoke(live, "keys", "--seed", str(seed)) == 0
    assert invoke(live, "send", "control") == 0
    assert invoke(live, "seal", "control") == 0


def test_before_the_control_ran_one_line_names_it(
    settings: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: breaking before `make control` gives one reader line naming it.
    assert invoke(settings, "break", "control") == 1
    out = capsys.readouterr().out
    assert len(out.splitlines()) == 1, out
    assert "make control`" in out


def test_neither_solver_accepts_the_control_and_the_numbers_are_printed(
    live: Settings,
    invoke: Invoke,
    log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: on the control capture and image no modulus is found, no
    # register is accepted, and held-out bits match at about half.
    _run_control(live, invoke)
    capsys.readouterr()
    assert invoke(live, "break", "control") == 0
    out = capsys.readouterr().out
    finding = decode("control", read_finding("control", live.findings_dir, log=log))
    assert isinstance(finding, ControlFinding)
    for trace in (finding.wire, finding.disk):
        assert trace.lcg_modulus is None
        assert not trace.lfsr_accepted
        assert trace.held_out_matched < trace.held_out_bits
        assert (
            f"{trace.held_out_matched} of {trace.held_out_bits}, where guessing" in out
        )
    assert finding.wire.known_bytes == 64 and finding.disk.known_bytes == 1024
    assert finding.wire.held_out_bits == 512 * (
        len(read_capture(live.capture_dir, "control")) - 1
    )
    assert finding.disk.held_out_bits == 48
    assert "a register is accepted at 224 or below" in out
    assert "half of the known bits = 256" in out
    assert "the next part of the series" in out


def test_the_output_states_no_verdict(
    live: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: no sentence calls the keystream secure, strong, random,
    # safe or unbreakable, or says Eve fails.
    _run_control(live, invoke)
    capsys.readouterr()
    assert invoke(live, "break", "control") == 0
    out = capsys.readouterr().out.lower()
    assert [word for word in _VERDICTS if word in out] == []


def test_a_second_break_writes_the_same_file(live: Settings, invoke: Invoke) -> None:
    # Property: no clock and no entropy, so the finding is byte-identical.
    _run_control(live, invoke)
    assert invoke(live, "break", "control") == 0
    path = live.findings_dir / "control.json"
    first = path.read_bytes()
    assert invoke(live, "break", "control") == 0
    assert path.read_bytes() == first
    assert set(json.loads(first)) == {"disk", "wire"}


@pytest.mark.parametrize("seed", range(1, len(LFSR_LENGTHS) + 1))
def test_the_same_functions_accept_an_lfsr_capture_and_image(
    seed: int, live: Settings, invoke: Invoke
) -> None:
    # Property: the trace is not vacuous: on LFSR traffic the register is
    # accepted and every held-out bit is reproduced.
    assert invoke(live, "keys", "--seed", str(seed)) == 0
    assert invoke(live, "send", "lfsr") == 0
    assert invoke(live, "seal", "disk") == 0
    wire = wire_trace(read_capture(live.capture_dir, "lfsr"))
    disk = disk_trace((live.disk_dir / IMAGE_NAMES["lfsr"]).read_bytes())
    for trace in (wire, disk):
        assert trace.lfsr_accepted
        assert trace.lfsr_length == LFSR_LENGTHS[(seed - 1) % len(LFSR_LENGTHS)]
        assert trace.held_out_matched == trace.held_out_bits > 0


def _accepted_lcg(trace: SolverTrace) -> None:
    """Checks a trace of LCG traffic: no register, every held-out bit reproduced."""
    assert not trace.lfsr_accepted
    assert trace.held_out_matched == trace.held_out_bits > 0


def test_the_same_functions_accept_an_lcg_capture_and_image(
    live: Settings, invoke: Invoke
) -> None:
    # Property: on both LCGs the held-out bits are reproduced: through the
    # public-modulus solve on the wire, through the gcd on the secret
    # modulus of the wire and of the disk.
    assert invoke(live, "keys", "--seed", "1") == 0
    assert invoke(live, "send", "lcg") == 0
    assert invoke(live, "send", "lcg-secret") == 0
    assert invoke(live, "seal", "disk") == 0
    _accepted_lcg(wire_trace(read_capture(live.capture_dir, "lcg")))
    secret = wire_trace(read_capture(live.capture_dir, "lcg-secret"))
    _accepted_lcg(secret)
    assert secret.lcg_modulus is not None
    disk = disk_trace((live.disk_dir / IMAGE_NAMES["lcg"]).read_bytes())
    _accepted_lcg(disk)
    assert disk.lcg_modulus is not None
