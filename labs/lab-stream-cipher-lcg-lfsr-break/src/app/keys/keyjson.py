"""Before step 1 of the lecture: a generator key as the JSON object stored for it.

The `family` field says which key type a file holds. Integers are JSON
integers (Python reads and writes 127-bit values exactly); the control's
secret is hex text.
"""

from __future__ import annotations

from app.errors import CipherError, KeyStoreError
from app.generators.hashctr import HashKey
from app.generators.lcg import LcgKey
from app.generators.lfsr import LfsrKey
from app.keys.jsonfile import int_field
from app.keystream.generator import GeneratorKey


def key_to_payload(key: GeneratorKey) -> dict[str, object]:
    """Returns the JSON object that stores `key`."""
    if isinstance(key, LcgKey):
        return {
            "family": "lcg",
            "multiplier": key.multiplier,
            "increment": key.increment,
            "modulus": key.modulus,
            "start": key.start,
        }
    if isinstance(key, LfsrKey):
        return {
            "family": "lfsr",
            "length": key.length,
            "polynomial": key.polynomial,
            "state": key.state,
        }
    return {"family": "control", "secret": key.secret.hex()}


def _hash_key(payload: dict[str, object], file: str) -> HashKey:
    """Builds the control key from its hex `secret`."""
    secret = payload.get("secret")
    if not isinstance(secret, str):
        raise KeyStoreError(f"{file}: `secret` must be hex text; run `make keys` again")
    try:
        return HashKey(bytes.fromhex(secret))
    except ValueError as err:
        raise KeyStoreError(
            f"{file}: `secret` is not valid hex; run `make keys` again"
        ) from err


def _build(payload: dict[str, object], file: str) -> GeneratorKey:
    """Builds the key named by the payload's `family`."""

    def number(name: str) -> int:
        """Reads one integer field of this file."""
        return int_field(payload, name, file, "keys")

    family = payload.get("family")
    if family == "lcg":
        return LcgKey(
            number("multiplier"),
            number("increment"),
            number("modulus"),
            number("start"),
        )
    if family == "lfsr":
        return LfsrKey(number("length"), number("polynomial"), number("state"))
    if family == "control":
        return _hash_key(payload, file)
    raise KeyStoreError(f"{file}: unknown key family; run `make keys` again")


def key_from_payload(payload: dict[str, object], file: str) -> GeneratorKey:
    """Builds the key stored in `payload`, or raises KeyStoreError."""
    try:
        return _build(payload, file)
    # The key types refuse impossible numbers; to the reader a hand-edited
    # file is a store problem with one remedy.
    except CipherError:
        # The key types quote the offending number in their message; a
        # key number must never reach the console or the log, so the
        # chain carries only a neutral cause.
        raise KeyStoreError(
            f"{file} is not a valid key; run `make keys` again"
        ) from CipherError("a number of the key is out of range")
