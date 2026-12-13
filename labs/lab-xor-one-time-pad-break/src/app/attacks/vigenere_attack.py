"""Steps 3 and 5 of the lecture: breaking Vigenere, one shift per column.

Once the key length L is known, every column of letters at the same
key position is a plain Caesar cipher and falls to chi-squared.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.attacks.key_length import KeyLengthEstimate, estimate_key_length, pool_columns
from app.attacks.shift_attack import break_shift
from app.ciphers import vigenere
from app.ciphers.alphabet import LETTERS
from app.errors import AttackError
from app.logging_setup import Logger
from app.stats.frequencies import LetterModel
from app.tuning import MAX_KEY_LENGTH


@dataclass(frozen=True)
class VigenereResult:
    """The recovered key, the plaintexts and how the length was chosen."""

    key: tuple[int, ...]
    plaintexts: tuple[tuple[int, ...], ...]
    estimate: KeyLengthEstimate


def break_vigenere(
    messages: Sequence[Sequence[int]], model: LetterModel, *, log: Logger
) -> VigenereResult:
    """Recovers the key and plaintexts of Vigenere messages that share a key."""
    # Guard first: nothing below can work without ciphertext.
    if len(messages) == 0:
        raise AttackError("cannot break Vigenere without any message")
    try:
        log.info(
            "Breaking Vigenere...",
            messages=len(messages),
            letters=sum(len(m) for m in messages),
        )
        # Step 1: find the key length L from the columns' index.
        estimate = estimate_key_length(messages, max_length=MAX_KEY_LENGTH)
        # Step 2: each column is a Caesar cipher with shift k_j, so
        # k_j = argmin over k of chi2(column_j decrypted with k).
        columns = pool_columns(messages, estimate.length)
        key = tuple(break_shift(column, model).key for column in columns)
        # Step 3: m_i = (c_i - k_{i mod L}) mod n, restarting per message.
        plaintexts = tuple(vigenere.decrypt(m, key, LETTERS) for m in messages)
    except Exception:
        log.exception("Breaking Vigenere failed.", messages=len(messages))
        raise
    else:
        log.info(
            "Breaking Vigenere succeeded.",
            length=estimate.length,
            confident=estimate.confident,
        )
        return VigenereResult(key, plaintexts, estimate)
