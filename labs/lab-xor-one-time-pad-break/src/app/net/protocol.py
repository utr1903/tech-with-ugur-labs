"""The network of steps 1 and 3: what alice, the wire and bob say.

A session is one hello frame naming the session, one frame per message
(a pad offset, then the ciphertext bytes), a half-close from the
sender, and one receipt frame back. The session name is public; the pad
never travels.
"""

from __future__ import annotations

import json

from app.errors import FrameError
from app.keys.messages import SESSIONS

# Re-exported so the sender and the relay find every protocol constant
# here; the value itself belongs to the accept loop that enforces it.
from app.net.listener import SESSION_TIMEOUT as SESSION_TIMEOUT

# Bytes of the offset in front of each ciphertext. Four bytes address
# 4 GiB of pad, far more than any pad the lab draws.
OFFSET_BYTES = 4

# The offset travels in clear, and that is safe: it says WHERE in the
# pad the key bytes start, not WHAT they are. Without the pad an offset
# is just a number; historical one-time pad systems sent the page and
# line number of the pad sheet in clear for the same reason.
_MAX_OFFSET = 2 ** (8 * OFFSET_BYTES) - 1


def _json_object(payload: bytes, what: str) -> dict[str, object]:
    """Decodes a frame payload as a JSON object, or raises FrameError."""
    try:
        decoded = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as err:
        raise FrameError(f"the {what} frame is not valid JSON") from err
    if not isinstance(decoded, dict):
        raise FrameError(f"the {what} frame must be a JSON object")
    return decoded


def encode_hello(session: str) -> bytes:
    """Builds the hello frame that opens a session."""
    return json.dumps({"session": session}).encode("utf-8")


def parse_hello(payload: bytes) -> str:
    """Returns the session a hello frame names, or raises FrameError."""
    session = _json_object(payload, "hello").get("session")
    # Only the lab's wire sessions are defined, so anything else is
    # refused before it can name a file or a pad.
    if not isinstance(session, str) or session not in SESSIONS:
        raise FrameError("the hello frame names no known session")
    return session


def encode_message(offset: int, ciphertext: bytes) -> bytes:
    """Builds one message frame: the offset, big-endian, then the ciphertext."""
    # An offset that does not fit in four bytes cannot be framed, and an
    # empty ciphertext carries nothing worth a frame.
    if not 0 <= offset <= _MAX_OFFSET:
        raise FrameError(f"the offset {offset} does not fit in {OFFSET_BYTES} bytes")
    if not ciphertext:
        raise FrameError("a message frame must carry at least one byte")
    return offset.to_bytes(OFFSET_BYTES, "big") + ciphertext


def parse_message(payload: bytes) -> tuple[int, bytes]:
    """Returns (offset, ciphertext) from a message frame, or raises FrameError."""
    # Four bytes of offset and at least one byte of ciphertext; any byte
    # value is allowed after that, NUL and newline included.
    if len(payload) <= OFFSET_BYTES:
        raise FrameError(
            f"a message frame needs {OFFSET_BYTES} bytes of offset and a ciphertext"
        )
    return int.from_bytes(payload[:OFFSET_BYTES], "big"), payload[OFFSET_BYTES:]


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
