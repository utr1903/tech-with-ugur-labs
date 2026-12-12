"""Step 3 of the lecture: the Kasiski column, repeated sequences.

A sequence that repeats at distance d was probably encrypted under the
same key letters, so the key length tends to divide d.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.errors import AttackError


def _message_distances(message: Sequence[int], size: int) -> list[int]:
    """Returns the distance between every two equal runs of `size` symbols."""
    # Remember where each run of `size` symbols starts.
    starts: dict[tuple[int, ...], list[int]] = {}
    for i in range(len(message) - size + 1):
        starts.setdefault(tuple(message[i : i + size]), []).append(i)
    # d = j - i for every pair of starts i < j of the same run, but only
    # when the symbols just before i and j differ (or i is the first
    # symbol): otherwise the pair merely continues a longer repeat that
    # an earlier window pair already counted, and would vote again.
    return [
        later - earlier
        for places in starts.values()
        for a, earlier in enumerate(places)
        for later in places[a + 1 :]
        if earlier == 0 or message[earlier - 1] != message[later - 1]
    ]


def repeat_distances(
    messages: Sequence[Sequence[int]], *, min_length: int = 3
) -> tuple[int, ...]:
    """Lists the distances between repeats of `min_length` symbols or more."""
    # A repeat of zero symbols is meaningless and would match everywhere.
    if min_length < 1:
        raise AttackError(f"a repeat needs at least 1 symbol, got {min_length}")
    # Each message is measured on its own: the key restarts at every
    # message, so a distance across two of them says nothing about it.
    # Longer repeats contain a run of min_length, so scanning that is enough.
    return tuple(
        d for message in messages for d in _message_distances(message, min_length)
    )


def divisor_votes(distances: Sequence[int], max_length: int) -> tuple[int, ...]:
    """Counts, for each candidate length L, the distances that L divides."""
    # The votes are indexed by length, so at least length 1 must exist.
    if max_length < 1:
        raise AttackError(f"max_length must be at least 1, got {max_length}")
    # Slot 0 stays empty so that votes[L] is the tally for length L.
    # votes[L] = number of distances d with d mod L = 0
    return (
        0,
        *(
            sum(d % length == 0 for d in distances)
            for length in range(1, max_length + 1)
        ),
    )
