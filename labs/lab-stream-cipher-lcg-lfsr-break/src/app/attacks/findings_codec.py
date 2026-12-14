"""What Eve found, turned into JSON values and back, one pair per kind.

Lecture: every break command leaves a finding; the checks read it back.
`findings.py` owns the files, this module the conversion. Bytes are
stored as hex strings, numbers as numbers, and a finding holds no
timings, so the same capture always gives the same file. Each kind of
finding has one encode/decode pair and the targets that store it.
"""

from __future__ import annotations

from typing import Any

from app.attacks.control_trace import ControlFinding, SolverTrace
from app.attacks.disk_break import DiskFinding, ImageFinding
from app.attacks.findings import Payload
from app.attacks.wire_break import WireFinding
from app.errors import AttackError, CipherError
from app.generators.lcg import LcgKey
from app.generators.lfsr import LfsrKey

# Every kind of finding; later breaks add theirs to the union.
type Finding = WireFinding | DiskFinding | ControlFinding

# The targets whose finding is a WireFinding: the three wire breaks.
_WIRE_TARGETS = ("lcg", "lcg-secret", "lfsr")


def _encode_key(key: LcgKey | LfsrKey | None) -> dict[str, Any] | None:
    """Turns a generator key into JSON values, naming its family."""
    if key is None:
        return None
    if isinstance(key, LcgKey):
        return {
            "family": "lcg",
            "increment": key.increment,
            "modulus": key.modulus,
            "multiplier": key.multiplier,
            "start": key.start,
        }
    return {
        "family": "lfsr",
        "length": key.length,
        "polynomial": key.polynomial,
        "state": key.state,
    }


def _decode_key(raw: dict[str, Any] | None) -> LcgKey | LfsrKey | None:
    """Rebuilds a key from `_encode_key`'s output."""
    if raw is None:
        return None
    if raw["family"] == "lcg":
        return LcgKey(
            int(raw["multiplier"]),
            int(raw["increment"]),
            int(raw["modulus"]),
            int(raw["start"]),
        )
    return LfsrKey(int(raw["length"]), int(raw["polynomial"]), int(raw["state"]))


def _encode_wire(f: WireFinding) -> Payload:
    """Turns a wire finding into JSON values."""
    return {
        "headers_reproduced": f.headers_reproduced,
        "key": _encode_key(f.key),
        "known_bytes": f.known_bytes,
        "messages": [m.hex() for m in f.messages],
        "multipliers": f.multipliers,
        "predicted": f.predicted.hex(),
        "predicted_offset": f.predicted_offset,
        "session": f.session,
    }


def _decode_wire(raw: Payload) -> WireFinding:
    """Rebuilds a wire finding from `_encode_wire`'s output."""
    return WireFinding(
        session=str(raw["session"]),
        key=_decode_key(raw["key"]),
        known_bytes=int(raw["known_bytes"]),
        multipliers=int(raw["multipliers"]),
        messages=tuple(bytes.fromhex(m) for m in raw["messages"]),
        headers_reproduced=int(raw["headers_reproduced"]),
        predicted_offset=int(raw["predicted_offset"]),
        predicted=bytes.fromhex(raw["predicted"]),
    )


def _encode_image(f: ImageFinding) -> Payload:
    """Turns the finding of one disk image into JSON values."""
    return {
        "archive_sha256": f.archive_sha256,
        "family": f.family,
        "files": list(f.files),
        "key": _encode_key(f.key),
        "magic_ok": f.magic_ok,
        "multipliers": f.multipliers,
    }


def _decode_image(raw: Payload) -> ImageFinding:
    """Rebuilds the finding of one disk image from `_encode_image`'s output."""
    return ImageFinding(
        family=str(raw["family"]),
        key=_decode_key(raw["key"]),
        multipliers=int(raw["multipliers"]),
        archive_sha256=str(raw["archive_sha256"]),
        files=tuple(str(name) for name in raw["files"]),
        magic_ok=bool(raw["magic_ok"]),
    )


def _encode_trace(t: SolverTrace) -> Payload:
    """Turns what the two solvers returned on one medium into JSON values."""
    return {
        "held_out_bits": t.held_out_bits,
        "held_out_matched": t.held_out_matched,
        "held_out_predicted": t.held_out_predicted.hex(),
        "known_bytes": t.known_bytes,
        "lcg_gcd": t.lcg_gcd,
        "lcg_modulus": t.lcg_modulus,
        "lfsr_accepted": t.lfsr_accepted,
        "lfsr_length": t.lfsr_length,
        "method": t.method,
    }


def _decode_trace(raw: Payload) -> SolverTrace:
    """Rebuilds a trace from `_encode_trace`'s output."""
    modulus = raw["lcg_modulus"]
    return SolverTrace(
        known_bytes=int(raw["known_bytes"]),
        lcg_gcd=int(raw["lcg_gcd"]),
        lcg_modulus=None if modulus is None else int(modulus),
        lfsr_length=int(raw["lfsr_length"]),
        lfsr_accepted=bool(raw["lfsr_accepted"]),
        held_out_bits=int(raw["held_out_bits"]),
        held_out_matched=int(raw["held_out_matched"]),
        method=str(raw["method"]),
        held_out_predicted=bytes.fromhex(raw["held_out_predicted"]),
    )


def encode(target: str, finding: Finding) -> Payload:
    """Turns a finding into JSON values, checking it is the target's kind."""
    # Each target stores one kind; a mismatch is a bug worth a plain line.
    if target in _WIRE_TARGETS and isinstance(finding, WireFinding):
        return _encode_wire(finding)
    # The disk finding holds one entry per image.
    if target == "disk" and isinstance(finding, DiskFinding):
        return {"lcg": _encode_image(finding.lcg), "lfsr": _encode_image(finding.lfsr)}
    if target == "control" and isinstance(finding, ControlFinding):
        return {
            "disk": _encode_trace(finding.disk),
            "wire": _encode_trace(finding.wire),
        }
    raise AttackError(f"a {type(finding).__name__} is not a {target} finding")


def decode(target: str, payload: Payload) -> Finding:
    """Rebuilds the finding of `target` from `encode`'s output."""
    try:
        if target in _WIRE_TARGETS:
            return _decode_wire(payload)
        if target == "disk":
            return DiskFinding(
                _decode_image(payload["lcg"]), _decode_image(payload["lfsr"])
            )
        if target == "control":
            return ControlFinding(
                _decode_trace(payload["wire"]), _decode_trace(payload["disk"])
            )
    # A missing field, a wrong type, a bad hex digit or numbers that are
    # no key: the file was not written by this break, so it is run again.
    except (KeyError, TypeError, ValueError, CipherError) as err:
        raise AttackError(
            f"the {target} finding is damaged, run `make break-{target}` again"
        ) from err
    raise AttackError(f"no {target} finding can be read yet")
