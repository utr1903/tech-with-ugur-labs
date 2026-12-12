# The mathematics of part 1

This is the formal side of the lab: for every cipher and attack in the
[README](README.md), a definition, the formula, and a worked example with
numbers small enough to check by hand. The numbers are the same ones the unit
tests pin down (in the `*_test.py` files next to each module), or real output
from my seed-1 run, so the document, the tests and the lab agree.

## Notation

The notation table is shared across the series: later parts reuse these
symbols with the same meaning and add to the list.

| Symbol | Meaning |
| --- | --- |
| $n$ | alphabet size: 26 for letters, 256 for bytes |
| $\mathbb{Z}_n$ | the symbols $0, 1, \dots, n-1$, with arithmetic mod $n$; letters are A = 0, B = 1, …, Z = 25 |
| $a \bmod n$ | the remainder of $a$ divided by $n$, always in $0, \dots, n-1$ |
| $m$, $m_i$ | the plaintext and its symbol at position $i$, counting from 0 |
| $c$, $c_i$ | the ciphertext and its symbol at position $i$ |
| $k$ | the key: one shift, or a sequence $k = (k_0, \dots, k_{L-1})$ |
| $L$ | the key length (period) of a repeating key |
| $\pi$, $\pi^{-1}$ | a substitution key, a permutation of $\mathbb{Z}_{26}$, and its inverse |
| $S_{26}$ | the set of all $26!$ permutations of $\mathbb{Z}_{26}$ |
| $E_k$, $D_k$ | encryption and decryption under the key $k$ (functions, so not the redundancy $D$) |
| $x$, $y$ | a single plaintext symbol and a single ciphertext symbol |
| $\mathcal{P}$, $\mathcal{C}$, $\mathcal{K}$ | the sets of plaintexts, ciphertexts and keys |
| $N$ | the number of letters in a text |
| $n_i$ | how often symbol $i$ occurs in a text |
| $p_i$ | the probability of letter $i$ in English |
| $O_i$, $E_i$ | observed and expected count of letter $i$, with $E_i = N p_i$ (an index $i$, so not the function $E_k$) |
| $\chi^2$ | the chi-squared distance between observed and expected counts |
| $\kappa$ | the index of coincidence (IC) of a text; $\kappa_{\mathrm{plain}}$ is that of the plaintext |
| $d$ | the distance between two repeats of the same letters |
| $a \mid b$ | $a$ divides $b$ |
| $g_j$, $p(g)$, $F$ | the n-grams (groups of consecutive letters) of a text, the probability of n-gram $g$ in English, and the fitness score |
| $q_i$ | how often a guessed plaintext uses letter $i$ |
| $\hat{k}$, $\hat{\pi}$ | the attacker's estimate of a key |
| $\Pr[\cdot]$, $\mathbb{E}[\cdot]$ | probability and expected value |
| $\gcd$ | greatest common divisor |
| $H(\mathcal{K})$, $D$, $U$ | the key entropy in bits, the redundancy of English per letter ($D$ without a subscript, so not the function $D_k$), the unicity distance |
| $M$, $C$ | plaintext and ciphertext as random variables (for perfect secrecy) |

## 1. Cryptosystems

**Definition.** A cryptosystem is a tuple
$(\mathcal{P}, \mathcal{C}, \mathcal{K}, E, D)$: a set of plaintexts, a set of
ciphertexts, a set of keys, and for every key
$k \in \mathcal{K}$ an encryption function $E_k : \mathcal{P} \to \mathcal{C}$
and a decryption function $D_k : \mathcal{C} \to \mathcal{P}$. Letters are
identified with $\mathbb{Z}_{26}$ (A = 0, …, Z = 25) and bytes with
$\mathbb{Z}_{256}$.

**Formula.** Decryption must undo encryption, for every key and every message:

```math
D_k\bigl(E_k(m)\bigr) = m \quad\text{for all } k \in \mathcal{K},\ m \in \mathcal{P}
```

