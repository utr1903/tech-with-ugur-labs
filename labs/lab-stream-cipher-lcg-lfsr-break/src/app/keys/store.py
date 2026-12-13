"""The key store of the lecture: keys, scenario, used offsets, draw, sent records.

The sender writes keys and everything else as JSON; the receiver, the
vault and the checks read them. Eve never sees this folder.
"""

from __future__ import annotations

from pathlib import Path

from app.errors import KeyStoreError
from app.keys.jsonfile import int_field, read_json, write_json, write_json_atomic
from app.keys.keyjson import key_from_payload, key_to_payload
from app.keys.scenario import Scenario
from app.keys.sent import Sent, has_sent, load_sent, save_sent
from app.keystream.generator import GeneratorKey
from app.logging_setup import Logger
from app.tuning import LFSR_LENGTHS

__all__ = [
    "Sent",
    "has_sent",
    "load_draw",
    "load_key",
    "load_scenario",
    "load_sent",
    "load_used",
    "save_draw",
    "save_key",
    "save_scenario",
    "save_sent",
    "save_used",
    "wire_key_name",
]

_SCENARIO_FILE = "scenario.json"
_USED_FILE = "used.json"
_DRAW_FILE = "draw.json"


def wire_key_name(session: str) -> str:
    """Names the key a wire session uses."""
    return f"{session}-wire"


def save_key(name: str, key: GeneratorKey, directory: Path, *, log: Logger) -> None:
    """Writes one key as `key-<name>.json`, atomically."""
    path = directory / f"key-{name}.json"
    try:
        # Only the name and the family are logged, never a number of the key.
        log.info("Saving key...", path=str(path))
        write_json_atomic(path, key_to_payload(key))
    except Exception:
        log.exception("Saving key failed.", path=str(path))
        raise
    else:
        log.info("Saving key succeeded.", path=str(path))


def load_key(name: str, directory: Path, *, log: Logger) -> GeneratorKey:
    """Reads one key back, naming `make keys` if it is missing or edited."""
    path = directory / f"key-{name}.json"
    try:
        log.info("Loading key...", path=str(path))
        key = key_from_payload(read_json(path, "keys"), path.name)
    except Exception:
        log.exception("Loading key failed.", path=str(path))
        raise
    else:
        log.info("Loading key succeeded.", path=str(path))
        return key


def save_scenario(scenario: Scenario, directory: Path, *, log: Logger) -> None:
    """Writes the scenario's public choices to `scenario.json`."""
    path = directory / _SCENARIO_FILE
    try:
        log.info("Saving scenario...", path=str(path))
        write_json(path, {"seed": scenario.seed, "lfsr_length": scenario.lfsr_length})
    except Exception:
        log.exception("Saving scenario failed.", path=str(path))
        raise
    else:
        log.info("Saving scenario succeeded.", path=str(path))


def _check_length(scenario: Scenario, file: str) -> None:
    """Refuses a length the lab never draws: it is not a scenario it can run."""
    if scenario.lfsr_length not in LFSR_LENGTHS:
        raise KeyStoreError(
            f"{file}: the LFSR length {scenario.lfsr_length} is not one of "
            f"{LFSR_LENGTHS}; run `make keys` again"
        )


def load_scenario(directory: Path, *, log: Logger) -> Scenario:
    """Reads and validates `scenario.json`."""
    path = directory / _SCENARIO_FILE
    try:
        log.info("Loading scenario...", path=str(path))
        payload = read_json(path, "keys")
        scenario = Scenario(
            seed=int_field(payload, "seed", path.name, "keys"),
            lfsr_length=int_field(payload, "lfsr_length", path.name, "keys"),
        )
        _check_length(scenario, path.name)
    except Exception:
        log.exception("Loading scenario failed.", path=str(path))
        raise
    else:
        log.info("Loading scenario succeeded.", path=str(path))
        return scenario


def _read_used(path: Path) -> dict[str, int]:
    """Reads every key's used offset; empty if nothing was ever saved."""
    # No file yet means no byte of any keystream has been used.
    if not path.is_file():
        return {}
    payload = read_json(path, "keys")
    offsets = {name: int_field(payload, name, path.name, "keys") for name in payload}
    # An offset counts spent bytes, so it cannot be negative.
    if any(used < 0 for used in offsets.values()):
        raise KeyStoreError(f"{path.name} holds a negative offset; run `make keys`")
    return offsets


def load_used(name: str, directory: Path, *, log: Logger) -> int:
    """Returns how many keystream bytes key `name` has spent; 0 if never used."""
    path = directory / _USED_FILE
    try:
        log.info("Loading used offset...", path=str(path), key=name)
        used = _read_used(path).get(name, 0)
    except Exception:
        log.exception("Loading used offset failed.", path=str(path), key=name)
        raise
    else:
        log.info("Loading used offset succeeded.", path=str(path), used=used)
        return used


def save_used(name: str, used: int, directory: Path, *, log: Logger) -> None:
    """Persists the spent offset of key `name`; the other keys keep theirs."""
    path = directory / _USED_FILE
    try:
        log.info("Saving used offset...", path=str(path), key=name, used=used)
        offsets = _read_used(path)
        offsets[name] = used
        # Atomic: this offset is what makes a rerun continue where the
        # last session stopped; a half-written file would lose it.
        write_json_atomic(path, dict(offsets))
    except Exception:
        log.exception("Saving used offset failed.", path=str(path), key=name)
        raise
    else:
        log.info("Saving used offset succeeded.", path=str(path))


def load_draw(directory: Path, *, log: Logger) -> int:
    """Returns which drawing of the keys this is, counting from 1; 0 if none."""
    path = directory / _DRAW_FILE
    # No file yet means the keys were never drawn here.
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
    """Persists the drawing number, so a seal can tell its keys were used."""
    path = directory / _DRAW_FILE
    try:
        log.info("Saving draw...", path=str(path), draw=draw)
        # Atomic: the number guards against sealing twice under one key.
        write_json_atomic(path, {"draw": draw})
    except Exception:
        log.exception("Saving draw failed.", path=str(path), draw=draw)
        raise
    else:
        log.info("Saving draw succeeded.", path=str(path))
