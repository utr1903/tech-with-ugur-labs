"""The key store of the lecture: pads, scenario, used offset, draw, sent records.

The sender writes pads as raw binary files and everything else as JSON
with bytes as hex strings; the receiver and the checks read them. Eve
never sees this folder.
"""

from __future__ import annotations

from pathlib import Path

from app.errors import KeyStoreError
from app.keys.jsonfile import int_field, read_json, write_json, write_json_atomic
from app.keys.scenario import Scenario
from app.keys.sent import Refusal, Sent, has_sent, load_sent, save_sent
from app.logging_setup import Logger

__all__ = [
    "Refusal",
    "Sent",
    "has_sent",
    "load_draw",
    "load_pad",
    "load_scenario",
    "load_sent",
    "load_used",
    "save_draw",
    "save_pad",
    "save_scenario",
    "save_sent",
    "save_used",
]

_SCENARIO_FILE = "scenario.json"
_USED_FILE = "used.json"
_DRAW_FILE = "draw.json"


def save_pad(name: str, pad: bytes, directory: Path, *, log: Logger) -> None:
    """Writes one pad as a raw binary file."""
    path = directory / f"pad-{name}.bin"
    try:
        log.info("Saving pad...", path=str(path), size=len(pad))
        directory.mkdir(parents=True, exist_ok=True)
        path.write_bytes(pad)
    except Exception:
        log.exception("Saving pad failed.", path=str(path))
        raise
    else:
        log.info("Saving pad succeeded.", path=str(path))


def load_pad(name: str, directory: Path, *, log: Logger) -> bytes:
    """Reads one pad back, naming `make keys` if it is missing."""
    path = directory / f"pad-{name}.bin"
    try:
        log.info("Loading pad...", path=str(path))
        pad = path.read_bytes()
    # A missing pad means `make keys` has not run on this volume yet.
    except FileNotFoundError as err:
        log.exception("Loading pad failed.", path=str(path))
        raise KeyStoreError(f"{path.name} not found, run `make keys` first") from err
    except Exception:
        log.exception("Loading pad failed.", path=str(path))
        raise
    else:
        log.info("Loading pad succeeded.", path=str(path), size=len(pad))
        return pad


def save_scenario(scenario: Scenario, directory: Path, *, log: Logger) -> None:
    """Writes the scenario's public choices to `scenario.json`."""
    path = directory / _SCENARIO_FILE
    try:
        log.info("Saving scenario...", path=str(path))
        write_json(
            path, {"seed": scenario.seed, "repeat_length": scenario.repeat_length}
        )
    except Exception:
        log.exception("Saving scenario failed.", path=str(path))
        raise
    else:
        log.info("Saving scenario succeeded.", path=str(path))


def load_scenario(directory: Path, *, log: Logger) -> Scenario:
    """Reads and validates `scenario.json`."""
    path = directory / _SCENARIO_FILE
    try:
        log.info("Loading scenario...", path=str(path))
        payload = read_json(path, "keys")
        scenario = Scenario(
            seed=int_field(payload, "seed", path.name, "keys"),
            repeat_length=int_field(payload, "repeat_length", path.name, "keys"),
        )
    except Exception:
        log.exception("Loading scenario failed.", path=str(path))
        raise
    else:
        log.info("Loading scenario succeeded.", path=str(path))
        return scenario


def load_used(directory: Path, *, log: Logger) -> int:
    """Returns how many bytes of the strict pad are spent; 0 if never written."""
    path = directory / _USED_FILE
    # No file yet means no byte has been used.
    if not path.is_file():
        return 0
    try:
        log.info("Loading used offset...", path=str(path))
        used = int_field(read_json(path, "keys"), "used", path.name, "keys")
    except Exception:
        log.exception("Loading used offset failed.", path=str(path))
        raise
    else:
        log.info("Loading used offset succeeded.", path=str(path), used=used)
        return used


def save_used(used: int, directory: Path, *, log: Logger) -> None:
    """Persists the spent offset so a rerun can never reuse a pad byte."""
    path = directory / _USED_FILE
    try:
        log.info("Saving used offset...", path=str(path), used=used)
        # Atomic, because this offset is the only guard against reusing a
        # pad byte: a half-written file would lose it.
        write_json_atomic(path, {"used": used})
    except Exception:
        log.exception("Saving used offset failed.", path=str(path), used=used)
        raise
    else:
        log.info("Saving used offset succeeded.", path=str(path))


def load_draw(directory: Path, *, log: Logger) -> int:
    """Returns which drawing of the pads this is, counting from 1; 0 if none."""
    path = directory / _DRAW_FILE
    # No file yet means the pads were never drawn here.
    if not path.is_file():
        return 0
    try:
        log.info("Loading draw...", path=str(path))
        draw = int_field(read_json(path, "keys"), "draw", path.name, "keys")
    except Exception:
        log.exception("Loading draw failed.", path=str(path))
        raise
    else:
        log.info("Loading draw succeeded.", path=str(path), draw=draw)
        return draw


def save_draw(draw: int, directory: Path, *, log: Logger) -> None:
    """Persists the drawing number, so a seal can tell its pad was used."""
    path = directory / _DRAW_FILE
    try:
        log.info("Saving draw...", path=str(path), draw=draw)
        # Atomic for the same reason as the used offset: it guards a pad.
        write_json_atomic(path, {"draw": draw})
    except Exception:
        log.exception("Saving draw failed.", path=str(path), draw=draw)
        raise
    else:
        log.info("Saving draw succeeded.", path=str(path))
