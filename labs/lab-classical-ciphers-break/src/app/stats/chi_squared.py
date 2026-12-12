"""Step 1 of the lecture, breaking Caesar: the chi-squared distance.

The shift whose decryption has the smallest chi-squared distance to
English is the most likely key.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.errors import AttackError
from app.stats.frequencies import LetterModel


def chi_squared(observed: Sequence[int], model: LetterModel) -> float:
    """Measures how far the observed counts are from what `model` expects."""
    # Counts and model must describe the same alphabet, letter by letter.
    if len(observed) != len(model.probabilities):
        raise AttackError(
            f"{len(observed)} counts cannot be compared with a model of "
            f"{len(model.probabilities)} letters"
        )
    # With N = 0 every expected count is 0 and the test says nothing.
    total = sum(observed)
    if total == 0:
        raise AttackError("chi-squared needs at least one observation")
    # The distance is a sum of non-negative terms, so it grows from zero.
    score = 0.0
    for count, p in zip(observed, model.probabilities, strict=True):
        # E_i = N * p_i, the count English would give for letter i.
        expected = total * p
        if expected == 0.0:
            # A letter English never uses contributes 0 when absent, but
            # when present its distance is unbounded: refuse, do not divide.
            if count != 0:
                raise AttackError("a letter with probability 0 occurs in the text")
            continue
        # chi2 = sum_i (O_i - E_i)^2 / E_i
        score += (count - expected) ** 2 / expected
    return score
