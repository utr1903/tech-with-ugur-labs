"""Steps 2, 3 and 5 of the lecture: what English looks like as bytes.

Bundles the byte frequencies and the 3-gram scores of one reference
text, the knowledge both attacks share; the proof of step 2 takes its
byte counts as the prior.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.errors import AttackError
from app.logging_setup import Logger
from app.stats.byte_model import ByteModel, build_byte_model
from app.stats.ngrams import NgramModel, build_ngram_model
from app.stats.prose import to_prose
from app.tuning import CRIB_NGRAM_ORDER


@dataclass(frozen=True)
class English:
    """Everything the attacks know about English."""

    bytes_model: ByteModel
    ngrams: NgramModel


def _read_text(path: Path) -> str:
    """Reads the reference text, turning a file error into `AttackError`."""
    try:
        return path.read_text(encoding="utf-8")
    except OSError as err:
        raise AttackError(f"cannot read the English text at {path}") from err


def load_english(path: Path, *, log: Logger) -> English:
    """Learns the byte statistics of English from the text file at `path`."""
    try:
        # Log the entry so a slow or failing load can be traced to its file.
        log.info(
            "Loading English statistics...", path=str(path), order=CRIB_NGRAM_ORDER
        )
        # Same normalisation as the messages, so the counts match what eve sees.
        prose = to_prose(_read_text(path))
        english = English(
            # Byte shares score the columns of the shared-pad solve.
            bytes_model=build_byte_model(prose),
            # n-gram scores rank the offsets of a dragged crib.
            ngrams=build_ngram_model(prose, CRIB_NGRAM_ORDER),
        )
    except Exception:
        log.exception("Loading English statistics failed.", path=str(path))
        raise
    else:
        log.info(
            "Loading English statistics succeeded.",
            path=str(path),
            bytes=english.bytes_model.total,
        )
        return english
