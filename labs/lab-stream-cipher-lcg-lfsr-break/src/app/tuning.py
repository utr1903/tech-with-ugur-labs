"""Tuning constants of the lab, each with the measurement behind it.

The theory sizes keep that step to a few seconds while every printed
number is stable enough to read; the key and message sizes are what the
attacks were measured to need. The comment on each says what was seen
when it was tried.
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
# With 2000 keys the measured rate over eight seeds moved by up to 0.034
# (h = 2), 0.013 (h = 3) and 0.016 (h = 4); the mean gap to 1/zeta(h) was
# 0.088, 0.034 and 0.017, so the rows read as below it, but the h = 4 gap
# is close to the spread between seeds.
GCD_TERMS = (2, 3, 4)
GCD_TRIALS = 2000

# Section 5 draws moduli strictly between this value and 2^32, as the lab's
# secret-modulus key does, so mu has the full four bytes' worth of bits.
SECRET_MODULUS_MIN = 2**31

# Key generation: the register lengths a seed chooses from. Each 2^L - 1
# is a prime, so every irreducible tap polynomial of degree L gives the
# longest period without factoring anything. Drawing taps until one is
# irreducible took about L / 2 tries on average (31, 46, 51 and 64 for
# the four lengths) and at most 427, under two seconds at L = 127.
LFSR_LENGTHS = (61, 89, 107, 127)

# Key generation: a secret-modulus key is redrawn while its state comes
# back to the start within this many steps (words). Of 2005 keys 39 were
# redrawn (1.9%) and a draw took about 30 ms, 111 ms at the worst.
PERIOD_BOUND_WORDS = 2**16

# Messages: eight per session, bodies of 120 to 240 bytes. With the
# 64-byte header a session came to 1,670 to 2,314 bytes, far below the
# 4 * 2^16 bytes a secret-modulus key is checked for.
MESSAGE_COUNT = 8
MESSAGE_SHORTEST = 120
MESSAGE_LONGEST = 240
