"""Breaking substitution by hill climbing on n-gram fitness.

Too many keys exist to try, but a key can be improved one swap at a
time: keep a swap of two letters whenever the decryption looks more
like English, and stop when no swap helps.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass

from app.ciphers import substitution
from app.ciphers.alphabet import LETTERS, check_symbols
from app.errors import AttackError
from app.logging_setup import Logger
from app.stats.english import English
from app.stats.ngrams import NgramModel, fitness
from app.tuning import CLIMB_LETTERS, RESTARTS


@dataclass(frozen=True)
class SubstitutionResult:
    """The recovered key (encryption table), plaintext and its fitness."""

    key: tuple[int, ...]
    plaintext: tuple[int, ...]
    fitness: float


def _frequency_start(c: Sequence[int], english: English) -> list[int]:
    """Maps ciphertext letters to English letters by frequency rank."""
    # Rank both alphabets from most to least frequent; ties go to the
    # smaller symbol so the start is deterministic.
    seen = [0] * LETTERS
    for s in c:
        seen[s] += 1
    cipher_rank = sorted(range(LETTERS), key=lambda s: (-seen[s], s))
    p = english.letters.probabilities
    plain_rank = sorted(range(LETTERS), key=lambda s: (-p[s], s))
    # decrypt[c_rank_i] = p_rank_i: the i-th commonest ciphertext letter
    # is guessed to be the i-th commonest English letter.
    table = [0] * LETTERS
    for cipher_letter, plain_letter in zip(cipher_rank, plain_rank, strict=True):
        table[cipher_letter] = plain_letter
    return table


def _score(table: Sequence[int], text: Sequence[int], model: NgramModel) -> float:
    """Scores the decryption of `text` under the decryption `table`."""
    # m_i = table(c_i), then fitness = sum over windows g of log P(g)
    return fitness([table[s] for s in text], model)


def _climb(
    table: list[int], text: Sequence[int], model: NgramModel
) -> tuple[list[int], float]:
    """Swaps pairs of images while that raises the score; returns the best."""
    best = _score(table, text, model)
    improved = True
    # A full pass without any kept swap means no single swap helps.
    while improved:
        improved = False
        for i in range(LETTERS - 1):
            for j in range(i + 1, LETTERS):
                # Try swapping the images of ciphertext letters i and j.
                table[i], table[j] = table[j], table[i]
                trial = _score(table, text, model)
                if trial > best:
                    best, improved = trial, True
                else:
                    # Not better: undo the swap.
                    table[i], table[j] = table[j], table[i]
    return table, best


def _best_restart(
    c: Sequence[int], english: English, rng: random.Random
) -> tuple[list[int], float]:
    """Climbs from RESTARTS starting tables and returns the best one."""
    # The climb scores only a prefix: enough letters to judge a key, and
    # far cheaper than scoring every letter on every swap.
    text = c[:CLIMB_LETTERS]
    start = _frequency_start(c, english)
    best_table, best_score = _climb(start.copy(), text, english.ngrams)
    for _ in range(RESTARTS - 1):
        # Each later restart shuffles a fresh copy of the frequency start,
        # so restarts are independent of one another and of earlier climbs.
        table = start.copy()
        rng.shuffle(table)
        candidate, score = _climb(table, text, english.ngrams)
        if score > best_score:
            best_table, best_score = candidate, score
    return best_table, best_score


def break_substitution(
    c: Sequence[int], english: English, *, rng: random.Random, log: Logger
) -> SubstitutionResult:
    """Recovers a substitution key from ciphertext by restarted hill climbing."""
    # Scoring needs at least one full n-gram window of ciphertext.
    order = english.ngrams.order
    if len(c) < order:
        raise AttackError(f"{len(c)} letters are too few to score {order}-grams")
    try:
        log.info("Breaking substitution...", letters=len(c), restarts=RESTARTS)
        # The scorer's lookups trust the symbols, so check them once here.
        check_symbols(c, LETTERS)
        table, _ = _best_restart(c, english, rng)
        # The table decrypts; the key is its inverse, the encryption table.
        key = substitution.invert(table)
        plaintext = substitution.decrypt(c, key)
        score = fitness(plaintext, english.ngrams)
    except Exception:
        log.exception("Breaking substitution failed.", letters=len(c))
        raise
    else:
        log.info("Breaking substitution succeeded.", fitness=score)
        return SubstitutionResult(key, plaintext, score)
