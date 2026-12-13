# The mathematics of part 2

This is the formal side of the lab: for every idea and attack in the
[README](README.md), a definition, the formula, and a worked example with
numbers small enough to check by hand. The hand examples of sections 7, 8, 9,
13 and 15 are pinned by unit tests with exactly these bytes, and other
examples reuse numbers a test pins (in the `*_test.py` file next to each
module); the remaining numbers are real output from my seed-1 run. Two proofs are written out in
full: that the one-time pad is perfectly secret, and that perfect secrecy needs
at least as many keys as messages.

## Notation

The notation table is shared across the series. The rows up to $M$, $C$ are
part 1's, unchanged; the rows after them are new in this part. A symbol keeps
its meaning in every part.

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
| $K$; $\Pr[A \mid B]$ | the key as a random variable, beside $M$ and $C$; the probability of $A$ given that $B$ happened |
| $\mathcal{M}$ | the messages that can be sent: every $m \in \mathcal{P}$ with $\Pr[M = m] > 0$ |
| $\lvert \mathcal{K} \rvert$ | the number of elements of a set, here the number of keys |
| $\oplus$ | XOR: $0 \oplus 0 = 1 \oplus 1 = 0$ and $0 \oplus 1 = 1 \oplus 0 = 1$; on bytes and byte strings, bit by bit |
| $\mathbb{F}_2$ | the two bits $0, 1$ with $\oplus$ as their addition (the same as $\mathbb{Z}_2$) |
| $\mathbb{F}_2^8$, $\mathbb{F}_2^{8N}$ | bytes and strings of $N$ bytes, seen as vectors of 8 and $8N$ bits; a byte is also a number in $\mathbb{Z}_{256}$ |
| $c_1, \dots, c_t$ and $c_{r,j}$ | $t$ whole ciphertexts under one pad, numbered from 1, and byte $j$ of ciphertext $r$; the same for $m_1, m_2$ and $m_{r,j}$ (a number from 1 names a whole message, so not the symbol at position $i$) |
| $w$, $\ell$ | a crib, a phrase guessed to occur in a message, and its length in bytes |
| $u$, $z$ | byte strings of any length (where $x$, $y$ are single bytes) |
| $u[a, b)$ | bytes $a$ to $b - 1$ of the byte string $u$ |
| $v$, $\arg\max_v f(v)$ | a candidate value for one key byte, and the $v$ at which $f(v)$ is largest |
| $p(x)$ | the probability of byte $x$ in English text, the n-gram $p(g)$ for single bytes |
| $q_x$ | how often a guessed plaintext uses byte $x$ (part 1's $q_i$, for bytes) |
| $\mathrm{wt}(u)$ | the weight of $u$: how many of its bits are 1 |
| $d_H(u, z)$ | the Hamming distance $\mathrm{wt}(u \oplus z)$: in how many bits $u$ and $z$ differ |
| $s$ | a shift: how far a text is moved against itself |
| $b$, $p_b$ | a bit position 0 to 7 within a byte, and the probability that bit $b$ of an English byte is 1 (an index $b$ for a bit, so not $p_i$ of a letter) |
| $k'$, $m'$ | a decoy key and the decoy message it turns a ciphertext into |
| $\tilde{m}$ | a second message, compared with $m$ |
| $\delta$ | a difference an attacker XORs into a ciphertext |

In this part $N$ counts bytes rather than letters, bytes are written in
hexadecimal with a `0x` prefix (0x20 is the space, 32), $\log$ is the
natural logarithm, and the redundancy $D$ is counted per byte instead of per
letter.

## 1. XOR as addition of bits

**Definition.** $\mathbb{F}_2$ is the set $\lbrace 0, 1 \rbrace$ with addition mod 2,
written $\oplus$ and called XOR: the sum is 1 exactly when the two bits
differ. A byte is a vector of 8 bits, an element of $\mathbb{F}_2^8$, and a
string of $N$ bytes is an element of $\mathbb{F}_2^{8N}$; XOR of two strings of
equal length adds them bit by bit.

**Formula.** $(\mathbb{F}_2^{8N}, \oplus)$ is an abelian group in which every
element is its own inverse. For all bytes $x$, $y$, $k$ (and, position by
position, for strings of equal length):

```math
(x \oplus y) \oplus k = x \oplus (y \oplus k), \qquad x \oplus y = y \oplus x, \qquad x \oplus 0 = x, \qquad x \oplus x = 0
```

Together these give the one line the whole lab rests on:

```math
(m \oplus k) \oplus k = m \oplus (k \oplus k) = m \oplus 0 = m
```

**Worked example.** One byte: 0x77 (`w`) is 0111 0111 and 0x6e (`n`) is
0110 1110. Bit by bit:

```math
0111\,0111 \oplus 0110\,1110 = 0001\,1001 = \mathtt{0x19}
```

XOR 0x19 with 0x6e again and 0x77 comes back. On bytes, XOR is not addition
mod 256: $\mathtt{0x77} + \mathtt{0x6e} = 229$ but $\mathtt{0x77} \oplus \mathtt{0x6e} = 25$,
because XOR never carries. The tests in `src/app/xor/core_test.py` check the
four laws on random byte strings, and that XOR of two byte strings equals XOR
of the two big integers they spell.

## 2. The one-time pad

**Definition.** Messages, ciphertexts and keys are all strings of $N$ bytes.
The key, called the pad, is drawn uniformly at random, independent of the
message, and used for one message only.

**Formula.**

```math
\mathcal{P} = \mathcal{C} = \mathcal{K} = \mathbb{F}_2^{8N}, \qquad E_k(m) = m \oplus k, \qquad D_k(c) = c \oplus k, \qquad \lvert \mathcal{K} \rvert = 2^{8N}
```

Decryption works by section 1: $D_k(E_k(m)) = (m \oplus k) \oplus k = m$.

**Worked example.** The published fixed-XOR vector that
`src/app/xor/core_test.py` pins down: the message `hit the bull's eye`
(`686974207468652062756c6c277320657965`) under the pad
`1c0111001f010100061a024b53535009181c` gives

```text
746865206b696420646f6e277420706c6179
```

which, read as text, happens to be `the kid don't play`. The first byte by
hand: $\mathtt{0x68} \oplus \mathtt{0x1c} = 0110\thinspace 1000 \oplus 0001\thinspace 1100 = 0111\thinspace 0100 = \mathtt{0x74}$, `t`.
This is also the decoy of the README's step 1 in miniature: whoever holds this
ciphertext cannot tell whether the message was `hit the bull's eye` under the
pad above or `the kid don't play` under the pad of all zeros, or any other
18-byte message under the pad $k' = c \oplus m'$.

## 3. Perfect secrecy

**Definition.** Let the message $M$ and the key $K$ be independent random
variables, and $C = E_K(M)$ the ciphertext. A cipher is perfectly secret if
seeing the ciphertext changes nothing about what is known of the message.

**Formula.** Shannon's condition:

```math
\Pr[M = m \mid C = c] = \Pr[M = m] \quad\text{for all } m \in \mathcal{P} \text{ and all } c \in \mathcal{C} \text{ with } \Pr[C = c] > 0
```

An equivalent form: every message is equally likely to produce each
ciphertext,

```math
\Pr[C = c \mid M = m] = \Pr[C = c \mid M = \tilde{m}] \quad\text{for all } m, \tilde{m} \in \mathcal{M} \text{ and all } c \in \mathcal{C}
```

Why they are equivalent: if $\Pr[C = c \mid M = m]$ is the same number for
every $m \in \mathcal{M}$, then by the law of total probability that number is
$\Pr[C = c]$, and Bayes' rule gives

```math
\Pr[M = m \mid C = c] = \frac{\Pr[C = c \mid M = m]\, \Pr[M = m]}{\Pr[C = c]} = \Pr[M = m]
```

Conversely, if the posterior equals the prior, the same rule read backwards
gives $\Pr[C = c \mid M = m] = \Pr[C = c]$ for every $m \in \mathcal{M}$, the
same for all of them.

**Worked example.** One-bit messages, the numbers of
`test_posterior_matches_bayes_by_hand` in `src/app/secrecy/counting_test.py`:
$\Pr[M = 0] = 1/4$, $\Pr[M = 1] = 3/4$, and a key uniform on $\lbrace 0, 1 \rbrace$. The
ciphertext $c = 1$ comes from $m = 1$ with $k = 0$ or from $m = 0$ with
$k = 1$:

```math
\Pr[C = 1] = \tfrac{3}{4} \cdot \tfrac{1}{2} + \tfrac{1}{4} \cdot \tfrac{1}{2} = \tfrac{1}{2}, \qquad \Pr[M = 1 \mid C = 1] = \frac{\tfrac{3}{4} \cdot \tfrac{1}{2}}{\tfrac{1}{2}} = \tfrac{3}{4} = \Pr[M = 1]
```

Unchanged. Now take the key space $\lbrace 0 \rbrace$, a single key: then $C = M$, and
$\Pr[M = 1 \mid C = 1] = 1$. One key for two messages, and the ciphertext
gives the message away.

## 4. The one-time pad is perfectly secret

**Claim.** If $K$ is uniform on $\mathbb{F}_2^{8N}$ and independent of $M$,
then $C = M \oplus K$ satisfies Shannon's condition, whatever the distribution
of $M$.

**Proof.**

1. Fix $m$ and $c$. Given $M = m$, the ciphertext is $c$ exactly when
   $m \oplus K = c$, which by section 1 is exactly when $K = m \oplus c$.
   Because $K$ is independent of $M$, conditioning on $M = m$ does not change
   the distribution of $K$:

```math
\Pr[C = c \mid M = m] = \Pr[K = m \oplus c \mid M = m] = \Pr[K = m \oplus c] = 2^{-8N}
```

2. This value does not depend on $m$. By the law of total probability,

```math
\Pr[C = c] = \sum_{m} \Pr[C = c \mid M = m]\, \Pr[M = m] = 2^{-8N} \sum_{m} \Pr[M = m] = 2^{-8N} > 0
```

3. Bayes' rule, with step 1 in the numerator and step 2 in the denominator:

```math
\Pr[M = m \mid C = c] = \frac{2^{-8N}\, \Pr[M = m]}{2^{-8N}} = \Pr[M = m]
```

for every $m$ and every $c$. ∎

Only step 1 uses an assumption: that $K$ is independent of $M$ and uniform,
so that every value $m \oplus c$ has the same probability. The pad must be
uniform, and it must be used once. A second message may well be independent
of the first ciphertext, but its key is not: it is the key of $c_1$, so $c_2$
is no longer independent of what Eve already holds, and
$c_1 \oplus c_2 = m_1 \oplus m_2$ (section 7).

**What this proves, and what it does not.** The proof is about a key that is
truly uniform. The lab's pads come from the operating system's random
generator (Python's `secrets`), which is computationally strong, meaning no
one knows a feasible way to predict it, but is a deterministic algorithm fed
with collected entropy, not the uniform random variable of the proof. So the
lab does not prove that its running channel is unbreakable. Perfect secrecy is
shown where it can be shown exactly: by the counting of `make proof`
(section 6), every case of one-byte messages, which works with the uniform key of the theorem and exact
fractions. The running system shows something weaker and still worth seeing:
that the lab's attacks find nothing when every pad byte is used once.

## 5. The price: at least as many keys as messages

**Claim.** If a cipher is perfectly secret, then
$\lvert \mathcal{K} \rvert \ge \lvert \mathcal{M} \rvert$.

**Proof.**

1. Take a ciphertext $c$ with $\Pr[C = c] > 0$.
2. If $\Pr[M = m, C = c] > 0$, then $c = E_k(m)$ for some key $k$, and since
   decryption undoes encryption, $m = D_k(c)$. So every message that $c$ can
   come from lies in the set

```math
\lbrace D_k(c) : k \in \mathcal{K} \rbrace, \quad\text{which has at most } \lvert \mathcal{K} \rvert \text{ elements}
```

   because each key contributes at most one element.
3. Suppose $\lvert \mathcal{K} \rvert < \lvert \mathcal{M} \rvert$. Then that
   set cannot hold all of $\mathcal{M}$: some message $m \in \mathcal{M}$ lies
   outside it. By step 2, $\Pr[M = m, C = c] = 0$, hence

```math
\Pr[M = m \mid C = c] = 0 < \Pr[M = m]
```

   the last inequality because $m \in \mathcal{M}$.
4. That contradicts perfect secrecy, so $\lvert \mathcal{K} \rvert \ge \lvert \mathcal{M} \rvert$. ∎

If the messages are all strings of $N$ bytes with any probability above zero,
$\lvert \mathcal{M} \rvert = 2^{8N}$ and the key needs at least $8N$ bits:
as long as the message. For a channel that is to carry everything ever sent,
the key is as long as everything ever sent. The one-time pad meets the bound
exactly, which is why it is both perfect and impractical.

**Worked example.** Two-byte messages under a key of one byte used for both
bytes: $\lvert \mathcal{K} \rvert = 256 < 65536 = \lvert \mathcal{M} \rvert$ if
every two-byte message is possible. Write $c[0]$ and $c[1]$ for the two
bytes of the ciphertext $c$. The set of possible messages

```math
\lbrace (c[0] \oplus k, c[1] \oplus k) : k \in \mathbb{Z}_{256} \rbrace
```

has exactly 256 elements (different $k$ give different first bytes): 256 is
the number `two_byte_consistent` returns for each of the ciphertexts in
`src/app/secrecy/counting_test.py`, and the last line of `make proof`. So
$65536 - 256 = 65280$ messages are ruled out by every ciphertext. The 256
survivors are exactly the messages with $m[0] \oplus m[1] = c[0] \oplus c[1]$:
the key cancels between the two bytes, the same cancellation as key reuse in
section 7.

## 6. What `make proof` counts

**Definition.** The step checks Shannon's condition exhaustively for one-byte
messages. The prior is the byte distribution of the lab's statistics text
(547,671 bytes after collapsing whitespace): 76 byte values occur, 180 never
do. For every $m$ and every $c$ with $\Pr[C = c] > 0$ it computes the
posterior with Python's exact fractions and compares it with the prior, under
two key spaces, each with a uniform key: all 256 bytes, and the 128 bytes
whose lowest bit is 0.

**Formula.** For a key uniform on a set $\mathcal{K}$,

```math
\Pr[C = c] = \frac{1}{\lvert \mathcal{K} \rvert} \sum_{m \,:\, m \oplus c \in \mathcal{K}} \Pr[M = m], \qquad \Pr[M = m \mid C = c] = \frac{\Pr[M = m] / \lvert \mathcal{K} \rvert}{\Pr[C = c]} \ \text{if } m \oplus c \in \mathcal{K}, \text{ else } 0
```

With all 256 keys every $m \oplus c$ is a key, $\Pr[C = c] = 1/256$, and the
posterior is the prior: 65536 of 65536 pairs equal. With the 128 keys whose
lowest bit is 0, $m \oplus c$ is a key exactly when $m$ and $c$ have the same
lowest bit. Writing $\Pr[\text{low bit of } M = c \bmod 2]$ for the
probability that a message has the lowest bit of $c$,

```math
\Pr[M = m \mid C = c] = \frac{\Pr[M = m]}{\Pr[\text{low bit of } M = c \bmod 2]} \ \text{if } m \bmod 2 = c \bmod 2, \text{ else } 0
```

A pair stays equal only if $\Pr[M = m] = 0$, because both parities occur in
English and so the denominator is below 1. That leaves the 180 byte values
that never occur, for every one of the 256 ciphertexts: $256 \cdot 180 = 46080$
equal pairs, the number `make proof` prints.

**Worked example.** The witness pair of my run, ciphertext 0x00. In the
statistics text the space 0x20 occurs 97,047 times in 547,671 bytes, and bytes
with lowest bit 0 occur 299,452 times. So

```math
\Pr[M = \mathtt{0x20}] = \frac{97047}{547671} = \frac{32349}{182557} \approx 0.1772, \qquad \Pr[M = \mathtt{0x20} \mid C = \mathtt{0x00}] = \frac{97047/547671}{299452/547671} = \frac{97047}{299452} \approx 0.3241
```

as printed. The exclamation mark 0x21 has lowest bit 1, so its posterior is 0
against a prior of $119/182557 \approx 0.00065$. Of the 76 byte values that
occur, 36 have lowest bit 1 and are ruled out by 0x00, and 40 have lowest bit
0 and gain probability.

A note on the bound of section 5. English uses only 76 byte values, so
$\lvert \mathcal{M} \rvert = 76 < 128$ and the count alone would allow 128
keys. The bound is necessary, not sufficient: this particular key space leaks
the lowest bit, and that is what rules out the 36 odd bytes. For a prior that
gives all 256 bytes some probability, $\lvert \mathcal{M} \rvert = 256 > 128$
and section 5 says perfect secrecy must fail; the unit test
`test_even_keys_break_the_equality` uses such a prior and finds 0 of 65536
pairs equal. (Fixing the top bit instead would show almost nothing here: the
text is almost entirely ASCII, so the top bit of a message is nearly always 0
already.)

## 7. Key reuse

**Definition.** Two messages encrypted under the same pad bytes $k$.

**Formula.**

```math
c_1 \oplus c_2 = (m_1 \oplus k) \oplus (m_2 \oplus k) = m_1 \oplus m_2 \oplus (k \oplus k) = m_1 \oplus m_2
```

The key is gone, and only the structure of the two plaintexts is left. The
XOR of two English texts is far from uniform: wherever both hold a space it is
0, and wherever both hold lower-case letters its top three bits are 0.

**Worked example.** $m_1$ = `we go` and $m_2$ = `no it` under the pad
`3c 5a 11 99 07`:

| | bytes |
| --- | --- |
| $m_1$ | `77 65 20 67 6f` |
| $m_2$ | `6e 6f 20 69 74` |
| $c_1 = m_1 \oplus k$ | `4b 3f 31 fe 68` |
| $c_2 = m_2 \oplus k$ | `52 35 31 f0 73` |
| $c_1 \oplus c_2$ | `19 0a 00 0e 1b` |
| $m_1 \oplus m_2$ | `19 0a 00 0e 1b` |

The last two rows are equal, and neither mentions the pad. The 0x00 in the
middle shows that both messages hold the same byte at position 2 (a space),
without saying which byte. In my seed-1 run, `make verify` checks the same
identity on the first two captured messages of step 3, over 202 bytes.

## 8. Crib-dragging

**Definition.** A crib is a string $w$ of $\ell$ bytes guessed to occur
somewhere in one of the two messages. Dragging it means trying every offset
$i$ and reading what it implies about the other message.

**Formula.** If $w$ sits at offset $i$ of $m_1$, then by section 7

```math
m_2[i, i+\ell) = (c_1 \oplus c_2)[i, i+\ell) \oplus w
```

At the right offset this is text; at wrong offsets it is, typically, noise.
Because $c_1 \oplus c_2 = c_2 \oplus c_1$, the same holds with the two
messages swapped: the drag reveals the bytes of whichever message does not
hold $w$, and cannot say which one that is. The lab ranks offsets by the mean
log-probability of the revealed byte trigrams under English.

**Worked example.** Section 7's pair, $c_1 \oplus c_2$ = `19 0a 00 0e 1b`,
and the crib $w$ = `go` (`67 6f`, $\ell = 2$):

| $i$ | $(c_1 \oplus c_2)[i, i+2)$ | $\oplus$ `67 6f` | revealed |
| --- | --- | --- | --- |
| 0 | `19 0a` | `7e 65` | `~e` |
| 1 | `0a 00` | `6d 6f` | `mo` |
| 2 | `00 0e` | `67 61` | `ga` |
| 3 | `0e 1b` | `69 74` | `it` |

Offset 3 is right: `go` ends $m_1$, and `it` ends $m_2$. But `mo` and `ga`
look like text too. With a 2-byte crib, wrong offsets read as text by chance,
which is why the lab drags only cribs of at least 9 bytes; with those, the true
offset ranked first on all 205 seeds measured. In my seed-1 run the crib
`' Mr. Darcy'` at offset 62 revealed `', and that'`, at a score of $-4.28$
against $-10$ and below for wrong placements.

## 9. The many-time pad

**Definition.** $t$ ciphertexts $c_1, \dots, c_t$ under one pad, each starting
at pad offset 0. All bytes $c_{r,j}$ at position $j$ were XORed with the same
pad byte $k_j$, so each column is a single-byte XOR cipher, solved on its own.

**Formula.** Choose the pad byte under which the column's plaintext is most
likely English, by the byte probabilities $p(x)$ learned from the statistics
text:

```math
\hat{k}_j = \arg\max_{v \in \mathbb{Z}_{256}} \sum_{r=1}^{t} \log p(c_{r,j} \oplus v)
```

A byte that never occurs in the statistics text gets a small floor instead of
$\log 0$. Ties go to the candidate whose first plaintext byte is smallest, a
rule that does not depend on the pad.

**Worked example.** A toy English with three bytes, $p(\text{space}) = 0.5$,
$p(\mathtt{e}) = 0.3$, $p(\mathtt{t}) = 0.2$, and every other byte at the
floor. A column of three messages holding space, `e`, space under the pad byte
0x41 is `61 24 61`. The two values of $v$ that turn all three bytes into seen
bytes are 0x41 and 0x04 (because $\mathtt{0x61} \oplus \mathtt{0x24} = \mathtt{0x45}$,
and among the three seen bytes only space and `e` XOR to 0x45):

```math
v = \mathtt{0x41}: \ \log 0.5 + \log 0.3 + \log 0.5 \approx -2.590, \qquad v = \mathtt{0x04}: \ \log 0.3 + \log 0.5 + \log 0.3 \approx -3.101
```

so $\hat{k}_j = \mathtt{0x41}$, the true pad byte. More messages in a column
mean more terms in the sum and a clearer winner; a column of one byte is
always solved as a space, whatever it held.

That is why the errors of the column solve concentrate where few messages
cover a position. The step-3 messages are 120 to 240 bytes long, so the late
columns are thin. Over seeds 1 to 5 (17,749 bytes, 240 wrong), positions
covered by 10 or more messages had no error at all, positions covered by 5 to 9
had 9.8% wrong, and positions covered by 1 to 4 had 43.5% wrong, mostly
lower-case letters turned into other letters. In my seed-1 run the solve
recovered 98.4% of 3555 bytes, and the sweep of `make report` recovered 31.8%
with 2 messages, 95.0% with 10 and 99.7% with 18 or more.

## 10. An honest baseline for the control

**Definition.** The control runs the column solve against messages under the
one-time pad of step 1, where every message has pad bytes of its own. The
solve still returns a guess, and some guessed bytes will be right. How many
should be expected from an attack that learns nothing?

**Formula.** Under a uniform pad used once, the ciphertext is independent of
the plaintext (section 4), so every guess computed from the ciphertext is
too. If the guess uses byte $x$ with frequency $q_x$ and the true plaintext
byte is $x$ with probability $p(x)$, a guessed byte is right with probability

```math
\Pr[\text{right}] = \sum_{x} p(x)\, q_x
```

the byte form of part 1's $\sum_i p_i q_i$.

**Worked example.** A guess of uniformly random bytes, $q_x = 1/256$, is right
with probability exactly $1/256 \approx 0.0039$, or 0.39%. A guess of spaces
only, $q_{\mathtt{0x20}} = 1$, is right with probability
$p(\text{space}) \approx 0.177$, or 17.7%.
The column solve lies in between and much closer to the first: within a
column of uniform bytes the best $v$ can turn a few of them into common
English bytes, but the rest come out as arbitrary bytes. The fewer bytes a
column holds, the larger the share the solve can bend towards English, so
thin columns push the figure up. Measured with random pads over 205 seeds:
on the 20 messages of a full session the solve was right on 1.23% of bytes on
average and 1.77% at most; on the 9 to 13 messages alice actually sends under
2048 pad bytes, 1.72% on average and 2.74% at most. The verifier's check
allows 10%. As in part 1, a failed attack is not one that scores zero, but one
that does no better than the statistics of English alone. The crib-drag on
the same messages never revealed the true bytes of either message (0 of
$205 \cdot 11$ placements), and the key-length estimate on the one-time-pad
image never fell below 3.968 bits per byte, so it was never confident
(section 12).

## 11. Repeating-key XOR

**Definition.** A key of $L$ bytes, $k = (k_0, \dots, k_{L-1})$, cycled over
the message. In the lab the key restarts at position 0 in every 512-byte
sector of the disk image.

**Formula.**

```math
c_i = m_i \oplus k_{i \bmod L}
```

This is part 1's Vigenère cipher, $c_i = (m_i + k_{i \bmod L}) \bmod n$, moved
from $\mathbb{Z}_{26}$ to $\mathbb{F}_2^8$: the same repetition, with XOR as
the addition. With $L = N$ and a uniform key used once it is the one-time pad.

**Worked example.** The published repeating-key vector that
`src/app/xor/core_test.py` pins down: the text beginning `Burning 'em` under
the key `ICE` ($L = 3$) begins `0b 36 37 27`. By hand:

| $i$ | $m_i$ | $i \bmod 3$ | $k_{i \bmod 3}$ | $c_i$ |
| --- | --- | --- | --- | --- |
| 0 | `B` = 0x42 | 0 | `I` = 0x49 | 0x0b |
| 1 | `u` = 0x75 | 1 | `C` = 0x43 | 0x36 |
| 2 | `r` = 0x72 | 2 | `E` = 0x45 | 0x37 |
| 3 | `n` = 0x6e | 0 | `I` = 0x49 | 0x27 |

At $i = 3$ the key starts over at `I`.

## 12. Hamming distance

**Definition.** The weight $\mathrm{wt}(u)$ of a byte string $u$ is the number of
its bits that are 1. The Hamming distance of two strings of equal length is
the number of bit positions in which they differ.

**Formula.**

```math
d_H(u, z) = \mathrm{wt}(u \oplus z)
```

For a repeating key and a shift $s$ that $L$ divides, positions $i$ and
$i + s$ meet the same key byte, which cancels:

```math
d_H(c_i, c_{i+s}) = \mathrm{wt}\bigl(m_i \oplus k_{i \bmod L} \oplus m_{i+s} \oplus k_{(i+s) \bmod L}\bigr) = d_H(m_i, m_{i+s}) \quad\text{when } L \mid s
```

Two bytes of English text, far enough apart to be treated as independent,
differ in bit $b$ when one has it set and the other not, which has
probability $p_b (1 - p_b) + (1 - p_b) p_b$. Adding over the 8 bits:

```math
\mathbb{E}\bigl[d_H(m_i, m_{i+s})\bigr] = \sum_{b=0}^{7} 2\, p_b (1 - p_b)
```

At any other shift, two different key bytes meet. For a uniform key their XOR
is a uniform byte, so $c_i \oplus c_{i+s}$ is uniform whatever the plaintext,
each of its bits is 1 with probability $1/2$, and the expected distance is
$8 \cdot 1/2 = 4$ bits per byte. The key length is the smallest shift at which
the distance per byte drops to the minimum.

This is part 1's index of coincidence counted in bits. There, $\kappa$ was the
chance that two letters agree, English's 0.067 against random's $1/26$, and
the right key length brought the columns back to English's value. Here the
distance counts the bits in which two bytes disagree, about 2.6 for English
against 4 for random bytes, and the right shift brings it back to English's
value. Both compare the text with itself, and both see the key vanish at
multiples of $L$.

**Worked example.** The published pair that `src/app/xor/hamming_test.py`
pins down: `this is a test` and `wokka wokka!!!` are at distance 37. Their XOR
and its weight byte by byte:

```text
XOR      03 07 02 18 41 49 04 4f 0a 4b 15 44 52 55
weight    2  3  1  2  2  3  1  5  2  4  3  2  3  4
```

and $2 + 3 + 1 + 2 + 2 + 3 + 1 + 5 + 2 + 4 + 3 + 2 + 3 + 4 = 37$, or 2.64 bits
per byte over 14 bytes. The first byte: $\mathtt{0x74} \oplus \mathtt{0x77} = \mathtt{0x03} = 0000\thinspace 0011$, weight 2.
The same file checks $\mathrm{wt}(\mathtt{0xff}) = 8$; `byte_model_test.py`
checks the formula's two extremes: bits that are fair coins give
$8 \cdot 2 \cdot \tfrac12 \cdot \tfrac12 = 4$, and a text of only 0x00 gives 0.

For the lab's statistics text the bit probabilities are

| $b$ | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| $p_b$ | 0.453 | 0.329 | 0.479 | 0.329 | 0.250 | 0.979 | 0.788 | 0.000 |
| $2 p_b (1 - p_b)$ | 0.496 | 0.441 | 0.499 | 0.441 | 0.375 | 0.041 | 0.335 | 0.000 |

summing to 2.628 bits per byte (the bottom row is computed from the unrounded
$p_b$, so it can differ in the last digit from the rounded values above). Bit 5 is set in every lower-case letter and in
the space, bit 7 almost never in ASCII text, so those two bits rarely differ;
that is where English loses distance against random bytes. In my seed-1 run,
`make verify` predicted 2.627 for the step-3 messages and measured 2.637 to
2.644 at multiples of $L$ and 3.975 to 4.057 elsewhere (mean over 32 random
keys for each $L$ of 4, 8, 16, 32). On the disk image `make break-disk`
measured 2.344 at the key length 37, lower than 2.628 because the sectors it
keeps include tar headers and file tails, which hold many zero bytes.

## 13. Zero plaintext

**Definition.** Wherever the plaintext is a zero byte, the ciphertext is the
key byte itself.

**Formula.**

```math
0 \oplus k = k, \qquad m_i = 0 \ \Longrightarrow\ c_i = k_{i \bmod L}
```

For a repeating key that restarts in every sector, a sector of zeros encrypts
to $k_0, k_1, \dots, k_{L-1}, k_0, \dots$: the key, written out, with smallest
period $L$.

**Worked example.** A key `a6 b8 5c` ($L = 3$) over six zero bytes gives
`a6 b8 5c a6 b8 5c`. The smallest period of a block is the shortest length after
which it repeats itself byte for byte; for `abcabcabca`
(`src/app/xor/periodicity_test.py`) it is 3, the tail that stops part-way
included. The lab's archive ends in zero blocks, so on the seed-1 image the
last sector read as a 37-byte key repeated, the same key the statistical route
found. On the one-time-pad image of step 1 the last sector's smallest period
is almost always 512 bytes: the "key" there never repeats.

This is part 1's known-plaintext attack on the disk with XOR in place of
subtraction, and it is not special to tar. File systems keep free space and
sparse regions as zeros, disk images are mostly zeros when new, and many file
formats pad their structures with zero bytes. Any keystream reused over such
data prints itself into the ciphertext. Zero sectors also betray themselves
without any key: under a key that restarts per sector, equal plaintext sectors
give equal ciphertext, which is why `make break-disk` sets the 13 repeated
sectors of the seed-1 image aside before its statistical route.

## 14. Two snapshots under one pad

**Definition.** Two versions $m_1, m_2$ of the same archive, both encrypted
from the start of the same pad $k$, as a disk does when the keystream of a
sector depends only on its position.

**Formula.**

```math
c_1 \oplus c_2 = m_1 \oplus m_2
```

Where the two versions agree, the XOR is 0, so the changed sectors are exactly
the non-zero ones. Where the first version held zeros, $m_{1,j} = 0$ and the
XOR is the new plaintext:

```math
(c_1 \oplus c_2)_j = 0 \oplus m_{2,j} = m_{2,j}
```

**Worked example.** One byte: the first snapshot holds 0x00 under the pad byte
0x5a, so $c_{1,j} = \mathtt{0x5a}$; the second holds `T` = 0x54, so
$c_{2,j} = \mathtt{0x54} \oplus \mathtt{0x5a} = \mathtt{0x0e}$. Then
$c_{1,j} \oplus c_{2,j} = \mathtt{0x5a} \oplus \mathtt{0x0e} = \mathtt{0x54}$, the `T`, with no pad in
sight. In the lab, the first archive's entries end at byte $24064 = 47 \cdot 512$,
and the added note's header and 275 bytes of text are written over the zero
blocks after it. So the XOR of the two seed-1 images is non-zero exactly in
sectors 47 (the header) and 48 (the text), and both read in the clear.

## 15. Malleability

**Definition.** A cipher is malleable if an attacker can change the ciphertext
so that it decrypts to a related plaintext of their choosing, without knowing
the key.

**Formula.** For the one-time pad and any difference $\delta$ of the
message's length:

```math
D_k(c \oplus \delta) = (m \oplus k \oplus \delta) \oplus k = m \oplus \delta
```

Perfect secrecy says the attacker learns nothing about $m$; it says nothing
about whether $m$ arrives unchanged. Someone who knows or guesses part of the
message can rewrite that part exactly.

**Worked example.** The message `PAY 100`, and the byte at position 4, `1` =
0x31, under the pad byte 0xa7: $c_4 = \mathtt{0x31} \oplus \mathtt{0xa7} = \mathtt{0x96}$.
The attacker wants `9` = 0x39, so $\delta_4 = \mathtt{0x31} \oplus \mathtt{0x39} = \mathtt{0x08}$, and
$\delta$ is 0 elsewhere. She sends $\mathtt{0x96} \oplus \mathtt{0x08} = \mathtt{0x9e}$, and the receiver
decrypts $\mathtt{0x9e} \oplus \mathtt{0xa7} = \mathtt{0x39}$: the message now reads `PAY 900`, and
nothing in the decryption can notice. The pad byte never entered her
calculation. The lab does not run this attack; the running demonstration
belongs to the later part of the series on integrity, which adds a check that
catches it.

## 16. Unicity distance

**Definition.** As in part 1: the length of ciphertext at which, roughly, only
one key still gives a meaningful plaintext, so that the key is determined in
principle. It compares the key's entropy with the redundancy of the
plaintext. English carries about 1.5 bits of information per character, and a
byte could carry 8, so each byte of English text carries about
$D \approx 6.5$ bits of redundancy an attacker can check.

**Formula.**

```math
U = \frac{H(\mathcal{K})}{D}
```

**Worked example.** A uniformly random repeating key of $L$ bytes has
$H(\mathcal{K}) = 8L$ bits. For the seed-1 key, $L = 37$:

```math
U \approx \frac{8 \cdot 37}{6.5} = \frac{296}{6.5} \approx 46 \text{ bytes}
```

and over the lab's range of 8 to 40 bytes, $U$ runs from about 10 to about 49
bytes. The image is 30,720 bytes, hundreds of times more: the key is fixed by
the data many times over, and the attack only has to find it. For the
one-time pad the key grows with the message: $N$ bytes of ciphertext come with
$H(\mathcal{K}) = 8N$ bits of key, and

```math
U = \frac{8N}{6.5} > N \quad\text{for every } N
```

so no amount of ciphertext ever reaches the unicity distance. More traffic
never pins the pad down, which is section 4 seen from the side of information.
As in part 1, unicity is about information, not effort; the concept is due to
C. E. Shannon, "Communication Theory of Secrecy Systems", *Bell System
Technical Journal* 28(4), 1949.
