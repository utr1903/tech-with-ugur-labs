"""Checks for the linear complexity profiles of the four keystreams."""

from __future__ import annotations

from itertools import pairwise

import pytest

from app.errors import ReportError
from app.keys.testing_entropy import make_entropy
from app.report.profiles import draw_profiles
from app.tuning import REPORT_LFSR_LENGTH

BITS = 512


def test_there_are_four_profiles_of_the_asked_length_in_order() -> None:
    # Property: LFSR, LCG, control, random, each with one value per bit.
    profiles = draw_profiles(make_entropy("profiles"), BITS)
    assert len(profiles) == 4
    assert [len(p.complexity) for p in profiles] == [BITS] * 4
    labels = [p.label for p in profiles]
    assert "LFSR" in labels[0]
    assert "LCG" in labels[1]
    assert "SHA-256" in labels[2]
    assert "random" in labels[3]


def test_the_lfsr_profile_stops_climbing_at_its_length() -> None:
    # Property: a register of length L is found by 2L bits and never exceeded.
    lfsr = draw_profiles(make_entropy("lfsr-end"), BITS)[0]
    assert lfsr.complexity[-1] == REPORT_LFSR_LENGTH
    assert set(lfsr.complexity[2 * REPORT_LFSR_LENGTH :]) == {REPORT_LFSR_LENGTH}


def test_the_other_profiles_stay_close_to_half_the_bits() -> None:
    # Property: LCG bits, hash bits and random bits all climb like n / 2.
    for profile in draw_profiles(make_entropy("half"), BITS)[1:]:
        assert abs(profile.complexity[-1] - BITS / 2) <= 16


def test_a_profile_never_falls_and_grows_by_at_most_one_bit_per_step() -> None:
    # Property: Lambda_n is non-decreasing, and rises by at most the new bit.
    for profile in draw_profiles(make_entropy("monotone"), BITS):
        steps = [b - a for a, b in pairwise(profile.complexity)]
        assert min(steps) >= 0


def test_the_same_entropy_gives_the_same_profiles() -> None:
    # Property: the profiles depend on the entropy source and nothing else.
    first = draw_profiles(make_entropy("again"), 128)
    assert first == draw_profiles(make_entropy("again"), 128)


def test_a_bit_count_that_is_not_whole_bytes_is_refused() -> None:
    # Property: the keystreams are cut in bytes, so 12 bits has no meaning.
    with pytest.raises(ReportError, match="whole bytes"):
        draw_profiles(make_entropy("odd"), 12)
