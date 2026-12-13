"""Step 6 of the lecture, `make break-control`.

The same channel and the same disk image under a hash-counter keystream,
with both solvers of this lab aimed at it. The program prints what each
solver returned as measurements and concludes nothing about the keystream.
"""

from __future__ import annotations

from app.attacks.control_trace import (
    ControlFinding,
    SolverTrace,
    disk_trace,
    wire_trace,
)
from app.attacks.findings import write_finding
from app.attacks.findings_codec import encode
from app.commands.break_wire import first_known
from app.commands.render import labelled
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.tuning import BM_MARGIN_BITS
from app.vault.images import read_image

# Width of the label column of these tables, wide enough for the longest.
_WIDTH = 24

# What the closing paragraph says: scope only, no result.
_CLOSING = (
    "These are the two attacks of this lab: the gcd rule and the congruence "
    "for the LCG, Berlekamp-Massey for the LFSR. What they returned for this "
    "keystream is the numbers above. Why this keystream is built differently, "
    "and what else can be tried against a keystream, is the subject of the "
    "next part of the series."
)


def _show(title: str, held_out: str, trace: SolverTrace) -> None:
    """Writes what both solvers returned on one medium."""
    bits = 8 * trace.known_bytes
    write_line(title)
    labelled("known bytes", f"{trace.known_bytes} ({bits} bits)", width=_WIDTH)
    labelled("gcd of the terms", str(trace.lcg_gcd), width=_WIDTH)
    modulus = "none" if trace.lcg_modulus is None else str(trace.lcg_modulus)
    labelled("modulus in range", modulus, width=_WIDTH)
    # 2L + BM_MARGIN_BITS <= known bits is the rule a register is accepted by.
    labelled(
        "shortest register",
        f"{trace.lfsr_length}; half of the known bits = {bits // 2}; "
        f"a register is accepted at {(bits - BM_MARGIN_BITS) // 2} or below",
        width=_WIDTH,
    )
    labelled("register accepted", "yes" if trace.lfsr_accepted else "no", width=_WIDTH)
    labelled("held out", held_out, width=_WIDTH)
    labelled(
        "held-out bits matched",
        f"{trace.held_out_matched} of {trace.held_out_bits}, where guessing "
        f"gives about {trace.held_out_bits // 2}",
        width=_WIDTH,
    )


def break_control_target(settings: Settings, log: Logger) -> None:
    """Step 6: both solvers on the control's capture and on its image."""
    # Both inputs are read first, so a missing one is one line and no
    # half a printout.
    frames, _ = first_known(settings, "control")
    image = read_image(settings.disk_dir, "control", log=log)
    finding = ControlFinding(wire_trace(frames), disk_trace(image))
    # Leave the finding first, so it exists even if the output is cut short.
    write_finding("control", encode("control", finding), settings.findings_dir, log=log)
    _show(
        "Wire: the header of the first captured control message",
        f"the header keystream bits of the other {len(frames) - 1} messages",
        finding.wire,
    )
    write_line()
    # With no generator accepted there is no keystream for the magic's
    # bytes, so they are compared as they are.
    held_out = "the 48 bits of the first tar header's magic, bytes 257 to 262"
    if not finding.disk.lfsr_accepted and finding.disk.lcg_modulus is None:
        held_out += (
            "; no generator was accepted, so the image bytes are compared as they are"
        )
    _show("Disk: the last 1024 bytes of disk-control.img", held_out, finding.disk)
    write_line()
    write_line(_CLOSING)
