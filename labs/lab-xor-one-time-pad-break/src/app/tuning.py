"""Tuning constants for the attacks, each backed by a measurement.

Every value was measured on five different random seeds and accepted
only if it held on all five, so the lecture demos are repeatable. Many
were also checked on about 200 further seeds. Used by the wire and disk
steps of the lecture (steps 1 and 3 to 5) and by the checks of
`make verify`.
"""

from __future__ import annotations

# Messages in one captured session. With 20 messages the column solve
# was right on 98.1% to 99.5% of bytes on all five seeds.
MESSAGE_COUNT = 20

# Shortest and longest message in bytes. Sessions of 20 such messages
# held 3452 to 3767 bytes on the five seeds; the longest column is
# covered by all 20 messages, the thinnest tail by only a few.
MESSAGE_SHORTEST = 120
MESSAGE_LONGEST = 240

# The column solve must recover at least this share of the bytes. The
# worst of the five seeds reached 0.9812 and the worst over 200 further
# seeds 0.9716, so 0.95 is never missed by chance.
MIN_COLUMN_ACCURACY = 0.95

# An n-gram or byte never seen is given this share of one occurrence, so
# it scores badly but not minus infinity. The key came out exact for
# every length with 0.001, 0.01, 0.1 and 1.0, so the value is not
# delicate; 0.01 is kept.
UNSEEN_SHARE = 0.01

# Bytes of pad the strict sender starts with. Alice sent 10 or 11
# messages and then refused on all five seeds (9 to 13, always
# refusing, over 200 further seeds): 8 messages of 240 bytes fit, but
# 20 messages of 120 bytes cannot.
STRICT_PAD_BYTES = 2048

# Known phrases tried by the crib-drag, in this order; the first one
# that occurs in exactly one of the first two messages is used. Each is
# 9 to 15 bytes long and is a name that recurs in the novel. A usable
# pair was found within 2 to 4 redraws on the five seeds and within 8
# over 200 further seeds.
CRIBS = (
    b" Elizabeth",
    b" Mr. Darcy",
    b" Mrs. Bennet",
    b" Bingley ",
    b" Lady Catherine",
    b" Wickham ",
    b" Miss Bennet",
    b" Longbourn",
    b" Pemberley",
    b" Mr. Bennet",
    b" Netherfield",
)

# A crib shorter than this is not dragged: shorter phrases fit too many
# wrong offsets. At 9 bytes the true offset ranked first and revealed
# the other message's bytes on all 205 seeds tried.
MIN_CRIB_BYTES = 9

# Length of the byte groups scored when ranking crib offsets. Orders 2,
# 3 and 4 all ranked the true offset first on 205 of 205 seeds; order 3
# left the clearest gap to the runner-up (0.267 in log-probability,
# against 0.155 for order 4), so it is kept.
CRIB_NGRAM_ORDER = 3

# Key lengths the repeating-key attack tries. Every length from 8 to 40
# was recovered exactly, key and padding key included, on five seeds
# (165 disk images) and on 200 further seeds (6600 images).
REPEAT_LENGTHS = range(8, 41)

# Largest shift tried when comparing the image with itself. 80 covered
# every length above with room to spare on the same images.
MAX_SHIFT = 80

# Extra bits per byte a shift must add to the minimum before it is
# rejected as a non-multiple of the key length. A true multiple sat at
# most 0.0177 above the minimum over 200 further seeds; the nearest
# non-multiple sat 0.69 above it. 0.05 separates them.
LENGTH_MARGIN = 0.05

# A key length is reported as confident only if the average Hamming
# distance at its multiples is below this many bits per byte. Real
# images measured 2.296 to 2.352; an image under a one-time pad never
# fell below 3.968 on 200 further seeds, so it is never called
# confident.
CONFIDENT_DISTANCE = 3.3

# The control (every message under its own fresh pad) passes only if
# the column solve recovered at most this share of bytes.
# The highest measured was 0.027 over 200 further seeds, which is
# chance agreement, so 0.10 is never exceeded by luck.
CONTROL_MAX_ACCURACY = 0.10

# How far the mean Hamming distance may stray from its prediction, in
# bits per byte: sum_b 2 p_b (1 - p_b) at shifts that are multiples of
# L, 4 at the others. Averaged over the shifts and 32 random keys, on
# the twenty messages of seeds 1 to 200, the worst gap at multiples was
# 0.052 (L = 32) and at the other shifts 0.169 (L = 4, where each key
# offers only four distinct byte differences). Twice the worst would be
# 0.34; the value is capped at 0.3 so that the two predictions, about
# 2.65 and 4, stay more than twice the tolerance apart (1.31 at least).
HAMMING_TOLERANCE = 0.3

# Bytes of prose in the disk image. The file is 20,011 bytes; 11,979
# bytes still recovered the key, 8,068 did not.
PROSE_BYTES = 20011

# Bytes of pad the disk is sealed with. The first and second archives
# are both 30,720 bytes, so 65,536 covers either with room to spare.
DISK_PAD_BYTES = 65536
