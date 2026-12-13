"""`make verify` and `make isolation`: the shape of one verdict.

The verifier is the one role that holds both the truth and Eve's
findings. Every comparison it makes, and every wall the isolation audit
checks, ends in a `Check`; nothing is printed here, and no key byte
ever appears in a detail, only whether it matched.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Check:
    """One verdict: its name, whether it passed and why, in a few words."""

    name: str
    passed: bool
    detail: str
    # The table's first column; the isolation audit leaves it empty.
    group: str = ""
