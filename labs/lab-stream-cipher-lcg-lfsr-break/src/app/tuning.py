"""Tuning constants for the theory step, each with the measurement behind it.

The sizes below are what keeps the whole step to a few seconds while
every printed number is stable enough to read; the comment on each says
what was seen when it was tried.
"""

from __future__ import annotations

# Seed of every random trial in the theory step except the one on
# operating-system bits, so those numbers are the same on every run.
THEORY_SEED = 1729

# Section 2: tap-set lengths whose tap sets are all stepped. Together they
# take about a second; L = 12 alone has 2048 tap sets of up to 4095
# steps each.
LFSR_COUNT_LENGTHS = range(2, 13)

# Section 3: register lengths, how many bits short of 2L Berlekamp-Massey
# is given, and the trials per cell. With 200 trials the wrong-next-bit
# counts for one missing bit were 107, 102 and 100 of 200 at L = 8, 16
# and 32: close to half, so 200 separates "about half" from "never".
THRESHOLD_LENGTHS = (8, 16, 32)
THRESHOLD_MISSING = (1, 2, 4, 8)
THRESHOLD_TRIALS = 200

# Section 4: bits per random string, trials, and the tolerance on the mean
# linear complexity. Over 200 repeats of 200 strings of 512 bits the mean
# strayed at most 0.218 from the expectation, so 0.5 leaves room for
# chance without hiding a difference.
RANDOM_BITS = 512
RANDOM_TRIALS = 200
COMPLEXITY_TOLERANCE = 0.5

# Section 5: how many difference terms feed the gcd, and the keys per row.
# With 2000 keys the measured rate moved by about 0.01 between seeds,
# small next to the 0.02 to 0.09 gap to 1/zeta(h) that the table shows.
GCD_TERMS = (2, 3, 4)
GCD_TRIALS = 2000

# Section 5 draws moduli strictly between this value and 2^32, as the lab's
# secret-modulus key does, so mu has the full four bytes' worth of bits.
SECRET_MODULUS_MIN = 2**31
