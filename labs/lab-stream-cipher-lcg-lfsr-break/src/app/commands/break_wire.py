"""Steps 1 to 3 of the lecture: what every wire break reads, shows and leaves.

Eve's only input is the capture, as anyone tapping the wire sees it,
plus the public header every message starts with. Each break starts
from the keystream under the first header and ends the same way:
the key size next to the known bytes, every message read with the
rebuilt generator, and the keystream bytes alice will use next.
"""

from __future__ import annotations

from app.attacks.findings import write_finding
from app.attacks.findings_codec import encode
from app.attacks.known import check_offsets, header_keystream
from app.attacks.wire_break import WireFinding
from app.commands.render import as_text, labelled, preview
from app.logging_setup import Logger
from app.net.capture import Captured, read_capture
from app.net.format import HEADER
from app.output import write_line
from app.settings import Settings

# Keystream bytes per printed line: 32 hex digits, readable side by side.
_HEX_LINE_BYTES = 16


def hex_lines(data: bytes) -> None:
    """Writes `data` as hex, a fixed number of bytes per indented line."""
    for i in range(0, len(data), _HEX_LINE_BYTES):
        write_line("    " + data[i : i + _HEX_LINE_BYTES].hex())


def first_known(settings: Settings, session: str) -> tuple[tuple[Captured, ...], bytes]:
    """Reads the capture and returns its frames and the keystream under the header."""
    # No capture means the send step never ran; the error names it.
    frames = read_capture(settings.capture_dir, session)
    # Refuse an absurd offset before any generator is stepped to it.
    check_offsets(frames)
    return frames, header_keystream(frames[0], HEADER)


def show_known(session: str, frame: Captured, z: bytes) -> None:
    """Writes the known header, where it sits and the keystream it gives."""
    write_line(
        f"Known plaintext: the public header of the first captured {session} message"
    )
    # \n makes the line breaks of the header visible on one line.
    labelled("header", HEADER.decode("ascii").replace("\n", "\\n"))
    labelled("offset", f"keystream byte {frame.offset} (sent in clear in the frame)")
    write_line(f"  keystream z = c XOR m under the header, {len(z)} bytes:")
    hex_lines(z)


def finish(
    target: str, finding: WireFinding, key_line: str, settings: Settings, log: Logger
) -> None:
    """Saves the finding, then shows the key size, the messages and the prediction."""
    # Leave the finding first, so it exists even if the output is cut short.
    write_finding(target, encode(target, finding), settings.findings_dir, log=log)
    write_line(
        f"{key_line}; known plaintext used: {finding.known_bytes} bytes of one header"
    )
    if finding.key is None:
        write_line("No generator was accepted: no message read, no keystream predicted")
        return
    # Counted by decrypting, so a wrong key would show a smaller number.
    others = len(finding.messages) - 1
    write_line(
        f"The rebuilt generator reproduces the header of {finding.headers_reproduced} "
        f"of {others} other messages"
    )
    # The bodies, the part after the header that Eve did not know.
    for i, message in enumerate(finding.messages, start=1):
        labelled(f"message {i}", preview(as_text(message[len(HEADER) :])))
    write_line(
        f"Predicted keystream: the {len(finding.predicted)} bytes after the capture, "
        f"from byte {finding.predicted_offset}, which alice has not used yet"
    )
    hex_lines(finding.predicted)
