"""Checks, by counting every small case, two facts the secret-modulus
break rests on.

With g = gcd(Delta_0, mu): (1) Delta_1 = alpha' * Delta_0 (mod mu) has
exactly g solutions alpha', and each of them, with
beta' = rho_1 - alpha' * rho_0, makes the same states from rho_0 as the
real key; those coprime to mu also make the same states backwards.
(2) Every term Delta_i * Delta_{i+2} - Delta_{i+1}^2 is a multiple of
g * mu, not only of mu. The worked example of MATHS.md (mu = 20) is
pinned at the end.
"""

from __future__ import annotations

from math import gcd

from app.arith.modular import solve_congruence
from app.attacks.lcg_solve import differences, solve_parameters
from app.generators.lcg import LcgKey, lcg_previous, lcg_words

# Every key with a modulus up to this is counted: all coprime alpha, all
# beta and all rho_0, 53,144 keys.
LARGEST_MODULUS = 24


def _backwards(key: LcgKey, steps: int) -> list[int]:
    """Returns rho_{-1}, rho_{-2}, ... by stepping back from rho_0."""
    states = [key.start]
    for _ in range(steps):
        states.append(lcg_previous(key, states[-1]))
    return states[1:]


def _check_key(key: LcgKey) -> None:
    """Checks both facts for one key against every alternative multiplier."""
    mu = key.modulus
    # The states rho_0 .. rho_{mu+2}: the period is at most mu, so this
    # covers every state the generator reaches, and then some.
    states = [key.start, *lcg_words(key, 0, mu + 2)]
    delta = differences(states)
    g = gcd(delta[0], mu)
    # (1) Delta_1 = alpha' * Delta_0 (mod mu): x0 + j * (mu / g), g of them.
    solved = solve_congruence(delta[0], delta[1], mu)
    assert solved is not None
    x0, step = solved
    solutions = list(range(x0, mu, step))
    assert len(solutions) == g
    for alpha in solutions:
        beta = (states[1] - alpha * states[0]) % mu
        other = LcgKey(alpha, beta, mu, key.start)
        # The same states forwards, whichever solution is taken.
        assert [key.start, *lcg_words(other, 0, mu + 2)] == states
        # Backwards only a multiplier with an inverse can be stepped, and
        # then it retraces the real key's states exactly.
        if gcd(alpha, mu) == 1:
            assert _backwards(other, mu) == _backwards(key, mu)
        else:
            # rho_0 has gcd(alpha', mu) predecessors under this step, not
            # one: it cannot be run backwards uniquely.
            before = [x for x in range(mu) if (alpha * x + beta) % mu == key.start]
            assert len(before) == gcd(alpha, mu)
    # (2) every term is a multiple of g * mu.
    for i in range(len(delta) - 2):
        assert (delta[i] * delta[i + 2] - delta[i + 1] ** 2) % (g * mu) == 0


def test_both_facts_hold_for_every_key_of_a_small_modulus() -> None:
    # Property: g solutions, one forward sequence, coprime ones retrace it
    # backwards, the others give rho_0 gcd(alpha', mu) predecessors, and
    # g * mu divides every term, for every key with mu <= 24.
    for mu in range(2, LARGEST_MODULUS + 1):
        for alpha in range(1, mu):
            if gcd(alpha, mu) != 1:
                continue
            for beta in range(mu):
                for start in range(mu):
                    _check_key(LcgKey(alpha, beta, mu, start))


def test_the_worked_example_of_the_maths_notes() -> None:
    # Property: mu = 20, alpha = 13, beta = 12, rho_0 = 1 gives 5, 17, 13,
    # 1, ...; Delta_0 = 4 so g = 4; the multipliers 3, 8, 13, 18 all fit
    # and give the same words; Eve takes 3 (the smallest coprime to 20),
    # with beta' = 2; the terms are all -160, a multiple of g * mu = 80.
    alice = LcgKey(13, 12, 20, 1)
    words = lcg_words(alice, 0, 6)
    assert words == (5, 17, 13, 1, 5, 17)
    assert gcd(words[0] - alice.start, 20) == 4
    fits = [a for a in range(20) if (a * 12 - (-4)) % 20 == 0]
    assert fits == [3, 8, 13, 18]
    for alpha in fits:
        beta = (5 - alpha * 1) % 20
        assert lcg_words(LcgKey(alpha, beta, 20, 1), 0, 6) == words
    solution = solve_parameters(words, 20)
    assert solution is not None
    assert (solution.multiplier, solution.increment, solution.multipliers) == (3, 2, 4)
    delta = differences(words)
    assert delta == [12, -4, -12, 4, 12]
    terms = [delta[i] * delta[i + 2] - delta[i + 1] ** 2 for i in range(3)]
    assert terms == [-160, -160, -160]
    # alpha' = 8 runs forwards but not backwards: 8x + 17 = 1 (mod 20)
    # has four solutions x, so rho_{-1} is not determined.
    assert [x for x in range(20) if (8 * x + 17) % 20 == 1] == [3, 8, 13, 18]