Kerckhoffs's principle adds a design rule: the security must rest on $k$
alone. Everything else, the algorithm, the alphabet, the sector size of the
disk, the tar format, is assumed public. In the lab Eve knows all of it.

**Worked example.** The letters of `LEMON` are the symbols $(11, 4, 12, 14, 13)$,
and `AZ` is $(0, 25)$. Every cipher below works on these numbers, never on
characters.

## 2. Caesar, a shift

**Definition.** The key is one symbol $k \in \mathbb{Z}_n$, and every symbol
moves $k$ places round the circle of $n$ symbols.

**Formula.**

```math
E_k(x) = (x + k) \bmod n, \qquad D_k(y) = (y - k) \bmod n, \qquad |\mathcal{K}| = n
```

**Worked example.** With $k = 13$ over $n = 26$, the shift is ROT13:
`ATTACKATDAWN` encrypts to `NGGNPXNGQNJA`. Take the first letter, A = 0:
$(0 + 13) \bmod 26 = 13$ = N. Take T = 19: $(19 + 13) \bmod 26 = 32 - 26 = 6$ = G.
Decrypting G: $(6 - 13) \bmod 26 = -7 \bmod 26 = 19$ = T. Shifting by 13 twice
is a shift by 26, the identity, which is why ROT13 is its own inverse. With
26 keys, $|\mathcal{K}| = 26$: an attacker can try them all.

## 3. Substitution, a permutation

**Definition.** The key is a permutation $\pi$ of $\mathbb{Z}_{26}$, that is a
one-to-one table from letters to letters. The set of all permutations is
written $S_{26}$.

**Formula.**

```math
E_\pi(x) = \pi(x), \qquad D_\pi(y) = \pi^{-1}(y), \qquad |\mathcal{K}| = 26! \approx 2^{88.4}
```

**Worked example.** Take the reversed alphabet, $\pi(x) = 25 - x$. Then
`ABC` = $(0, 1, 2)$ encrypts to $(25, 24, 23)$ = `ZYX`, and since this $\pi$ is
its own inverse, `ZYX` decrypts back to `ABC`. The number of keys is

```math
26! = 403\,291\,461\,126\,605\,635\,584\,000\,000 \approx 4.03 \times 10^{26}, \qquad \log_2 26! \approx 88.4
```

Every Caesar key is also a substitution key ($\pi(x) = (x + k) \bmod 26$), so
Caesar is a special case with only 26 of the $26!$ tables.

## 4. A repeating key

**Definition.** The Vigenère cipher. The key is a sequence
$k = (k_0, \dots, k_{L-1})$ of $L$ symbols. Position $i$ is shifted by key
symbol $i \bmod L$, so the key repeats every $L$ positions. In the lab every
message starts again at key position 0.

**Formula.**

```math
c_i = (m_i + k_{i \bmod L}) \bmod n, \qquad m_i = (c_i - k_{i \bmod L}) \bmod n
```

With $L = 1$ this is the shift of section 2. With $L$ as long as the message it
is the one-time pad of section 12.

**Worked example.** The textbook pair: plaintext `ATTACKATDAWN`, key `LEMON`
($L = 5$), ciphertext `LXFOPVEFRNHR`. The first six letters:

| $i$ | $m_i$ | $i \bmod 5$ | $k_{i \bmod 5}$ | $m_i + k_{i \bmod 5}$ | $c_i$ |
| --- | --- | --- | --- | --- | --- |
| 0 | A = 0 | 0 | L = 11 | 11 | 11 = L |
| 1 | T = 19 | 1 | E = 4 | 23 | 23 = X |
| 2 | T = 19 | 2 | M = 12 | 31 | 31 − 26 = 5 = F |
| 3 | A = 0 | 3 | O = 14 | 14 | 14 = O |
| 4 | C = 2 | 4 | N = 13 | 15 | 15 = P |
| 5 | K = 10 | 0 | L = 11 | 21 | 21 = V |

At $i = 5$ the key starts over at `L`. The two `T`s at positions 1 and 2
became different letters, X and F, which is the whole point of the cipher.

