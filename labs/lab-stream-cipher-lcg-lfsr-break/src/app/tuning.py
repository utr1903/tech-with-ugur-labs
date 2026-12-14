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

# Eve, both LCG breaks: how many keystream bytes past the end of the
# capture she writes down, bytes alice has not used yet. The rebuilt
# generator predicted all 64 exactly in every one of 6,150 sessions tried.
PREDICTED_BYTES = 64

# Eve, secret modulus: the gcd of the terms is mu times a small cofactor,
# and she tries the divisors gcd / k from the largest down. From a whole
# header she never needed more than 119 of them. The cap only binds when
# gcd(Delta_0, mu) is about 2^20 or more, roughly one key in a million;
# then she reports no modulus instead of searching for minutes.
COFACTOR_CAP = 2**20

# Eve, secret modulus: whole words the gcd rule needs at least. Five words
# give four differences and two terms, the fewest a gcd can combine. On
# 20,000 random keys five words were enough for 19,267 of them and the
# rule never needed more than 10; a header holds 15 or 16.
MIN_SECRET_WORDS = 5

# Eve, public modulus: three words give the two differences that
# Delta_1 = alpha * Delta_0 (mod 2^32) needs. Delta_0 is odd, so the
# answer is unique; the other header words are left over as a check.
MIN_PUBLIC_WORDS = 3

# Eve, LFSR: bits beyond 2L that Berlekamp-Massey must have seen before
# she trusts the register it found. The header bits of the hash-counter
# keystream and of random bits gave a shortest register of at least 252
# of 512 bits, far above the 224 at which a register is accepted; every
# LFSR of the lab's lengths was accepted from its header.
BM_MARGIN_BITS = 64

# Eve, disk: how many bytes at the end of an image she treats as keystream.
# A tar archive ends with at least two 512-byte blocks of zeros, and
# anything XORed with zeros is the keystream itself, so the last 1,024
# bytes are the part of the keystream she can rely on for any archive.
# (The lab's own archive has a longer zero tail, but that is a fact about
# this folder, not about the format.) 1,024 bytes were enough to solve
# every secret-modulus LCG (205 of 205 tried) and every LFSR length (820
# of 820) exactly.
ZERO_TAIL_BYTES = 1024

# Report, profiles: how many bits of each keystream the linear complexity
# profile follows, and the length of the register in the first line. 2,048
# bits is far past the 2 * 127 at which a register of length 127 shows
# itself, and far enough for the random-looking lines to settle on n / 2.
REPORT_PROFILE_BITS = 2048
REPORT_LFSR_LENGTH = 127

# Report, table: the known keystream lengths (bytes) tried, from fewer than
# three words to a whole 64-byte header.
REPORT_KNOWN_BYTES = (8, 12, 16, 20, 24, 32, 40, 48, 64)

# Report, table: fresh keys per column. Nearly every cell is all or
# nothing (every key or none; only a cell where a rule just starts to work
# can fall in between), so more keys would barely change what the table
# says. The slow part is drawing an LFSR key, which means
# searching for an irreducible polynomial; with a couple of hundred keys
# per column the whole step took minutes on a laptop, which is more waiting
# than the table is worth.
REPORT_TRIALS = 25

# Verify, control: how many bits of each control keystream the shortest
# register is computed for, and how far from half of them it may lie. Over
# thousands of fresh keys the shortest register for 4,096 bits of this
# keystream stayed within a handful of 2,048; the band is several times
# that, so chance does not trip it and a register-like keystream (whose
# length would be far from 2,048) still does.
CONTROL_BITS = 4096
CONTROL_TOLERANCE = 16
