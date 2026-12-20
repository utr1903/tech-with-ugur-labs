"""Where the lab finds its folders.

Every location comes from an environment variable so the same code runs
on the host and in the container; the default matches the path inside
the image. Every step of the lecture reads its paths from here.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Every configurable location, read once at start-up."""

    output_dir: Path


def load_settings() -> Settings:
    """Builds `Settings` from the environment, falling back to defaults."""
    # One lookup keeps the default next to its variable name.
    return Settings(output_dir=Path(os.environ.get("OUTPUT_DIR", "/app/output")))
