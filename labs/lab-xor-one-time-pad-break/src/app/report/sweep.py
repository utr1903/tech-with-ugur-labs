"""`make report`: how many messages must share a pad before it falls?

The column solve is run on the first t messages of a session, for
t = 2 to 20, all encrypted under ONE test pad. The share of bytes it
recovers is reported for the reader to read; nothing asserts it.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from app.attacks.column_solve import solve_columns
from app.keys.messages import select_messages
from app.stats.byte_model import ByteModel
from app.verify.checks import accuracy
from app.xor.core import xor_bytes

# The numbers of messages sharing one pad that the sweep measures.
MESSAGE_COUNTS = range(2, 21)


@dataclass(frozen=True)
class SweepRow:
    """The share of bytes the column solve recovered from `messages` messages."""

    messages: int
    accuracy: float


def run_sweep(source: bytes, model: ByteModel, *, seed: int) -> tuple[SweepRow, ...]:
    """Measures the column solve for every count of messages; repeatable per seed."""
    # The sweep has its own session label, so cutting these messages
    # never changes the messages of any lecture step.
    messages = select_messages(source, seed=seed, session="sweep")
    # One pad as long as the longest message, reused for every message:
    # the mistake being measured. It is a test pad, drawn from the seed so
    # that the report repeats; the lab's real pads never come from here.
    rng = random.Random(f"{seed}:sweep-pad")
    pad = bytes(rng.randrange(256) for _ in range(max(len(m) for m in messages)))
    rows: list[SweepRow] = []
    for count in MESSAGE_COUNTS:
        chosen = messages[:count]
        # c_i = m_i XOR pad[0:len(m_i)]: every message starts at offset 0.
        ciphertexts = tuple(xor_bytes(m, pad[: len(m)]) for m in chosen)
        solution = solve_columns(ciphertexts, model)
        rows.append(SweepRow(count, accuracy(solution.plaintexts, chosen)))
    return tuple(rows)
