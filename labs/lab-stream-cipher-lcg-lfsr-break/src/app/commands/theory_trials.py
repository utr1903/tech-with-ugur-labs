"""Step 5 of the lecture, `make theory`, items 3 to 5: seeded and random trials.

Item 3 cuts registers short of 2L bits, item 4 measures the linear
complexity of random bits against its formula, and item 5 measures how
often a gcd of h terms gives the modulus. Items 3 and 4 end with the
check they make; item 5 is a measurement beside a heuristic estimate,
reported and never checked.
"""

from __future__ import annotations

import secrets

from app.commands.render import labelled, table
from app.commands.theory_counts import check_line
from app.output import write_line
from app.theory.complexity import (
    below_threshold,
    expected_complexity,
    mean_random_complexity,
    settles_at_2l,
)
from app.theory.gcd_rate import gap_sentence, gcd_rate
from app.tuning import (
    COMPLEXITY_TOLERANCE,
    GCD_TERMS,
    GCD_TRIALS,
    RANDOM_BITS,
    RANDOM_TRIALS,
    THEORY_SEED,
    THRESHOLD_LENGTHS,
    THRESHOLD_MISSING,
    THRESHOLD_TRIALS,
)


def item_threshold() -> bool:
    """Item 3: counts wrong next-bit predictions from fewer than 2L bits."""
    write_line("3. Berlekamp-Massey given 2L bits, and fewer")
    write_line(
        f"For each L, {THRESHOLD_TRIALS} registers with irreducible taps and a "
        "non-zero start are cut after 2L - d bits; the table counts the trials "
        "in which the register Berlekamp-Massey returns gets the next bit wrong."
    )
    missing = (0, *THRESHOLD_MISSING)
    rows = []
    exact = True
    for length in THRESHOLD_LENGTHS:
        counts = [
            below_threshold(length, d, THRESHOLD_TRIALS, THEORY_SEED).wrong
            for d in missing
        ]
        # d = 0 is the column of 2L bits: the next bit is never wrong.
        exact = exact and counts[0] == 0
        rows.append([str(length), *(str(c) for c in counts)])
    table(["L", *(f"d = {d}" for d in missing)], rows)
    held = check_line("With 2L bits no register got the next bit wrong", exact)
    # Lambda = L at 2L bits and unchanged at 4L bits, in every trial.
    for length in THRESHOLD_LENGTHS:
        same = settles_at_2l(length, THRESHOLD_TRIALS, THEORY_SEED)
        line = (
            f"L = {length}: Lambda equals L at 2L bits and at 4L bits "
            f"in all {THRESHOLD_TRIALS} trials"
        )
        held = check_line(line, same) and held
    return held


def item_random() -> bool:
    """Item 4: compares the mean complexity of random bits with the formula."""
    write_line("4. Linear complexity of random bits")
    write_line(
        f"The mean Lambda of {RANDOM_TRIALS} strings of {RANDOM_BITS} bits from "
        "the operating system's random source is compared with "
        "n/2 + (4 + n mod 2)/18 - 2^-n (n/3 + 2/9), n = the number of bits."
    )
    expected = float(expected_complexity(RANDOM_BITS))
    measured = mean_random_complexity(RANDOM_BITS, RANDOM_TRIALS, secrets.token_bytes)
    labelled("expected", f"{expected:.3f}", width=12)
    labelled("measured", f"{measured:.3f} (changes from run to run)", width=12)
    labelled("difference", f"{measured - expected:+.3f}", width=12)
    # Computed from the measured mean, so it changes from run to run too.
    return check_line(
        f"Within {COMPLEXITY_TOLERANCE} of the expected value "
        "(changes from run to run)",
        abs(measured - expected) <= COMPLEXITY_TOLERANCE,
    )


def item_gcd() -> None:
    """Item 5: prints the gcd rate next to 1/zeta(h), as measured."""
    write_line("5. How often h gcd terms give the modulus")
    write_line(
        f"For {GCD_TRIALS} keys per row, drawn as the secret-modulus key is "
        "drawn, the gcd G of h terms Delta_i * Delta_{i+2} - Delta_{i+1}^2 is "
        "compared with g * mu, g = gcd(Delta_0, mu). The share of keys with "
        "G = g * mu is printed next to 1/zeta(h), the rate expected if the "
        "terms were independent random integers. They are not, so this row is "
        "reported, not checked."
    )
    rows = []
    differences = []
    for terms in GCD_TERMS:
        result = gcd_rate(terms, GCD_TRIALS, THEORY_SEED)
        rate = result.exact / result.trials
        differences.append(rate - result.predicted)
        rows.append(
            [
                str(terms),
                f"{rate:.3f}",
                f"{result.predicted:.3f}",
                f"{rate - result.predicted:+.3f}",
            ]
        )
    table(["h", "G = g * mu", "1 / zeta(h)", "difference"], rows)
    # The sentence is computed from the rows, so it never claims more
    # than they show; 1/zeta(h) is an estimate, so nothing is checked here.
    write_line(gap_sentence(differences))