## 5. The chi-squared statistic

**Definition.** For a candidate plaintext of $N$ letters, let $O_i$ be the
observed count of letter $i$ and $E_i = N p_i$ the count English would lead us
to expect. The chi-squared statistic measures how far the observed counts are
from the expected ones; 0 means a perfect fit.

**Formula.** The shift attack decrypts under every key and keeps the one with
the smallest distance:

```math
\chi^2 = \sum_{i} \frac{(O_i - E_i)^2}{E_i}, \qquad \hat{k} = \arg\min_{k} \chi^2\bigl(D_k(c)\bigr)
```

**Worked example.** A two-letter alphabet with $p = (0.5, 0.5)$ and observed
counts $O = (3, 1)$. Then $N = 4$, $E = (2, 2)$ and

```math
\chi^2 = \frac{(3 - 2)^2}{2} + \frac{(1 - 2)^2}{2} = 0.5 + 0.5 = 1.0
```

Counts $(2, 6)$ against $p = (0.25, 0.75)$ give $E = (2, 6)$ exactly, so
$\chi^2 = 0$. In my seed-1 run of `make break-caesar`, the right shift scored
$\chi^2 = 27.6$ over 4000 letters and the best wrong shift 9911.3.

## 6. Index of coincidence

**Definition.** The index of coincidence $\kappa$ of a text is the probability
that two letters drawn from it at two different positions, without
replacement, are the same letter.

**Formula.** There are $N(N-1)$ ordered pairs of distinct positions, and
$n_i(n_i - 1)$ of them hold letter $i$ twice:

```math
\kappa = \frac{\sum_{i} n_i (n_i - 1)}{N (N - 1)}
```

