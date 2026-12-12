"""Steps 1 to 3 of the lecture, the attacker's side: what English looks like.

Bundles the letter frequencies, the n-gram scores and the index of
coincidence of one reference text, the knowledge every attack shares.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.ciphers.alphabet import LETTERS, normalise, to_symbols
from app.errors import AttackError
from app.logging_setup import Logger
from app.stats.coincidence import index_of_coincidence
from app.stats.frequencies import LetterModel, build_letter_model
from app.stats.ngrams import NgramModel, build_ngram_model
from app.tuning import NGRAM_ORDER


@dataclass(frozen=True)
class English:
    """Everything the attacks know about English."""

    letters: LetterModel
    ngrams: NgramModel
    index: float


def _read_text(path: Path) -> str:
    """Reads the reference text, turning a file error into `AttackError`."""
    try:
        return path.read_text(encoding="utf-8")
    except OSError as err:
        raise AttackError(f"cannot read the English text at {path}") from err


def load_english(path: Path, *, log: Logger) -> English:
    """Learns the statistics of English from the text file at `path`."""
    try:
        # Log the entry so a slow or failing load can be traced to its file.
        log.info("Loading English statistics...", path=str(path), order=NGRAM_ORDER)
        # Keep only A-Z so the counts match the symbols the attacks see.
        symbols = to_symbols(normalise(_read_text(path)))
        english = English(
            # Letter shares let the Caesar attack compare with chi-squared.
            letters=build_letter_model(symbols),
            # n-gram scores let the substitution climber rank decryptions.
            ngrams=build_ngram_model(symbols, NGRAM_ORDER),
            # The index of English is the yardstick for the Vigenere attack.
            index=index_of_coincidence(symbols, LETTERS),
        )
    except Exception:
        log.exception("Loading English statistics failed.", path=str(path))
        raise
    else:
        log.info(
            "Loading English statistics succeeded.",
            path=str(path),
            letters=len(symbols),
            index=english.index,
        )
        return english
