"""Checks for comparing a rebuilt generator with the true key."""

from __future__ import annotations

from math import gcd

from app.generators.lcg import LcgKey, lcg_next
from app.generators.lfsr import LfsrKey
from app.keys.conftest import make_entropy
from app.keys.draw import draw_lcg_public, draw_lcg_secret, draw_lfsr
from app.verify.key_checks import (
    NO_GENERATOR,
    lcg_checks,
    lfsr_checks,
    shared_factor,
)
from app.verify.report import Check
from app.verify.scenes_sample_test import equivalent_lcg

# Keystream bytes compared in these tests.
_SPAN = 2048


def shared_factor_key() -> LcgKey:
    """A key whose first difference shares exactly the factor 6 with mu."""
    # mu = 6 * 357913943 lies between 2^31 and 2^32 and alpha = 48271 is
    # coprime to it; beta makes Delta_0 = rho_1 - rho_0 = 6 * 1000003.
    modulus, multiplier, start = 6 * 357_913_943, 48_271, 123_456_789
    increment = (start + 6 * 1_000_003 - multiplier * start) % modulus
    return LcgKey(multiplier, increment, modulus, start)


def _failed(checks: tuple[Check, ...]) -> set[str]:
    """The names of the checks that did not match."""
    return {check.name for check in checks if not check.passed}


def test_the_shared_factor_is_gcd_of_the_first_difference_and_mu() -> None:
    # Property: g = gcd(Delta_0, mu), with Delta_0 = rho_1 - rho_0.
    assert shared_factor(shared_factor_key()) == 6
    key = draw_lcg_secret(make_entropy("g"))
    assert shared_factor(key) == gcd(lcg_next(key, key.start) - key.start, key.modulus)


def test_the_true_key_matches_every_row_of_the_secret_modulus() -> None:
    # Property: with g = 6 the rows are modulus, keystream, the count of
    # multipliers, alpha mod mu/g and the start, and all match.
    key = shared_factor_key()
    checks, notes = lcg_checks("t", "", key, key, multipliers=6, span=_SPAN)
    assert [c.name for c in checks] == [
        "modulus mu",
        f"keystream bytes 0..{_SPAN - 1}",
        "multipliers = gcd(Delta_0, mu)",
        "multiplier alpha mod mu/g",
        "start rho_0",
    ]
    assert all(c.passed for c in checks)
    assert notes == (
        "6 multipliers give this same keystream; eve's is one of them: yes",
    )


def test_another_multiplier_of_the_class_matches_when_g_is_above_one() -> None:
    # Property: alpha + mu/g, with beta = rho_1 - alpha' * rho_0, gives the
    # same keystream, so no row asks for Alice's own alpha.
    key = shared_factor_key()
    other = equivalent_lcg(key, key.multiplier + key.modulus // 6)
    assert other.multiplier != key.multiplier
    checks, _ = lcg_checks("t", "", key, other, multipliers=6, span=_SPAN)
    assert _failed(checks) == set()


def test_a_multiplier_outside_the_class_fails_its_row_and_the_keystream() -> None:
    # Property: alpha + 1 is not alpha mod mu/g, and it changes the keystream.
    key = shared_factor_key()
    wrong = LcgKey(key.multiplier + 1, key.increment, key.modulus, key.start)
    checks, notes = lcg_checks("t", "", key, wrong, multipliers=6, span=_SPAN)
    assert _failed(checks) == {
        "multiplier alpha mod mu/g",
        f"keystream bytes 0..{_SPAN - 1}",
    }
    assert notes[0].endswith("eve's is one of them: no")


def test_a_wrong_count_of_multipliers_fails_only_that_row() -> None:
    # Property: Eve must report g itself, computed from the true key.
    key = shared_factor_key()
    checks, _ = lcg_checks("t", "", key, key, multipliers=1, span=_SPAN)
    assert _failed(checks) == {"multipliers = gcd(Delta_0, mu)"}


def test_with_g_one_alpha_and_beta_must_be_exact() -> None:
    # Property: a unique solution is compared exactly, increment included.
    key = draw_lcg_secret(make_entropy("g-one"))
    assert shared_factor(key) == 1
    checks, notes = lcg_checks("t", "", key, key, multipliers=1, span=_SPAN)
    names = [c.name for c in checks]
    assert "multiplier alpha" in names and "increment beta" in names
    assert all(c.passed for c in checks) and notes == ()


def test_the_public_modulus_compares_alpha_beta_and_the_start() -> None:
    # Property: under 2^32 the rows are keystream, alpha, beta and rho_0.
    key = draw_lcg_public(make_entropy("public"))
    checks, _ = lcg_checks("t", "", key, key, multipliers=None, span=_SPAN)
    assert [c.name for c in checks] == [
        f"keystream bytes 0..{_SPAN - 1}",
        "multiplier alpha",
        "increment beta",
        "start rho_0",
    ]
    assert all(c.passed for c in checks)
    moved = LcgKey(key.multiplier, key.increment, key.modulus, key.start ^ 1)
    checks, _ = lcg_checks("t", "", key, moved, multipliers=None, span=_SPAN)
    assert _failed(checks) == {"start rho_0", f"keystream bytes 0..{_SPAN - 1}"}


def test_no_generator_fails_every_row_and_says_so() -> None:
    # Property: a finding without a key matches nothing, row by row.
    key = shared_factor_key()
    checks, _ = lcg_checks("t", "x: ", key, None, multipliers=0, span=_SPAN)
    assert checks and all(not c.passed for c in checks)
    assert {c.found for c in checks} == {NO_GENERATOR}
    assert all(c.name.startswith("x: ") for c in checks)


def test_an_lfsr_matches_only_with_length_taps_and_state_exact() -> None:
    # Property: the true register passes; a changed state fails the state
    # and the keystream, and nothing else.
    key = draw_lfsr(61, make_entropy("lfsr"))
    checks = lfsr_checks("t", "", key, key, span=_SPAN)
    assert [c.name for c in checks] == [
        "length L",
        "taps T(X)",
        "state sigma_0..sigma_{L-1}",
        f"keystream bytes 0..{_SPAN - 1}",
    ]
    assert all(c.passed for c in checks)
    other = LfsrKey(key.length, key.polynomial, key.state ^ 1)
    failed = _failed(lfsr_checks("t", "", key, other, span=_SPAN))
    assert failed == {"state sigma_0..sigma_{L-1}", f"keystream bytes 0..{_SPAN - 1}"}


def test_a_key_of_the_other_family_matches_nothing() -> None:
    # Property: an LCG where an LFSR is expected fails every row.
    key = draw_lfsr(61, make_entropy("family"))
    checks = lfsr_checks("t", "", key, shared_factor_key(), span=_SPAN)
    assert all(not c.passed for c in checks)
