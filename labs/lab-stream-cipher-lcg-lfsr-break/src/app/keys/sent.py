"""Steps 1 to 3 and 6 of the lecture: the record of what alice sent.

Bob and the checks compare what arrives with this record. It holds the
plaintexts, so it lives in the key store and eve never sees it.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.errors import KeyStoreError
from app.keys.jsonfile import read_json, write_json
from app.logging_setup import Logger


@dataclass(frozen=True)
class Sent:
    """What alice transmitted in one session: messages and keystream offsets."""

    session: str
    messages: tuple[bytes, ...]
    offsets: tuple[int, ...]


def _path(session: str, directory: Path) -> Path:
    """Names the record file of one session."""
    return directory / f"sent-{session}.json"


def _hex_list(payload: dict[str, object], file: str, step: str) -> tuple[bytes, ...]:
    """Decodes the `messages` list of hex strings."""
    value = payload.get("messages")
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise KeyStoreError(
            f"{file}: `messages` must be a list of hex text; run `make {step}` again"
        )
    try:
        return tuple(bytes.fromhex(v) for v in value)
    except ValueError as err:
        raise KeyStoreError(
            f"{file}: `messages` holds invalid hex; run `make {step}` again"
        ) from err


def _parse(payload: dict[str, object], session: str, file: str) -> Sent:
    """Validates a sent-record payload and builds the `Sent`."""
    offsets = payload.get("offsets")
    # The file must describe the session it is named after.
    if payload.get("session") != session or not isinstance(offsets, list):
        raise KeyStoreError(
            f"{file} does not hold {session} messages; run `make {session}` again"
        )
    if not all(isinstance(o, int) and not isinstance(o, bool) for o in offsets):
        raise KeyStoreError(
            f"{file}: `offsets` must be integers; run `make {session}` again"
        )
    return Sent(session, _hex_list(payload, file, session), tuple(offsets))


def save_sent(sent: Sent, directory: Path, *, log: Logger) -> None:
    """Writes what the sender transmitted in `sent.session`."""
    path = _path(sent.session, directory)
    try:
        log.info("Saving sent messages...", path=str(path), messages=len(sent.messages))
        write_json(
            path,
            {
                "session": sent.session,
                "messages": [m.hex() for m in sent.messages],
                "offsets": list(sent.offsets),
            },
        )
    except Exception:
        log.exception("Saving sent messages failed.", path=str(path))
        raise
    else:
        log.info("Saving sent messages succeeded.", path=str(path))


def has_sent(session: str, directory: Path) -> bool:
    """Tells whether the sender has recorded a session."""
    return _path(session, directory).is_file()


def load_sent(session: str, directory: Path, *, log: Logger) -> Sent:
    """Reads and validates `sent-<session>.json`."""
    path = _path(session, directory)
    try:
        log.info("Loading sent messages...", path=str(path))
        sent = _parse(read_json(path, session), session, path.name)
    except Exception:
        log.exception("Loading sent messages failed.", path=str(path))
        raise
    else:
        log.info("Loading sent messages succeeded.", path=str(path))
        return sent
