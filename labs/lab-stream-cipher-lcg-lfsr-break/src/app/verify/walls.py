"""`make isolation`: one wall of the cast table, and the table of all of them.

The isolation audit checks every wall between Eve and the truth (no
keys, no plaintext, no seed, no network) and ends each in a `Wall`:
whether it holds and why, in a few words. Nothing about a key is ever
in a detail, only what Compose lets each role mount.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.output import write_line


@dataclass(frozen=True)
class Wall:
    """One wall of the audit: its name, whether it holds and why."""

    name: str
    passed: bool
    detail: str


def _verdict(wall: Wall) -> str:
    """Names the outcome of one wall."""
    return "PASS" if wall.passed else "FAIL"


def write_walls(walls: Sequence[Wall]) -> int:
    """Writes one PASS/FAIL line per wall and a summary; returns the failures."""
    # One line per wall, so the reader can scan down the left edge for FAIL.
    for wall in walls:
        write_line(f"{_verdict(wall)}  {wall.name}  {wall.detail}")
    # The summary counts both ways: how many held, out of how many.
    passed = sum(wall.passed for wall in walls)
    write_line(f"{passed} of {len(walls)} checks passed")
    return len(walls) - passed
