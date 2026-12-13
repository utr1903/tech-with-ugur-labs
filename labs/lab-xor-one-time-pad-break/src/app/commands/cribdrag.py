"""Step 3 of the lecture, `make cribdrag CRIB="..."`: the reader's own guess.

Same drag as `make break-cribdrag`, with a phrase the reader chooses.
It prints the five best offsets and writes no finding.
"""

from __future__ import annotations

import argparse

from app.attacks.cribdrag import drag
from app.commands.break_wire import SYMMETRY_NOTE, read_pair
from app.commands.render import Subparsers, as_text, table
from app.errors import AttackError
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings
from app.stats.english import load_english
from app.tuning import MIN_CRIB_BYTES

# How many offsets the reader sees.
_SHOWN = 5


def register(subparsers: Subparsers) -> None:
    """Adds `app cribdrag --crib TEXT` to the parser."""
    parser = subparsers.add_parser("cribdrag", help="drag a phrase of your own")
    parser.add_argument("--crib", required=True)
    parser.set_defaults(run=run)


def _encode(phrase: str) -> bytes:
    """Turns the reader's phrase into bytes, refusing anything but ASCII."""
    # The messages are ASCII, so a phrase outside it can never match.
    try:
        return phrase.encode("ascii")
    except UnicodeEncodeError as err:
        raise AttackError(
            f"the crib must be plain ASCII text, but it holds {err.object[err.start]!r}"
        ) from err


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Drags the reader's phrase and prints its five best offsets."""
    crib = _encode(args.crib)
    first, second = read_pair(settings)
    english = load_english(settings.statistics_file, log=log)
    placements = drag(first, second, crib, english.ngrams)[:_SHOWN]
    write_line(f"Dragging {as_text(crib)!r} over c_1 XOR c_2, no key; best offsets:")
    table(
        ["offset", "score", "revealed"],
        [
            [
                str(p.offset),
                "not text" if p.score == float("-inf") else f"{p.score:.2f}",
                repr(as_text(p.revealed)),
            ]
            for p in placements
        ],
    )
    write_line(SYMMETRY_NOTE)
    # Short phrases fit many offsets by chance, so the ranking is weak.
    if len(crib) < MIN_CRIB_BYTES:
        write_line(
            f"This phrase has {len(crib)} bytes; phrases under {MIN_CRIB_BYTES} "
            "bytes rank unreliably, so the top offset may be wrong."
        )
