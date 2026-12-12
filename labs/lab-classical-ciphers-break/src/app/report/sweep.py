"""How much traffic must Eve capture? The lecture's closing measurement.

Each network attack is run on sessions of growing size, always against
the session's real keys, and scored by the share of letters it recovers.
The numbers are reported for the reader to read; nothing asserts them.
"""

from __future__ import annotations

import hashlib
import random
from collections.abc import Sequence
from dataclasses import dataclass

from app.attacks.hill_climb import break_substitution
from app.attacks.shift_attack import break_shift
from app.attacks.vigenere_attack import break_vigenere
from app.ciphers import shift, substitution, vigenere
from app.ciphers.alphabet import LETTERS, to_letters, to_symbols
from app.errors import AttackError
from app.keys.generate import KeySet
from app.keys.messages import select_messages
from app.logging_setup import Logger
from app.stats.english import English
from app.tuning import MESSAGE_LETTERS
from app.verify.checks import accuracy

# The attacks measured, in the order of the lecture.
ATTACKS = ("caesar", "substitution", "vigenere")

# Total letters of ciphertext per session, doubling from one short message.
SIZES = (50, 100, 200, 400, 800, 1600, 3200)


@dataclass(frozen=True)
class SweepRow:
    """One attack on one session size: the share of letters it recovered."""

    attack: str
    letters: int
    accuracy: float


def _session(source: str, seed: int, size: int) -> tuple[str, ...]:
    """Cuts `size` letters from the book as messages of up to one lecture's length."""
    # ceil(size / MESSAGE_LETTERS) messages, each as long as the rest allows.
    count = -(-size // MESSAGE_LETTERS)
    # A sweep-only label gives text that differs from every lecture session.
    return select_messages(
        source, seed=seed, cipher=f"sweep-{size}", count=count, letters=size // count
    )


def _encrypt(attack: str, messages: Sequence[str], keys: KeySet) -> tuple[str, ...]:
    """Encrypts each message under the session's real key for `attack`."""
    symbols = (to_symbols(m) for m in messages)
    # c_i = (m_i + k_{i mod L}) mod n, restarting the key per message as alice does.
    if attack == "caesar":
        return tuple(to_letters(shift.encrypt(m, keys.shift, LETTERS)) for m in symbols)
    if attack == "substitution":
        return tuple(
            to_letters(substitution.encrypt(m, keys.substitution)) for m in symbols
        )
    return tuple(
        to_letters(vigenere.encrypt(m, keys.vigenere, LETTERS)) for m in symbols
    )


def _recover(
    attack: str, ciphertexts: Sequence[str], english: English, log: Logger
) -> str:
    """Runs the attack as the `break` command does and returns its plaintext."""
    joined = "".join(ciphertexts)
    if attack == "caesar":
        return to_letters(break_shift(to_symbols(joined), english.letters).plaintext)
    if attack == "substitution":
        # Seeded from the ciphertext alone, as in the lecture, so a sweep repeats.
        rng = random.Random(hashlib.sha256(joined.encode()).digest())
        result = break_substitution(to_symbols(joined), english, rng=rng, log=log)
        return to_letters(result.plaintext)
    messages = tuple(to_symbols(c) for c in ciphertexts)
    plaintexts = break_vigenere(messages, english.letters, log=log).plaintexts
    return "".join(to_letters(p) for p in plaintexts)


def _measure(
    attack: str, messages: Sequence[str], keys: KeySet, english: English, log: Logger
) -> float:
    """Scores one attack on one session; too little text scores zero."""
    ciphertexts = _encrypt(attack, messages, keys)
    try:
        recovered = _recover(attack, ciphertexts, english, log)
    # Refusing to guess from too little text is itself the result.
    except AttackError:
        return 0.0
    return accuracy(recovered, "".join(messages))


def run_sweep(
    source: str,
    english: English,
    keys: KeySet,
    *,
    sizes: Sequence[int] = SIZES,
    log: Logger,
) -> tuple[SweepRow, ...]:
    """Measures every attack on a session of every size; repeatable per seed."""
    try:
        log.info("Running sweep...", seed=keys.seed, sizes=len(sizes))
        rows = tuple(
            SweepRow(attack, size, _measure(attack, messages, keys, english, log))
            for size in sizes
            for messages in (_session(source, keys.seed, size),)
            for attack in ATTACKS
        )
    except Exception:
        log.exception("Running sweep failed.", seed=keys.seed, sizes=len(sizes))
        raise
    else:
        log.info("Running sweep succeeded.", rows=len(rows))
        return rows
