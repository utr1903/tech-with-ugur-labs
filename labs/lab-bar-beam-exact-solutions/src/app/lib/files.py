"""Writing a file so a reader never finds half of it.

Used by the answer key (lecture step 7) and by every figure: both
replace files in output/ that a reader may open at any moment.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path


def replace_atomically(path: Path, write: Callable[[Path], None]) -> None:
    """Writes through a temporary name, then renames, so no half file is left."""
    # The temporary file sits in the same folder so the rename cannot
    # cross a filesystem, which would make it a copy.
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    try:
        write(temporary)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
