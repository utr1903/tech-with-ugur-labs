"""Step 3 of the lecture, `make break-lfsr`.

Eve turns the header of the first captured message into keystream bits,
and Berlekamp-Massey finds the shortest register that produces them: its
length L and taps, without being told L. Running that register back to
the key's first bit gives the state, and with it every message.
"""

from __future__ import annotations

import textwrap
from collections.abc import Sequence

from app.arith.berlekamp_massey import Register, complexity_profile
from app.arith.bits import to_bits
from app.attacks.lfsr_solve import LfsrFit, fit_register, rewind_lfsr
from app.attacks.wire_break import nothing_found, read_with
from app.commands.break_wire import finish, first_known, show_known
from app.commands.render import LABEL_WIDTH, labelled, table
from app.logging_setup import Logger
from app.net.format import HEADER
from app.output import write_line
from app.settings import Settings
from app.tuning import BM_MARGIN_BITS

# Where the profile is read off besides 2L, 2L + 1 and the last bit.
_PROFILE_STOPS = (64, 128, 384)

# Width a long list of taps is wrapped to, so it stays readable.
_WRAP = 64


def _wrapped(label: str, text: str) -> None:
    """Writes `text` under `label`, continuing on aligned lines."""
    lines = textwrap.wrap(text, _WRAP)
    labelled(label, lines[0])
    for line in lines[1:]:
        write_line("  " + " " * LABEL_WIDTH + line)


def _polynomial(register: Register) -> str:
    """Writes T(X) = X^L + ... + 1 for the taps, highest power first."""
    powers = [j for j in range(register.length, -1, -1) if register.polynomial >> j & 1]
    names = {0: "1", 1: "X"}
    return " + ".join(names.get(j, f"X^{j}") for j in powers)


def _show_profile(bits: Sequence[int]) -> int:
    """Writes Lambda after a few prefixes of the bits and returns the final Lambda."""
    profile = complexity_profile(bits)
    final = profile[-1]
    # The profile is read after 64, 128 and 384 bits, after 2L and 2L + 1
    # (where it must have settled if the register is the right one), and
    # after the last bit; stops beyond the known bits are left out.
    stops = sorted(
        {*_PROFILE_STOPS, 2 * final, 2 * final + 1, len(bits)}
        & set(range(1, len(bits) + 1))
    )
    write_line("Linear complexity profile: the shortest register for the first n bits")
    table(("n", "Lambda"), [(str(n), str(profile[n - 1])) for n in stops])
    # The first n at which the profile reaches its final value.
    reached = profile.index(final) + 1
    if reached == len(bits):
        write_line(f"  the last bit raised it to {final}: it was still rising")
    else:
        write_line(
            f"  the shortest register that produces the first {reached} bits has "
            f"length {final}; the other {len(bits) - reached} bits did not lengthen it"
        )
    return final


def _show_fit(fit: LfsrFit) -> None:
    """Writes L, the taps as a list and as T(X), and the rule that accepted them."""
    register = fit.register
    labelled("L", str(register.length))
    # tau_j = 1 for these j in 1..L; tau_0 = 1 always.
    taps = [
        str(j) for j in range(1, register.length + 1) if register.polynomial >> j & 1
    ]
    _wrapped("taps", "j = " + ", ".join(taps))
    _wrapped("T(X)", _polynomial(register))
    labelled(
        "accepted",
        f"2L + {BM_MARGIN_BITS} = {2 * register.length + BM_MARGIN_BITS} <= "
        f"{fit.known_bits} known bits, and tau_L = 1",
    )


def show_refusal(fit: LfsrFit) -> None:
    """Writes how many bits were known and why the register found was refused.

    Shared with the disk break, so both refuse a register in the same words.
    """
    length = fit.register.length
    needed = 2 * length + BM_MARGIN_BITS
    write_line(
        f"Not accepted: the register found has length {length}, which needs "
        f"2L + {BM_MARGIN_BITS} = {needed} known bits; {fit.known_bits} were known"
    )
    # The other two reasons only matter when the bits were enough.
    if needed <= fit.known_bits:
        write_line("  its length is 0, or tau_L = 0, so it cannot be run backwards")


def break_lfsr_target(settings: Settings, log: Logger) -> None:
    """Step 3: the LFSR of secret length, taps and state."""
    session = "lfsr"
    frames, z = first_known(settings, session)
    show_known(session, frames[0], z)
    # Keystream bit i is bit i % 8 (from the top) of byte i // 8, so the
    # header's bits start at keystream bit 8 * offset.
    bits = to_bits(z)
    bit_offset = 8 * frames[0].offset
    write_line(f"Known keystream bits: {len(bits)}")
    _show_profile(bits)
    fit = fit_register(bits)
    if not fit.accepted:
        show_refusal(fit)
        found = nothing_found(frames, session=session, known_bytes=len(HEADER))
        finish(session, found, "key: none accepted", settings, log)
        return
    _show_fit(fit)
    # Run the register back bit_offset steps to sigma_0 .. sigma_{L-1}.
    key = rewind_lfsr(fit.register, bits, bit_offset)
    state = f"0x{key.state:0{(key.length + 3) // 4}x} = sigma_0 .. sigma_{{L-1}}"
    if bit_offset == 0:
        labelled(
            "state", f"{state}; no steps back: the header starts at keystream bit 0"
        )
    else:
        labelled(
            "state",
            f"{state}, found by stepping the register back {bit_offset} times "
            f"(8 x byte {frames[0].offset}) from the header's first bit",
        )
    finding = read_with(
        key,
        frames,
        HEADER,
        session=session,
        known_bytes=len(HEADER),
        multipliers=1,
    )
    finish(
        session,
        finding,
        f"key: 2L = {2 * key.length} bits (taps and state)",
        settings,
        log,
    )
