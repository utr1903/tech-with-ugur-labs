"""Shared formatting for the "what you should see" output of every step.

Every step prints short, aligned, plain text; the helpers here keep that
shape the same everywhere: headings and labelled lines.
"""

from __future__ import annotations

import argparse

from app.output import write_line

# What `add_subparsers` returns: each command module adds its parser here.
type Subparsers = argparse._SubParsersAction[argparse.ArgumentParser]

# Width of the label column on labelled lines, unless a step needs more.
LABEL_WIDTH = 12


def labelled(label: str, value: str, *, width: int = LABEL_WIDTH) -> None:
    """Writes `value` indented under a left-aligned `label` of `width`."""
    write_line(f"  {label:<{width}}{value}")


def heading(text: str) -> None:
    """Writes `text` underlined, to start a section of a step's output."""
    write_line(text)
    write_line("-" * len(text))