It is about $0.067$ for English (the lab's statistics text measures $0.0654$) and
$1/26 \approx 0.038$ for uniformly random letters.

**Worked example.** `AABBC` has $N = 5$ and counts $n_A = 2$, $n_B = 2$,
$n_C = 1$:

```math
\kappa = \frac{2 \cdot 1 + 2 \cdot 1 + 1 \cdot 0}{5 \cdot 4} = \frac{4}{20} = 0.2
```

**Proof that a substitution leaves $\kappa$ unchanged.** Let $c = E_\pi(m)$
for any permutation $\pi$ of $\mathbb{Z}_{26}$, and write $n^{m}_{i}$ and
$n^{c}_{i}$ for the counts of letter $i$ in $m$ and in $c$.

1. Every occurrence of letter $i$ in $m$ becomes an occurrence of $\pi(i)$ in
   $c$, and nothing else becomes $\pi(i)$, because $\pi$ is one-to-one. So the
   counts of the ciphertext are the counts of the plaintext, relabelled:
   $n^{c}_{\pi(i)} = n^{m}_{i}$ for every $i$.
2. The length does not change: both texts have $N$ letters.
3. As $i$ runs over all 26 letters, $\pi(i)$ also runs over all 26 letters,
   each exactly once (again because $\pi$ is a permutation). So the numerator
   for $c$ is the same sum, taken in a different order:

```math
\sum_{j} n^{c}_{j}\bigl(n^{c}_{j} - 1\bigr) = \sum_{i} n^{c}_{\pi(i)}\bigl(n^{c}_{\pi(i)} - 1\bigr) = \sum_{i} n^{m}_{i}\bigl(n^{m}_{i} - 1\bigr)
```

4. Same numerator, same denominator $N(N-1)$, hence $\kappa(c) = \kappa(m)$. ∎

The formula is a symmetric function of the counts: it does not care which
letter has which count. A Caesar shift is the special case
$\pi(x) = (x + k) \bmod 26$. The lab checks this exactly: in my run,
`theory-caesar-index` reported 0.064574 for both plaintext and ciphertext, and
`theory-substitution-index` 0.064172 for both. This invariance is why $\kappa$
exposes the Vigenère key length: each column of a Vigenère ciphertext, taken
at the right $L$, is a shift of English, so it keeps English's $\kappa$.

## 7. Expected index of a period-L cipher

**Definition.** Encrypt a plaintext of $N$ letters, with index
$\kappa_{\mathrm{plain}}$, under a Vigenère key of length $L$ whose letters are
independent and uniformly random. What index should the ciphertext have, on
average over keys?

**Formula.** Split the $N(N-1)$ ordered pairs of positions in two. A pair whose
positions are a multiple of $L$ apart shares a key position, so it matches
exactly when the plaintext letters match, with probability
$\kappa_{\mathrm{plain}}$; there are $N(N - L)/L$ such pairs (when $L$ divides
$N$). Any other pair uses two independent key letters, and matches with
probability $1/n$; there are $N(N-1) - N(N-L)/L = N^2 (L-1)/L$ of them.
Dividing by $N(N-1)$:

```math
\mathbb{E}[\kappa] \approx \frac{N - L}{L (N - 1)}\,\kappa_{\mathrm{plain}} + \frac{(L - 1)\,N}{L (N - 1)} \cdot \frac{1}{n}
```

At $L = 1$ this is $\kappa_{\mathrm{plain}}$; as $L$ grows it falls towards
$1/n$. The formula is exact, on average over keys, only when $L$ divides $N$;
otherwise the same-key pair count is approximate, and so is the result.
`make verify` measures it for $L = 1, 2, 4, 8, 16$, averaging 32 random
keys per length, and requires the measurement within 0.006 of the formula.

**Worked example.** The hand example the tests pin down: $N = 5$, $L = 2$,
$\kappa_{\mathrm{plain}} = 0.1$, $n = 4$. It only exercises the arithmetic:
$L = 2$ does not divide $N = 5$, so the pair count is not exact here.

```math
\frac{5 - 2}{2 \cdot 4} \cdot 0.1 + \frac{1 \cdot 5}{2 \cdot 4} \cdot \frac{1}{4} = 0.0375 + 0.15625 = 0.19375
```

A realistic one: $N = 4000$, $L = 5$, $\kappa_{\mathrm{plain}} = 0.0667$,
$n = 26$ gives $0.19980 \cdot 0.0667 + 0.80020 \cdot 0.03846 \approx 0.0441$.
These are the seed-1 Vigenère session's values: 4000 letters, a key of length
5, and 0.0667 is the index of that session's own plaintext (the
`theory-index-period-1` line of `make verify`). The statistics corpus
measures 0.0654; these 4000 letters, twenty messages drawn from the other part
of the book, measure a little higher.
`make break-vigenere` measured 0.0447 for the ciphertext as a whole (its row
for length 1). The formula is an average over all keys of length 5, and any
one key sits a little off it. AURAM, $(0, 20, 17, 0, 12)$, repeats A, so two
of its columns share a shift and pairs across them match at the English rate,
which pushes the index up; the other column pairs and this particular
plaintext move it a little too. The gap, 0.0006, is under 2% of the predicted
0.0441. The verifier's 0.006 tolerance is for the mean of 32 keys at lengths
1, 2, 4, 8 and 16, not for one key, so it is not the yardstick here.

## 8. Kasiski examination

**Definition.** If a sequence of plaintext letters repeats at a distance $d$
and $L \mid d$, both copies meet the same key letters, so the ciphertext
repeats too. Conversely, a repeated run of three or more ciphertext letters is
most likely such a repeat, which suggests $L \mid d$.

**Formula.** For the distances $d_1, d_2, \dots$ between genuine repeats:

```math
L \mid d_j \ \text{for every } j \quad\Longrightarrow\quad L \mid \gcd(d_1, d_2, \dots)
```

