"""Tuning constants for the attacks, each backed by a measurement.

Every value was measured on five different random seeds and accepted
only if it held on all five, so the lecture demos are repeatable.
Used by the attack steps of the lecture: step 2 (substitution), step 3
(Vigenere), step 5 (the control) and the checks of `make verify`.
"""

from __future__ import annotations

# Length of the letter groups scored when judging a decryption. Trigrams
# and quadgrams both reached at least 99.75% accuracy over 55 seeds;
# quadgrams are kept for the extra margin.
NGRAM_ORDER = 4

# Hill-climbing starts per substitution break. One restart (seeded from
# letter frequencies) already recovered every test key; 20 is a wide
# margin, and 20 restarts took 3 to 4 seconds per break.
RESTARTS = 20

# Ciphertext letters used while climbing. 1500 gave 100% accuracy on
# all five seeds.
CLIMB_LETTERS = 1500

# Messages captured in one session. 20 messages gave all the
# statistics the attacks needed.
MESSAGE_COUNT = 20

# Letters per message: 20 x 200 = 4000 letters per session, enough for
# the substitution and Vigenere breaks to succeed on every seed.
MESSAGE_LETTERS = 200

# Longest Vigenere key length the attack tries. Key lengths 5 to 12
# were recovered exactly, with the right length found, on all five seeds.
MAX_KEY_LENGTH = 20

# A column of the ciphertext counts as "English-like" at or above this
# index of coincidence. The correct length reached it on every test key.
# On the 200-letter control it was crossed by chance on 18 of seeds
# 1 to 1000, always at a length of 9 or more, whose columns hold 22
# letters or fewer; the rule below leaves 0 of 1000 confident.
COLUMN_IC_THRESHOLD = 0.058

# A key length is trusted only if each of its columns holds at least
# this many letters on average (total letters / L). An index measured on
# a dozen letters is noise: a few repeated letters push it over the
# threshold. Every Vigenere session has 4000 / 20 = 200 letters or more
# per column, so this only ever bites on short text such as the control.
MIN_COLUMN_LETTERS = 25

# The index of coincidence of English text, and how far a real sample may
# stray from it. Our corpus measured 0.0654 and 0.0652, and session
# plaintexts 0.0646 to 0.0677, all within 0.0667 +/- 0.005.
ENGLISH_IC = 0.0667
ENGLISH_IC_TOLERANCE = 0.005

# How far the measured index (the mean over 32 random keys) may sit from
# the formula prediction for key lengths 1, 2, 4, 8 and 16. Over seeds
# 1 to 200 the worst gap was 0.0017 (at length 2). 0.006 is kept so a
# healthy lab never fails by chance; it is a sanity bound on the
# formula, not a test that could tell length 8 from length 16.
IC_EXPERIMENT_TOLERANCE = 0.006

# Letters in the control message, a single message encrypted with a
# random key as long as itself and used once. 200 is one session message.
CONTROL_LETTERS = 200

# The control must stay unbreakable: its best guess may recover at most
# this share of letters. Measured maximum 0.055 on the five seeds and
# 0.120 over 300 further seeds (mean 0.053), so 0.15 is never exceeded
# by chance.
CONTROL_MAX_ACCURACY = 0.15

# The substitution break must recover at least this share of the
# plaintext letters; it reached 100% on all five seeds.
MIN_SUBSTITUTION_ACCURACY = 0.99
