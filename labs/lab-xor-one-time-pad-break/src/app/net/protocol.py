"""The network of steps 1, 2, 3 and 5: what alice, the wire and bob say.

A session is one hello frame naming the cipher, one frame per message
(upper-case letters), a half-close from the sender, and one receipt
frame back. The cipher name is public; the key never travels.
"""

from __future__ import annotations

import json

from app.errors import FrameError

# The four ciphers a session may carry. The algorithm is not secret,
# only the key is, so the relay may read the name.
CIPHERS = ("caesar", "substitution", "vigenere", "control")

# Seconds a peer may stay silent before its session is abandoned. It
# keeps one stalled or malicious connection from hanging a server that
# handles one session at a time.
SESSION_TIMEOUT = 10.0


def _json_object(payload: bytes, what: str) -> dict[str, object]:
    """Decodes a frame payload as a JSON object, or raises FrameError."""
    try:
        decoded = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as err:
        raise FrameError(f"the {what} frame is not valid JSON") from err
    if not isinstance(decoded, dict):
        raise FrameError(f"the {what} frame must be a JSON object")
    return decoded


def encode_hello(cipher: str) -> bytes:
    """Builds the hello frame that opens a session."""
    return json.dumps({"cipher": cipher}).encode("utf-8")


def parse_hello(payload: bytes) -> str:
    """Returns the cipher a hello frame names, or raises FrameError."""
    cipher = _json_object(payload, "hello").get("cipher")
    # Only the four lab ciphers are defined, so anything else is refused
    # before it can name a file or a decryption.
    if not isinstance(cipher, str) or cipher not in CIPHERS:
        raise FrameError("the hello frame names no known cipher")
    return cipher


def check_ciphertext(payload: bytes) -> str:
    """Returns a message frame as letters, or raises FrameError."""
    # A message is a non-empty run of the letters A-Z, nothing else.
    if not payload or not all(ord("A") <= byte <= ord("Z") for byte in payload):
        raise FrameError("a message frame must hold only the letters A-Z")
    return payload.decode("ascii")


def encode_receipt(received: int, matched: int) -> bytes:
    """Builds the receipt frame the receiver answers with."""
    return json.dumps({"received": received, "matched": matched}).encode("utf-8")


def _count(value: object) -> int:
    """Returns `value` if it is an integer count, else raises FrameError."""
    # bool is an int subclass in Python, but is not a count.
    if not isinstance(value, int) or isinstance(value, bool):
        raise FrameError("the receipt frame must hold two integer counts")
    return value


def parse_receipt(payload: bytes) -> tuple[int, int]:
    """Returns (received, matched) from a receipt frame."""
    decoded = _json_object(payload, "receipt")
    return _count(decoded.get("received")), _count(decoded.get("matched"))
