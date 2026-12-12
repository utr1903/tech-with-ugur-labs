"""The network of steps 1, 2, 3 and 5: frames on a TCP byte stream.

TCP delivers a stream of bytes with no message boundaries, so every
message is sent as a 4-byte big-endian length followed by that many
bytes. This is the lecture's channel layer.
"""

from __future__ import annotations

import socket
from typing import BinaryIO

from app.errors import FrameError

# Largest payload a frame may carry (1 MiB). A length field is read
# from an untrusted peer, so without a cap one bad header could make
# the reader wait for gigabytes.
MAX_FRAME = 1 << 20

_LENGTH_BYTES = 4


def write_frame(stream: BinaryIO, payload: bytes) -> None:
    """Writes one frame: the payload's length, then the payload."""
    # Refuse here what the reader would refuse, so the fault is local.
    if len(payload) > MAX_FRAME:
        raise FrameError(f"frame of {len(payload)} bytes exceeds {MAX_FRAME}")
    # length = len(payload), as 4 bytes, most significant byte first
    stream.write(len(payload).to_bytes(_LENGTH_BYTES, "big"))
    stream.write(payload)
    # Buffered sockets would otherwise hold the frame back.
    stream.flush()


def read_frame(stream: BinaryIO) -> bytes | None:
    """Reads one frame; returns None when the stream ended between frames."""
    header = stream.read(_LENGTH_BYTES)
    # An end right before a length is how a peer says "no more frames".
    if len(header) == 0:
        return None
    # An end inside the length means the peer died mid-frame.
    if len(header) < _LENGTH_BYTES:
        raise FrameError("stream ended inside a frame length")
    length = int.from_bytes(header, "big")
    # Check the cap before reading so a hostile length costs nothing.
    if length > MAX_FRAME:
        raise FrameError(f"frame length {length} exceeds {MAX_FRAME}")
    payload = stream.read(length)
    # read() returns fewer bytes only at the end of the stream.
    if len(payload) < length:
        raise FrameError(f"frame promised {length} bytes, got {len(payload)}")
    return payload


def read_required(stream: BinaryIO, what: str) -> bytes:
    """Reads one frame, treating a clean end as the error it is here."""
    # Some frames (hello, receipt) must exist; their absence is a fault.
    payload = read_frame(stream)
    if payload is None:
        raise FrameError(f"the stream ended before the {what} frame")
    return payload


def open_streams(connection: socket.socket) -> tuple[BinaryIO, BinaryIO]:
    """Returns buffered (reader, writer) views of a socket."""
    # Two buffered views, so reading and writing never share a buffer.
    return connection.makefile("rb"), connection.makefile("wb")
