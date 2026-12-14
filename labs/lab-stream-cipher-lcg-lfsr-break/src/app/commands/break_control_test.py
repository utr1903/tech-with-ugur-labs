"""Checks for the control break: both solvers aimed at the hash-counter keystream."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from app.arith.berlekamp_massey import Register, berlekamp_massey
from app.attacks.control_trace import (
    DISK_FIT_BYTES,
    FORWARD_LIMIT_BITS,
    ControlFinding,
    SolverTrace,
    disk_trace,
    extend_register,
    held_out,
    wire_trace,
)
from app.attacks.findings import read_finding
from app.attacks.findings_codec import decode
from app.attacks.known import header_keystream, tail_keystream
from app.attacks.known_solve import KnownSolve, solve_known
from app.attacks.lcg_solve import ModulusTrace
from app.attacks.lfsr_solve import LfsrFit
from app.commands.invoke import Invoke
from app.generators.lfsr import lfsr_bits
from app.keys.conftest import make_entropy
from app.keys.draw import draw_lfsr
from app.logging_setup import Logger
from app.net.capture import read_capture
from app.net.format import HEADER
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
        # About n/2 of n bits, within six standard deviations of chance.
        n = trace.held_out_bits
        assert abs(trace.held_out_matched - n / 2) <= 6 * n**0.5 / 2
        assert trace.method == "none"
        assert (
            f"{trace.held_out_matched} of {trace.held_out_bits}, where guessing" in out
        )
    assert finding.wire.known_bytes == 64 and finding.disk.known_bytes == 512
    assert finding.wire.held_out_bits == 512 * (
        len(read_capture(live.capture_dir, "control")) - 1
    )
    assert finding.disk.held_out_bits == 4096
    assert "a register is accepted at 224 or below" in out
    assert "a register is accepted at 2016 or below" in out
    assert "half of the known bits = 256" in out
    assert "generator accepted      none" in out
    assert "the shortest register, run forward from the known bits" in out
    assert "give or take 30" in out
    assert "part 4 of the series" in out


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
        assert trace.lfsr_accepted and trace.method == "lfsr"
        assert trace.lfsr_length == LFSR_LENGTHS[(seed - 1) % len(LFSR_LENGTHS)]
        assert trace.held_out_matched == trace.held_out_bits > 0


def _accepted_lcg(trace: SolverTrace) -> None:
    """Checks a trace of LCG traffic: no register, every held-out bit reproduced."""
    assert not trace.lfsr_accepted
    assert trace.method == "lcg"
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


def _lfsr_run(
    live: Settings, invoke: Invoke, seed: int
) -> tuple[KnownSolve, KnownSolve]:
    """Returns the wire's and the disk's solves on LFSR traffic, keys removed."""
    assert invoke(live, "keys", "--seed", str(seed)) == 0
    assert invoke(live, "send", "lfsr") == 0
    assert invoke(live, "seal", "disk") == 0
    frames = read_capture(live.capture_dir, "lfsr")
    wire = solve_known(
        header_keystream(frames[0], HEADER), frames[0].offset, public_modulus=True
    )
    offset, tail = tail_keystream((live.disk_dir / IMAGE_NAMES["lfsr"]).read_bytes())
    disk = solve_known(tail[:DISK_FIT_BYTES], offset, public_modulus=False)
    return wire, disk


def test_the_forward_run_reproduces_a_real_lfsr_without_any_generator(
    live: Settings, invoke: Invoke
) -> None:
    # Property: with the key dropped, the register run forward predicts
    # every held-out bit of a real LFSR capture and of a real LFSR image.
    wire, disk = _lfsr_run(live, invoke, 1)
    frames = read_capture(live.capture_dir, "lfsr")
    others = [(f.offset, header_keystream(f, HEADER)) for f in frames[1:]]
    held = held_out(replace(wire, key=None), frames[0].offset, 64, others)
    assert held.bits == 512 * len(others) and held.matched == held.bits
    assert held.predicted == b"".join(actual for _, actual in others)
    offset, tail = tail_keystream((live.disk_dir / IMAGE_NAMES["lfsr"]).read_bytes())
    half = DISK_FIT_BYTES
    segment = [(offset + half, tail[half:])]
    held = held_out(replace(disk, key=None), offset, half, segment)
    assert held.bits == 8 * (len(tail) - half) and held.matched == held.bits
    assert held.predicted == tail[half:]


@pytest.mark.parametrize("length", (61, 127))
def test_extend_register_continues_the_sequence(length: int) -> None:
    # Property: running the fitted register forward gives the key's own bits.
    key = draw_lfsr(length, make_entropy(f"control-{length}"))
    bits = lfsr_bits(key, 0, 2 * length + 300)
    register = berlekamp_massey(bits[: 2 * length])
    assert register.length == length
    assert extend_register(register, bits[: 2 * length], 300) == list(
        bits[2 * length :]
    )


def test_a_register_of_length_zero_predicts_zeros() -> None:
    # Property: the count equals the number of zero bits held out, and
    # bits beyond the step bound are left out of the total and of the
    # predicted bits.
    zero = Register(0, 1)
    assert extend_register(zero, (1, 0, 1), 5) == [0] * 5
    solved = KnownSolve(
        (1, 0, 1), ModulusTrace(0, 1, None), LfsrFit(zero, 3, False), None
    )
    actual = bytes([0b10110000, 0x00, 0xFF])
    near = (10, actual)
    far = (10 + FORWARD_LIMIT_BITS, actual)
    held = held_out(solved, 0, 1, [near, far])
    assert (held.bits, held.matched, held.predicted) == (24, 13, bytes(3))
