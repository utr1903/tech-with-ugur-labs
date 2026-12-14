"""Steps 4 and 6 of the lecture: what each disk target seals, and when it may.

`seal` and `open` share this plan so they cannot disagree about which
images a target writes and which families seal them. The seal record
lives here too: a keystream is used once, so a second seal under the
same draw of the keys is refused.
"""

from __future__ import annotations

from app.attacks import disk_solve
from app.keys.jsonfile import int_field, read_json, write_json_atomic
from app.keys.store import load_draw
from app.logging_setup import Logger
from app.settings import Settings

# The two things a reader can seal: the disk of step 4 (one image per
# generator family the disk break solves) and the control's image of step 6.
TARGETS = {"disk": disk_solve.FAMILIES, "control": ("control",)}

# What each image is sealed under, in words for the reader.
FAMILIES = {
    "lcg": "LCG with a secret modulus",
    "lfsr": "LFSR",
    "control": "hash-counter",
}

# The record of which draw of the keys sealed each target. It sits in the
# disk volume, which eve mounts read-only, so it holds target names and
# draw counters and NOTHING derived from a key: a counter is public.
_RECORD = "sealed.json"


def _read_record(target: str, settings: Settings, log: Logger) -> dict[str, int]:
    """Reads the seal record for `target`; no file means nothing was sealed yet."""
    path = settings.disk_dir / _RECORD
    if not path.is_file():
        return {}
    try:
        log.info("Reading seal record...", path=str(path))
        # A damaged file names the step of the target being sealed or
        # opened; a damaged entry names the step that wrote that entry
        # (each target is sealed by the `make` step of the same name).
        payload = read_json(path, target)
        record = {
            t: int_field(payload, t, path.name, t if t in TARGETS else target)
            for t in payload
        }
    except Exception:
        log.exception("Reading seal record failed.", path=str(path))
        raise
    else:
        log.info("Reading seal record succeeded.", path=str(path))
        return record


def sealed_draw(target: str, settings: Settings, *, log: Logger) -> int | None:
    """Returns the draw of keys that sealed `target`, or None if it never was."""
    return _read_record(target, settings, log).get(target)


def already_sealed(target: str, settings: Settings, *, log: Logger) -> bool:
    """Says whether `target` was already sealed under the current draw of keys."""
    record = _read_record(target, settings, log)
    # `make keys` draws new keys and a new number; only a match refuses.
    return record.get(target) == load_draw(settings.keys_dir, log=log)


def record_sealed(target: str, settings: Settings, *, log: Logger) -> None:
    """Notes that `target` has used the current draw of keys."""
    path = settings.disk_dir / _RECORD
    draw = load_draw(settings.keys_dir, log=log)
    # The other target's entry stays as it is.
    record = {**_read_record(target, settings, log), target: draw}
    try:
        log.info("Writing seal record...", path=str(path), draw=draw)
        write_json_atomic(path, dict(record))
    except Exception:
        log.exception("Writing seal record failed.", path=str(path), draw=draw)
        raise
    else:
        log.info("Writing seal record succeeded.", path=str(path))
