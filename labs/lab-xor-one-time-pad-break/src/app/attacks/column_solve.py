"""Step 3 of the lecture, the column solve: many messages, one pad.

Every message starts at pad offset 0, so position j of every ciphertext
used the same pad byte kappa_j. Wrong guesses of kappa turn that
column into noise; the right one turns it into English letters.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.errors import AttackError
from app.stats.byte_model import ByteModel


@dataclass(frozen=True)
class ColumnSolution:
    """The guessed pad and the plaintexts it gives."""

    pad: bytes
    plaintexts: tuple[bytes, ...]


def _best_pad_byte(column: bytes, model: ByteModel) -> int:
    """Returns the pad byte that makes `column` read most like English."""
    log_prob = model.log_prob
    first = column[0]

    def rank(kappa: int) -> tuple[float, int]:
        """Orders pad bytes: likelier columns first, then smaller first byte."""
        # kappa_j = argmax over kappa of sum_i log p(c_ij XOR kappa)
        score = sum(log_prob[c ^ kappa] for c in column)
        # Ties go to the kappa whose first covered plaintext byte is
        # smallest, a rule that does not depend on the pad itself.
        return (score, -(first ^ kappa))

    return max(range(256), key=rank)


def solve_columns(ciphertexts: Sequence[bytes], model: ByteModel) -> ColumnSolution:
    """Recovers the shared pad and every message, one column at a time."""
    if not ciphertexts:
        raise AttackError("there are no ciphertexts to solve")
    # The longest message sets how many pad positions can be guessed.
    width = max(len(c) for c in ciphertexts)
    pad = bytearray()
    for j in range(width):
        # Column j: byte j of every message long enough to have one.
        column = bytes(c[j] for c in ciphertexts if len(c) > j)
        pad.append(_best_pad_byte(column, model))
    # m_i = c_i XOR pad: the guessed pad opens every message at once.
    plaintexts = tuple(
        bytes(b ^ k for b, k in zip(c, pad, strict=False)) for c in ciphertexts
    )
    return ColumnSolution(bytes(pad), plaintexts)
