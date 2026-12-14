"""Checks for the public message header."""

from __future__ import annotations

from app.net.format import HEADER, build_message


def test_the_header_is_sixty_four_ascii_bytes_ending_in_a_blank_line() -> None:
    # Property: the length the attacks were sized for, plain ASCII text.
    assert len(HEADER) == 64
    assert HEADER.isascii()
    assert HEADER.endswith(b"\n\n")


def test_a_message_is_the_header_then_the_body() -> None:
    # Property: building a message only puts the public header in front.
    assert build_message(b"hello") == HEADER + b"hello"