**Worked example.** In `ABCXXABCYYYABC` the run `ABC` starts at positions 0,
5 and 11, giving the distances $5$, $6$ and $11$. Their greatest common
divisor is $\gcd(5, 6, 11) = 1$, and so is the gcd of any two of them. If all
three were genuine repeats of one key, $L$ would have to divide 1, so here at
least one repeat must be a coincidence. Real ciphertext always contains such
chance repeats, and one of them is enough to drag the gcd down to 1. That is
why the lab does not take the gcd: it counts, for each candidate $L$, how many
distances $L$ divides. For the distances $6, 9, 12$ and $L = 1, \dots, 6$ the
counts are $3, 2, 3, 1, 0, 2$: 3 divides all three, 2 divides 6 and 12, and 1
divides everything (which is why length 1 always tops the lab's Kasiski
column). The lab shows these counts beside the index of coincidence as a
second opinion; the index decides.

## 9. N-gram fitness

**Definition.** An n-gram is a run of consecutive letters of a fixed length
(the lab uses length 4, quadgrams; the "n" in the name is not the alphabet
size). From the statistics corpus the lab learns $p(g)$, the
share of all n-gram windows that equal $g$. The fitness of a candidate
plaintext is the log-probability of its windows $g_j$ under that model; an
n-gram never seen in the corpus gets a small floor value instead of
$\log 0 = -\infty$.

**Formula.** The hill climber searches $S_{26}$ for the key whose decryption is
fittest, swapping two images of the key at a time and keeping a swap only if
$F$ rises:

```math
F(m) = \sum_{j} \log p(g_j), \qquad \hat{\pi} = \arg\max_{\pi \in S_{26}} F\bigl(D_\pi(c)\bigr)
```

**Worked example.** Learn bigrams (length 2) from `ABAB`: the windows are
`AB`, `BA`, `AB`, so $p(\mathrm{AB}) = 2/3$ and $p(\mathrm{BA}) = 1/3$. The
text `ABA` has the windows `AB` and `BA`:

```math
F(\mathrm{ABA}) = \log\tfrac{2}{3} + \log\tfrac{1}{3} \approx -0.405 - 1.099 = -1.504
```

An unseen bigram such as `CC` scores the floor $\log(0.01/3) \approx -5.704$,
below every bigram that was seen (natural logarithms throughout).

## 10. Known plaintext on the disk

**Definition.** A known-plaintext attack is one where the attacker knows some
plaintext symbols $m_i$ at known positions, together with the ciphertext. On
the disk the tar format supplies them: an archive ends in blocks of zero bytes
(and the lab's 10240-byte archive ends in many), and its first header holds
the bytes `ustar` and a zero byte at offset 257.

**Formula.** For any position where $m_i$ is known, the shift equation solves
for the key, and on a zero byte the key is the ciphertext itself:

```math
k = (c_i - m_i) \bmod 256, \qquad m_i = 0 \;\Longrightarrow\; k = c_i
```

For the Vigenère image the same holds per position, $k_{i \bmod L} = c_i$ on
zeros; because the key restarts at every 512-byte sector, the last sector reads
$k_0, k_1, \dots, k_{L-1}, k_0, \dots$, and its smallest period is $L$.

**Worked example.** From my seed-1 run (read from the image file): the last
byte of `disk-shift.img` is $c = 176$ (`b0`), so $k = (176 - 0) \bmod 256 = 176$,
the key `make break-disk` printed. The check: the six bytes at offset 257 of
the image are $(37, 35, 36, 17, 34, 176)$, and decrypting them gives
$(37 - 176) \bmod 256 = 117$ = `u`, $(35 - 176) \bmod 256 = 115$ = `s`, then
`t`, `a`, `r` and $(176 - 176) \bmod 256 = 0$: `ustar` and the zero byte.
The last sector of `disk-vigenere.img` begins
`d80e71e0fd77b07670eb94 d80e71e0fd77b07670eb94 d8…`, an 11-byte key repeated.

## 11. Unicity distance

**Definition.** The unicity distance is roughly the length of ciphertext at
which only one key still gives a meaningful plaintext, so the key is
determined in principle. It compares the uncertainty of the key with the
redundancy of the language: English uses about 1.5 bits of information per
letter, out of the $\log_2 26 \approx 4.7$ bits a letter could carry, so each
letter carries $D \approx 3.2$ bits of redundancy that an attacker can check.

**Formula.**

```math
U = \frac{H(\mathcal{K})}{D}
```

**Worked example.** For substitution with a uniformly random key,
$H(\mathcal{K}) = \log_2 26! \approx 88.4$ bits, so

```math
U \approx \frac{88.4}{3.2} \approx 27.6 \approx 28 \text{ letters}
```

For Caesar, $H(\mathcal{K}) = \log_2 26 \approx 4.7$ bits and $U \approx 1.5$
letters; for a Vigenère key of length 5, $5 \log_2 26 \approx 23.5$ bits and
$U \approx 7.3$ letters. The unicity distance is a statement about information,
not about effort: it says when the answer is unique, not how to find it. The
lab's hill climber needs more letters than 28 to find it reliably (see the
traffic table in the README). The concept is due to C. E. Shannon,
"Communication Theory of Secrecy Systems", *Bell System Technical Journal*
28(4), 1949.

