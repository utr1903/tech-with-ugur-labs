"""`make report`, the lecture's closing step: a plot and a table to read.

Draws its own fresh keys from the operating system's random source, so it
reads no key store, capture or findings and can run any time after
`make up`. Measures how fast the shortest register grows along four
keystreams and how many known bytes each attack needs, and writes a plot
and a table into the output folder. Both are reported, not asserted.
"""

from __future__ import annotations

import argparse
import secrets

from app.commands.render import Subparsers, labelled, table
from app.logging_setup import Logger
from app.output import write_line
from app.report.known_bytes import COLUMN_NAMES, RecoveryRow, recovery_table
from app.report.plot import (
    PLOT_FILE,
    TABLE_FILE,
    draw_profile_figure,
    write_figure,
    write_text,
)
from app.report.profiles import Profile, draw_profiles
from app.settings import Settings
from app.tuning import REPORT_KNOWN_BYTES, REPORT_PROFILE_BITS, REPORT_TRIALS

# The one fixed sentence about the LCG's line: where the profile's blind
# spot is, said without a verdict.
LCG_NOTE = (
    "The LCG's profile climbs like the random one because the LCG is linear "
    "over the integers modulo mu, not over bits; this test alone does not "
    "tell it apart from the others, and the gcd attack does not use it."
)


def register(subparsers: Subparsers) -> None:
    """Adds `app report` to the parser."""
    parser = subparsers.add_parser(
        "report", help="plot linear complexity and tabulate recovery by known bytes"
    )
    parser.set_defaults(run=run)


def _csv(rows: tuple[RecoveryRow, ...]) -> str:
    """Formats the table as CSV: known bytes, trials, one count per column."""
    header = ",".join(
        ["known_bytes", "trials", *(n.replace(" ", "_") for n in COLUMN_NAMES)]
    )
    lines = [header]
    lines += [
        ",".join(str(v) for v in (r.known_bytes, r.trials, *r.recovered)) for r in rows
    ]
    return "\n".join(lines) + "\n"


def _print_profiles(profiles: tuple[Profile, ...], bits: int) -> None:
    """Writes, per keystream, the length of the shortest register at the end."""
    for profile in profiles:
        write_line(
            f"  {profile.label}: after {bits} bits the shortest register has "
            f"length {profile.complexity[-1]} (n/2 = {bits // 2})"
        )
    write_line(f"  {LCG_NOTE}")


def _print_table(rows: tuple[RecoveryRow, ...]) -> None:
    """Writes the table with each cell as 'count of trials'."""
    table(
        ["known bytes", *COLUMN_NAMES],
        [
            [str(r.known_bytes), *(f"{n} of {r.trials}" for n in r.recovered)]
            for r in rows
        ],
    )


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Measures both reports on fresh keys and writes the plot and the table."""
    log.info("Reporting...", command=args.command)
    # Fresh keys from the operating system: nothing here depends on a session.
    profiles = draw_profiles(secrets.token_bytes, REPORT_PROFILE_BITS)
    plot = settings.output_dir / PLOT_FILE
    write_figure(draw_profile_figure(profiles), plot, log=log)
    write_line(f"Linear complexity of {REPORT_PROFILE_BITS} bits of each keystream")
    labelled("plot", str(plot))
    _print_profiles(profiles, REPORT_PROFILE_BITS)

    # Eve's solver on the first k bytes only, over many fresh keys.
    rows = recovery_table(REPORT_KNOWN_BYTES, REPORT_TRIALS, secrets.token_bytes)
    path = settings.output_dir / TABLE_FILE
    write_text(_csv(rows), path, log=log)
    write_line("")
    write_line(
        f"Recovered from the first k known keystream bytes ({REPORT_TRIALS} fresh "
        "keys per column; recovered = the next 64 bytes are reproduced)"
    )
    _print_table(rows)
    labelled("table", str(path))
