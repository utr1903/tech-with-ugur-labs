"""Scenes for the verifier's tests: true keys, real ciphertext, real breaks.

Test support, kept on the test side (it holds no tests of its own).
Each scene encrypts with a known key exactly as alice or the vault does,
runs Eve's own break on the result and returns the truth the verifier
would load next to the finding the break left. It also builds the other
keys that give the same keystream when g > 1, which the checks of the
multiplier rows need.
"""

from __future__ import annotations

import dataclasses
import random
from pathlib import Path

from app.attacks.control_trace import ControlFinding, disk_trace, wire_trace
from app.attacks.disk_break import DiskFinding, break_image
from app.attacks.findings import read_finding
from app.attacks.findings_codec import decode
from app.attacks.wire_break import WireFinding
from app.commands.break_command import ATTACKS
from app.generators.hashctr import HashKey
from app.generators.lcg import LcgKey, lcg_next
from app.generators.lfsr import LfsrKey
from app.keys.sent import Sent
from app.logging_setup import Logger
from app.net.capture import append_capture, start_capture
from app.net.encrypt import encrypt_session
from app.net.format import HEADER
from app.settings import load_settings
from app.vault.archive import pack_folder
from app.vault.images import file_digests
from app.vault.sectors import apply_keystream
from app.verify.truth import ControlTruth, DiskTruth, WireTruth


def equivalent_lcg(key: LcgKey, multiplier: int) -> LcgKey:
    """The key with `multiplier` whose first state after rho_0 is the same."""
    # beta' = rho_1 - alpha' * rho_0 mod mu keeps rho_1, and with it every
    # later state when alpha' = alpha mod mu/g.
    rho_1 = lcg_next(key, key.start)
    increment = (rho_1 - multiplier * key.start) % key.modulus
    return LcgKey(multiplier % key.modulus, increment, key.modulus, key.start)


def messages(label: str) -> tuple[bytes, ...]:
    """Eight messages that start with the public header, bodies of varying length."""
    rng = random.Random(label)
    return tuple(HEADER + rng.randbytes(rng.randint(120, 240)) for _ in range(8))


def wire_scene(
    tmp: Path, session: str, key: LcgKey | LfsrKey, log: Logger, *, start: int = 0
) -> tuple[WireTruth, WireFinding]:
    """Sends eight messages from keystream byte `start` and runs Eve's break."""
    sent = messages(f"{session}:{start}")
    out = encrypt_session(key, start, sent)
    settings = dataclasses.replace(
        load_settings(), capture_dir=tmp / "capture", findings_dir=tmp / "findings"
    )
    # The capture file as the wire writes it, then the break that reads it.
    start_capture(settings.capture_dir, session)
    for frame in out.frames:
        append_capture(settings.capture_dir, session, frame)
    ATTACKS[session](settings, log)
    found = decode(session, read_finding(session, settings.findings_dir, log=log))
    assert isinstance(found, WireFinding)
    offsets = tuple(frame.offset for frame in out.frames)
    return WireTruth(key, out.used, Sent(session, sent, offsets)), found


def disk_scene(
    lcg: LcgKey, lfsr: LfsrKey, sample_folder: Path, log: Logger
) -> tuple[DiskTruth, DiskFinding]:
    """Seals the sample folder under both keys and reads both images back."""
    archive = pack_folder(sample_folder, log=log)
    found = DiskFinding(
        break_image(apply_keystream(archive, lcg), "lcg").finding,
        break_image(apply_keystream(archive, lfsr), "lfsr").finding,
    )
    names = tuple(sorted(file_digests(sample_folder)))
    return DiskTruth(lcg, lfsr, archive, names), found


def control_scene(
    sample_folder: Path, log: Logger
) -> tuple[ControlTruth, ControlFinding]:
    """Both solvers on a hash-counter session and image, as the break runs them."""
    rng = random.Random("control-scene")
    wire_key, disk_key = HashKey(rng.randbytes(32)), HashKey(rng.randbytes(32))
    frames = encrypt_session(wire_key, 0, messages("control")).frames
    archive = pack_folder(sample_folder, log=log)
    image = apply_keystream(archive, disk_key)
    found = ControlFinding(wire_trace(frames), disk_trace(image))
    offsets = tuple(frame.offset for frame in frames)
    return ControlTruth(wire_key, disk_key, offsets, len(archive)), found
