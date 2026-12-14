"""Tuning constants of the lab, each with the reason behind it.

The theory sizes keep that step to a few seconds while every printed
number is stable enough to read; the key and message sizes are what the
attacks were seen to need. The comment on each says where the lab shows
the number again (a step's output or a test), or, where it cannot, that
it is what I saw in my own runs.
"""

from __future__ import annotations

# Seed of every random trial in the theory step except the one on
# operating-system bits, so those numbers are the same on every run.
THEORY_SEED = 1729

# Theory item 2: tap-set lengths whose tap sets are all stepped. L = 12
# alone has 2048 tap sets of up to 4095 steps each; together they took
# about a second in my runs.
LFSR_COUNT_LENGTHS = range(2, 13)

# Theory item 3: register lengths, how many bits short of 2L
# Berlekamp-Massey is given, and the trials per cell. The trials are
# seeded, so `make theory` prints the same counts every time; with one bit
# missing they come out close to half of 200, so 200 separates "about
# half" from "never".
THRESHOLD_LENGTHS = (8, 16, 32)
THRESHOLD_MISSING = (1, 2, 4, 8)
THRESHOLD_TRIALS = 200

# Theory item 4: bits per random string, trials, and the tolerance on the
# mean linear complexity. `make theory` prints the difference of each run;
# in my runs it stayed well inside 0.5, which leaves room for chance
# without hiding a real difference.
RANDOM_BITS = 512
RANDOM_TRIALS = 200
COMPLEXITY_TOLERANCE = 0.5

# Theory item 5: how many difference terms feed the gcd, and the keys per
# row. `make theory` prints the rate for THEORY_SEED. In my runs with other
# seeds the rates moved by a few hundredths, about as much as the h = 4
# gap to 1/zeta(h), so that row is read with care.
GCD_TERMS = (2, 3, 4)
GCD_TRIALS = 2000

# Theory item 5 draws moduli strictly between this value and 2^32, as the lab's
# secret-modulus key does, so mu has the full four bytes' worth of bits.
SECRET_MODULUS_MIN = 2**31

# Key generation: the register lengths a seed chooses from. Each 2^L - 1
# is a prime, so every irreducible tap polynomial of degree L gives the
# longest period without factoring anything. Drawing taps until one is
# irreducible took about L / 2 tries on average in my runs, a second or
# two at the most at L = 127.
LFSR_LENGTHS = (61, 89, 107, 127)

# Key generation: a secret-modulus key is redrawn while its state comes
# back to the start within this many steps (words). In my runs about one
# key in fifty was redrawn, and a draw took tens of milliseconds.
PERIOD_BOUND_WORDS = 2**16

# Messages: eight per session, bodies of 120 to 240 bytes. With the
# 64-byte header a session is 8 * 184 = 1,472 to 8 * 304 = 2,432 bytes,
# far below the 4 * 2^16 bytes a secret-modulus key is checked for.
MESSAGE_COUNT = 8
MESSAGE_SHORTEST = 120
MESSAGE_LONGEST = 240

# Eve, both LCG breaks: how many keystream bytes past the end of the
# capture she writes down, bytes alice has not used yet. `make verify`
# compares all 64 with the true keystream on every run.
PREDICTED_BYTES = 64

# Eve, secret modulus: the gcd of the terms is mu times a small cofactor,
# and she tries the divisors gcd / k from the largest down. From a whole
# header she needed at most about a hundred of them in my runs. The cap
# only binds when gcd(Delta_0, mu) is about 2^20 or more, which is rare;
# then she reports no modulus instead of searching for minutes.
COFACTOR_CAP = 2**20

# Eve, secret modulus: whole words the gcd rule needs at least. Five words
# give four differences and two terms, the fewest a gcd can combine. How
# many it needs in practice is counted on seeded keys in
# attacks/lcg_solve_test.py; a header holds 15 or 16.
MIN_SECRET_WORDS = 5

# Eve, public modulus: three words give the two differences that
# Delta_1 = alpha * Delta_0 (mod 2^32) needs. Delta_0 is odd, so the
# answer is unique; the other header words are left over as a check.
MIN_PUBLIC_WORDS = 3

# Eve, LFSR: bits beyond 2L that Berlekamp-Massey must have seen before
# she trusts the register it found. Step 6 prints the shortest register
# of a hash-counter header, which sits near 256 of 512 bits, far above the
# 224 at which a register is accepted; every LFSR of the lab's lengths is
# accepted from its header (make e2e runs each length).
BM_MARGIN_BITS = 64

# Eve, disk: how many bytes at the end of an image she treats as keystream.
# A tar archive ends with at least two 512-byte blocks of zeros, and
# anything XORed with zeros is the keystream itself, so the last 1,024
# bytes are the part of the keystream she can rely on for any archive.
# (The lab's own archive has a longer zero tail, but that is a fact about
# this folder, not about the format.) 1,024 bytes solved every
# secret-modulus LCG and every LFSR length exactly in my runs; `make
# break-disk` shows it for the keys of each seed.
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
# register is computed for, and how far from half of them it may lie. In
# my runs the shortest register for 4,096 bits of this keystream stayed
# within a handful of 2,048 (`make verify` prints it); the band is several
# times that, so chance does not trip it and a register-like keystream
# (whose length would be far from 2,048) still does.
CONTROL_BITS = 4096
CONTROL_TOLERANCE = 16
