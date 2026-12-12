"""The one place the lab writes text meant for the reader's eyes.

Used by every step of the lecture to show what happened.
"""

from __future__ import annotations

import sys


def write_line(text: str = "") -> None:
    """Writes one line of reader-facing text to stdout."""
    # Everything machine-readable goes through the logger; this is the
    # single sanctioned human-facing writer, so no `print` is needed.
    sys.stdout.write(f"{text}\n")
