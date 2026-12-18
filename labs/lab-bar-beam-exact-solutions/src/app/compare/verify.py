"""Lecture steps 4 and 5: the checks the comparison tables must pass.

A pure function, so a wrong table can be handed to it directly: the
closed forms must match the solutions, a slender beam must give the
same deflection and the same propped reaction (3qL/8) in both theories,
and only the propped beam's forces may differ.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from app.compare.slenderness import RatioRow, ReactionRow
from app.errors import CheckError

_TOLERANCE = 1e-12  # relative, solved against closed form
_SLENDER_TOLERANCE = 1e-3  # the slenderest row against its Euler-Bernoulli value
_EULER_BERNOULLI_REACTION = 3 / 8  # R_L / (q L) of the propped beam
_DIFFERS = "beam-propped-uniform"  # the only case whose forces differ


def _off(solved: float, expected: float) -> bool:
    """True when the two numbers differ by more than the relative tolerance."""
    return abs(solved - expected) > _TOLERANCE * abs(expected)


def _ensure_ratios(ratios: Sequence[RatioRow]) -> None:
    """The ratios match their closed form and tend to 1 for a slender beam."""
    for ratio in ratios:
        if _off(ratio.solved, ratio.closed_form):
            raise CheckError(
                f"at L/h = {ratio.slenderness:g} the solved ratio {ratio.solved!r} "
                f"differs from the closed form {ratio.closed_form!r}"
            )
    slenderest = max(ratios, key=lambda row: row.slenderness)
    if abs(slenderest.solved - 1) > _SLENDER_TOLERANCE:
        raise CheckError(
            f"at L/h = {slenderest.slenderness:g} the ratio is {slenderest.solved!r}, "
            f"not within {_SLENDER_TOLERANCE:g} of 1"
        )


def _ensure_reactions(reactions: Sequence[ReactionRow]) -> None:
    """The reactions match their formula and tend to 3/8 for a slender beam."""
    for reaction in reactions:
        if _off(reaction.solved, reaction.by_formula):
            raise CheckError(
                f"at L/h = {reaction.slenderness:g} the solved reaction "
                f"{reaction.solved!r} differs from the formula {reaction.by_formula!r}"
            )
    slenderest = max(reactions, key=lambda row: row.slenderness)
    # R_L -> 3 q L / 8, the Euler-Bernoulli reaction, as Omega -> 0
    if abs(slenderest.solved / _EULER_BERNOULLI_REACTION - 1) > _SLENDER_TOLERANCE:
        raise CheckError(
            f"at L/h = {slenderest.slenderness:g} the reaction R_L / (q L) is "
            f"{slenderest.solved!r}, not within {_SLENDER_TOLERANCE:g} of 3/8"
        )


def ensure_comparison(
    ratios: Sequence[RatioRow],
    reactions: Sequence[ReactionRow],
    agreement: Mapping[str, bool],
) -> None:
    """Raises CheckError when a table or an agreement is not as expected."""
    for title, rows in (("ratio", ratios), ("reaction", reactions)):
        if not rows:
            raise CheckError(f"the {title} table has no rows to check")
    _ensure_ratios(ratios)
    _ensure_reactions(reactions)
    for name, agrees in agreement.items():
        if agrees == (name == _DIFFERS):
            expected = "differ" if name == _DIFFERS else "agree"
            raise CheckError(f"V and M of {name} should {expected} in the two theories")
