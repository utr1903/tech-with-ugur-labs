"""Step 3 of the lecture, `make break-cribdrag` and `make break-restart`.

Eve attacks a restarted pad on the wire. She reads only the capture and
the public statistics of English: no key, no message, no seed.
"""

from __future__ import annotations

from app.attacks.column_solve import solve_columns
from app.attacks.cribdrag import best_placements
from app.attacks.findings import ColumnFinding, CribFinding, write_finding
from app.commands.render import as_text, labelled, preview, table
from app.errors import AttackError
from app.logging_setup import Logger
from app.net.capture import Captured, read_capture
from app.output import write_line
from app.settings import Settings
from app.stats.english import load_english
from app.tuning import CRIBS

# The session both attacks read.
_SESSION = "restart"
# How many recovered messages the reader sees.
_SHOWN = 3
# Columns covered by fewer messages than this are where guesses are weakest.
_THIN = 3

# The sentence that tells the reader what a drag does and does not show.
# Conditional, because most rows are wrong placements and read as noise.
SYMMETRY_NOTE = (
    "If a phrase sits in one of the two messages at its offset, the revealed "
    "text is the other message's. Eve cannot tell which is which, because "
    "c_1 XOR c_2 is symmetric."
)


def pair_of(frames: tuple[Captured, ...], session: str) -> tuple[bytes, bytes]:
    """Returns the ciphertexts of the first two of `frames`, or refuses."""
    if len(frames) < 2:
        raise AttackError(
            f"the {session} capture holds {len(frames)} message, "
            f"two are needed: run `make {session}` first"
        )
    return frames[0].ciphertext, frames[1].ciphertext


def read_pair(settings: Settings) -> tuple[bytes, bytes]:
    """Returns the ciphertexts of the first two captured restart messages."""
    # Eve's only input is the capture, as anyone tapping the wire sees it.
    return pair_of(read_capture(settings.capture_dir, _SESSION), _SESSION)


def break_cribdrag_target(settings: Settings, log: Logger) -> None:
    """Drags every listed phrase over the first two messages and saves the best."""
    first, second = read_pair(settings)
    english = load_english(settings.statistics_file, log=log)
    placements = best_placements(first, second, CRIBS, english.ngrams)
    # Leave the finding behind first, so it exists even if output is cut.
    write_finding("cribdrag", CribFinding(placements), settings.findings_dir, log=log)
    write_line(
        f"Dragging {len(CRIBS)} known phrases over the first two {_SESSION} "
        f"messages (c_1 XOR c_2, {min(len(first), len(second))} bytes), no key"
    )
    table(
        ["phrase", "offset", "score", "revealed"],
        [
            [
                repr(as_text(p.crib)),
                str(p.offset),
                "not text" if p.score == float("-inf") else f"{p.score:.2f}",
                repr(as_text(p.revealed)),
            ]
            for p in placements
        ],
    )
    write_line(SYMMETRY_NOTE)


def break_restart_target(settings: Settings, log: Logger) -> None:
    """Solves every captured restart message column by column and saves it."""
    frames = read_capture(settings.capture_dir, _SESSION)
    english = load_english(settings.statistics_file, log=log)
    ciphertexts = tuple(f.ciphertext for f in frames)
    solution = solve_columns(ciphertexts, english.bytes_model)
    write_finding(
        "restart", ColumnFinding(solution.plaintexts), settings.findings_dir, log=log
    )
    # A position covered by few messages has few bytes to vote with.
    thin = sum(
        1
        for j in range(len(solution.pad))
        if sum(len(c) > j for c in ciphertexts) < _THIN
    )
    write_line(
        f"Solving {len(ciphertexts)} messages that share {len(solution.pad)} "
        "pad positions, no key"
    )
    for i, message in enumerate(solution.plaintexts[:_SHOWN], start=1):
        labelled(f"message {i}", preview(as_text(message)), width=10)
    write_line(
        f"{thin} positions are covered by fewer than {_THIN} messages; "
        "guesses there are the weakest, so expect wrong letters near the ends."
    )