## 12. Perfect secrecy, the control case

**Definition.** A cryptosystem has perfect secrecy if seeing the ciphertext
changes nothing about what an attacker believes the plaintext is.

**Formula.** Shannon's condition, with $M$ and $C$ the plaintext and ciphertext
as random variables:

```math
\Pr[M = m \mid C = c] = \Pr[M = m] \quad\text{for all } m \in \mathcal{P},\ c \in \mathcal{C}
```

Shannon proved (in the paper cited above) that perfect secrecy needs at least
as many keys as messages, and that the one-time pad, which is the Vigenère
construction under three conditions, achieves it:

- **the key is as long as the message**, $L = N$, so no key position is
  reused within it;
- **the key is uniformly random**, every $k_i$ independent and uniform in
  $\mathbb{Z}_{26}$;
- **the key is used once**, for one message only.

The lab's control key meets the first and the third condition and only
approximates the second; see the limit at the end of this section.

The intuition: for any plaintext $m$ and any ciphertext $c$ of the same length
there is exactly one key that maps one to the other, $k_i = (c_i - m_i) \bmod 26$,
and every key is equally likely. So every plaintext explains the ciphertext
equally well. Drop any of the conditions and some plaintexts become more likely
than others: a shorter key brings back the columns of section 6, a biased key
brings back frequencies, and a reused key lets the two ciphertexts be combined
so that the key cancels out (part 2 of the series is about exactly that).

**Worked example.** The seed-1 control message has $N = 200$ letters and a key
of 200 letters. A truly random pad of that length ranges over $26^{200}$ keys,
one for every possible 200-letter plaintext. `make break-control` found no
length with English-like columns (the highest column index was 0.0442, against
the threshold of 0.058), and its best guess agreed with the true plaintext on
13 of 200 letters, 6.5%. Why not
$1/26 \approx 3.8\%$? Under a one-time pad the ciphertext is independent of the
plaintext, so any guess computed from it is too. If the guess uses letter $i$
with frequency $q_i$, it agrees with English plaintext at a rate of
$\sum_i p_i q_i$. A uniform guess, $q_i = 1/26$, gives exactly $1/26$. The
lab's guess is not uniform: chi-squared picks, per column, the shift that looks
most English, so $q$ leans towards E, T and A, the letters where $p$ is large,
and the sum comes out higher. For comparison, a guess with English frequencies
($q = p$) would agree at $\sum_i p_i^2 \approx \kappa \approx 6.5\%$. Over 300
further seeds the lab measured a mean of 5.3%. Either way the figure is a
property of English and of how the guess is built; the ciphertext contributed
nothing.

**A limit of this lab.** A real one-time pad needs true randomness. The lab
draws the pad from a generator seeded with the session seed, so that a run
repeats exactly: the key is pseudo-random, and with a seed the effective key
space is the seed space, not $26^{200}$. Eve is not given the seed and does
not attack the generator. The control case therefore shows what the
statistical attack cannot do against a key with no repetition; it is not a
claim that the lab's pad is perfectly secret. Drawing a key from a weak
generator is an attack surface of its own, which a later part of the series
takes up.
