# The mathematics of part 3

This is the formal side of the lab: for every idea and attack in the
[README](README.md), a definition, the formula, and a worked example with
numbers small enough to check by hand. Every hand example is pinned by a unit
test with exactly these numbers (named in each section, in the `*_test.py`
file next to the module); the remaining numbers are real output from my
seed-1 run, and yours will differ where they come from keys. Written out in full are the proofs that the differences of a
full-period LCG modulo $2^{32}$ are odd, that $\mu$ divides every term
$\theta_i$, that every solution of a congruence with $g > 1$ generates the
same sequence and that the gcd carries the factor $g$, the $2L$ linear system
for a small register, and why a Mersenne prime exponent makes every
irreducible polynomial primitive. Cited, not proved: Yao's next-bit test
(section 1), Hull-Dobell (section 4), the $1/\zeta(h)$ rate (section 9), the
count of primitive polynomials and the periods of an LFSR (section 12),
Lagrange's theorem and the theorem on the minimal polynomial of a linear
recurring sequence (section 13), Massey's results on Berlekamp-Massey
(section 15), the expected linear complexity of random bits (section 16) and
the count of irreducible polynomials (section 18).

## Notation

The notation table is shared across the series. The rows up to $\delta$ are
parts 1 and 2's, unchanged; the rows after them are new in this part. A symbol
keeps its meaning in every part. Textbooks usually write the LCG as
$x_{n+1} = (a x_n + c) \bmod m$ and the LFSR with $s_n$, $c_i$ and $C(x)$; in
this series those letters are taken, so the generators get Greek letters.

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
| $G$, $z = G(k)$ | a generator and the keystream it makes from the key $k$; $z_i$ is keystream byte $i$ |
| $\rho_i$ | the state of the LCG after $i$ steps; $\rho_0$ is the start state |
| $\alpha$, $\beta$, $\mu$ | the LCG's multiplier, increment and modulus: $\rho_{i+1} = (\alpha \rho_i + \beta) \bmod \mu$ |
| $\Delta_i$ | the difference $\rho_{i+1} - \rho_i$ |
| $a^{-1} \bmod \mu$ | the inverse of $a$: the number with $a \cdot a^{-1} \equiv 1 \pmod \mu$, which exists when $\gcd(a, \mu) = 1$ |
| $g$ | $\gcd(\Delta_0, \mu)$, the factor the first difference shares with the modulus (a number, so not the n-gram $g_j$) |
| $\theta_i$ | the term $\Delta_i \Delta_{i+2} - \Delta_{i+1}^2$, an integer that $\mu$ divides |
| $\alpha'$, $\beta'$ | another multiplier and increment that fit the same known states |
| $\sigma_i$ | bit $i$ of the LFSR's output |
| $\tau_1, \dots, \tau_L$ | the taps: $\sigma_{i+L} = \bigoplus_{j=1}^{L} \tau_j \sigma_{i+L-j}$, with $\tau_L = 1$; $L$ is the register's length (as $L$ was the key length) |
| $T(X)$ | the connection polynomial $1 + \tau_1 X + \dots + \tau_L X^L$; $X$ is a placeholder, not a number |
| $\lambda$ | the period of a sequence |
| $\Lambda(\sigma)$ | the linear complexity: the length of the shortest LFSR that produces $\sigma$ |
| $\nu$ | a number of keystream bits (the programs print it as n; $n$ stays the alphabet size) |
| $\varphi$ | Euler's function: how many of $1, \dots, a$ share no factor with $a$ |
| $\zeta$ | the Riemann zeta function, $\zeta(h) = \sum_{r \ge 1} r^{-h}$ |
| $h$ | how many gcd terms Eve combines |
| $o$ | a keystream byte offset: keystream byte $o$ lies in LCG word $\lfloor o / 4 \rfloor$ |
| $\eta_i$ | the whole number with $\Delta_{i+1} = \alpha \Delta_i + \eta_i \mu$ (the differences taken as plain integers) |
| $\gamma$ | the cofactor left in the gcd of the terms: the gcd is $\gamma g \mu$ |
| $\xi$ | the unknown of a congruence $a \xi \equiv b \pmod{\mu}$ |
| $\varepsilon$ | how much better than a coin flip a predictor guesses the next keystream bit |

As in part 2, $N$ counts bytes and bytes are written in hexadecimal (`0x46` or,
in runs of bytes, `46 72 6f`). One convention for words and bits holds
everywhere, in the code, the tests and this file:

- **LCG.** The key is $(\alpha, \beta, \mu, \rho_0)$, and $\rho_0$ is never
  output. Keystream word $i$, counting from 0, is $\rho_{i+1}$, written as four
  bytes, most significant first; keystream byte $o$ lies in word
  $\lfloor o / 4 \rfloor$.
- **LFSR.** The key is $(L, \tau_1, \dots, \tau_L, \sigma_0, \dots, \sigma_{L-1})$;
  the state bits are the first $L$ keystream bits. Keystream bit $i$ is
  $\sigma_i$, stored in byte $\lfloor i / 8 \rfloor$ at the bit of value
  $2^{7 - (i \bmod 8)}$, most significant bit first.
- **Polynomials over** $\mathbb F_2$ are written with the constant term first,
  $T(X) = 1 + \tau_1 X + \dots + \tau_L X^L$; in the code a polynomial is an
  integer whose bit $j$ is the coefficient of $X^j$, so
  $1 + X^3 + X^4$ is `0b11001`.

## 1. Stream ciphers

**Definition.** A generator $G$ maps a key $k$ to a keystream $z = G(k)$ of
any length; for messages of $N$ bytes the cipher is

```math
E_k(m) = m \oplus G(k), \qquad D_k(c) = c \oplus G(k), \qquad G : \mathcal{K} \to \mathbb F_2^{8N}
```

**What it gives up.** If the key has fewer bits than the message,
$\lvert \mathcal{K} \rvert < \lvert \mathcal{M} \rvert$, and part 2's bound
($\lvert \mathcal{K} \rvert \ge \lvert \mathcal{M} \rvert$ for perfect
secrecy) says the cipher is not perfectly secret: a ciphertext rules some
messages out. What is asked of $G$ instead is a statement about effort. With
the keystream as bits $z_0, z_1, \dots$, a generator is next-bit
unpredictable if for every efficient predictor $\Psi$ (a procedure that reads the
bits so far and outputs a guess for the next; a local name) and every
position $i$

```math
\Pr\bigl[\Psi(z_0, \dots, z_{i-1}) = z_i\bigr] \le \tfrac{1}{2} + \varepsilon
```

with $\varepsilon$ too small to matter (negligible in the key length), the
probability taken over a uniform key. This is A. C. Yao's next-bit test
("Theory and applications of trapdoor functions", FOCS 1982). Both generators
of this lab fail it as badly as possible: after a few known bits, Eve predicts
every further bit with probability 1.

**Worked example.** Step 1's key is stored in 96 bits, and alice's rules
allow about $2^{93}$ keys (section 18). On seed 1 its session carried 2075
bytes, 16,600 bits: about $2^{93}$ keys against up to $2^{16600}$ messages of
that length. At most one message in about $2^{16507}$ can be reached from a
given ciphertext by some key, so the ciphertext alone says a great deal. What keeps a stream cipher useful is that working out which messages
those are costs too much, and step 1 shows that here it costs almost
nothing.

## 2. Known plaintext

**Definition.** Wherever Eve knows plaintext byte $m_i$, the keystream byte
under it follows from the ciphertext.

**Formula.**

```math
z_i = c_i \oplus m_i
```

In this lab every message begins with the same public header, 64 bytes
(`From: alice`, `To: bob`, a `Content-Type` line and a blank line), and every
tar archive ends in zero bytes; both give keystream.

**Worked example.** The LCG with $\alpha = 5$, $\beta = 3$, $\mu = 16$,
$\rho_0 = 7$ (section 3) has words 6, 1, 8, 11, so its first 8 keystream
bytes are `00 00 00 06 00 00 00 01` (four bytes per word, most significant
first). Under `From: al`, bytes `46 72 6f 6d 3a 20 61 6c`, the ciphertext is
`46 72 6f 6b 3a 20 61 6d`; XOR it with the known `From: al` and
`00 00 00 06 00 00 00 01` comes back. Pinned by
`test_the_worked_example_of_the_maths_notes` in `generators/lcg_test.py`.

The frame's offset tells Eve where the words start. On seed 1, a second
`make lcg` sends its first message from keystream byte 2075. Since
$2075 \bmod 4 = 3$, header byte 0 is the last byte of word 518, which she
drops; bytes 1 to 60 are the 15 whole words 519 to 533, the states
$\rho_{520}$ to $\rho_{534}$, as the break prints.

## 3. The linear congruential generator

**Definition.** A modulus $\mu \ge 2$, a multiplier $\alpha$, an increment
$\beta$ and a start state $\rho_0$, all in $\mathbb Z_\mu$; each step
multiplies, adds and reduces.

**Formula.** The step, and the state after $i$ steps in closed form:

```math
\rho_{i+1} = (\alpha \rho_i + \beta) \bmod \mu, \qquad \rho_i \equiv \alpha^i \rho_0 + \beta \left(1 + \alpha + \dots + \alpha^{i-1}\right) \pmod{\mu}
```

The closed form follows by induction: it holds for $i = 0$, and
$\alpha \bigl(\alpha^i \rho_0 + \beta (1 + \dots + \alpha^{i-1})\bigr) + \beta = \alpha^{i+1} \rho_0 + \beta (1 + \alpha + \dots + \alpha^i)$.
When $\alpha - 1$ has an inverse modulo $\mu$, the sum is
$(\alpha^i - 1)(\alpha - 1)^{-1}$:

```math
\rho_i \equiv \alpha^i \rho_0 + \beta (\alpha^i - 1)(\alpha - 1)^{-1} \pmod{\mu}
```

For the public modulus it never has: section 4 makes $\alpha - 1$ a multiple
of 4, so modulo $2^{32}$ only the sum form applies.

**Worked example.** $\alpha = 5$, $\beta = 3$, $\mu = 16$, $\rho_0 = 7$:

```math
\rho_1 = 38 \bmod 16 = 6, \qquad \rho_2 = 33 \bmod 16 = 1, \qquad \rho_3 = 8 \bmod 16 = 8, \qquad \rho_4 = 43 \bmod 16 = 11
```

The closed form gives $\rho_3$ directly:
$5^3 \cdot 7 + 3 \cdot (1 + 5 + 25) = 875 + 93 = 968 = 60 \cdot 16 + 8$.
Pinned by `test_the_worked_example_of_the_maths_notes` in
`generators/lcg_test.py`, which also pins the Park-Miller generator
($\alpha = 16807$, $\beta = 0$, $\mu = 2^{31} - 1$) at its published
10,000th value from 1, 1043618065 (S. K. Park and K. W. Miller, "Random
number generators: good ones are hard to find", *Communications of the ACM*
31(10), 1988).

## 4. The period of an LCG

**Definition.** The period $\lambda$ of a sequence is the smallest
$\lambda \ge 1$ with $\rho_{i+\lambda} = \rho_i$ for all $i$ from some point
on. An LCG has at most $\mu$ states, so $\lambda \le \mu$.

**Formula (cited).** T. E. Hull and A. R. Dobell ("Random number
generators", *SIAM Review* 4(3), 1962): the period is $\mu$ for every start
state if and only if

```math
\gcd(\beta, \mu) = 1, \qquad p \mid \alpha - 1 \text{ for every prime } p \mid \mu, \qquad 4 \mid \alpha - 1 \text{ if } 4 \mid \mu
```

For $\mu = 2^{32}$ the only prime is 2 and 4 divides $\mu$, so the conditions
read: $\beta$ odd and $\alpha \equiv 1 \pmod 4$. That is alice's rule for the
public modulus. For the secret modulus she claims less: her key is redrawn if
its state returns to $\rho_0$ within $2^{16}$ steps, and the lab claims a
period above $2^{16}$ words and nothing more.

**Worked example.** Section 3's key, $\alpha = 5$, $\beta = 3$, $\mu = 16$:
$\beta$ is odd and $5 - 1 = 4$, so the period is 16, and stepping confirms
it. By contrast $\alpha = 1$, $\beta = 3$, $\mu = 12$ fails the first condition
($\gcd(3, 12) = 3$), and from 0 the state runs 3, 6, 9, 0: period 4. Pinned by
the same test and by `test_period_counts_the_cycle_that_is_reached`;
`test_hull_dobell_is_exactly_full_period_modulo_sixteen` checks the theorem
for every pair modulo 16, and `test_hull_dobell_on_published_generators`
two well-known full-period generators and two that fail (Park-Miller, whose
$\beta = 0$, and RANDU). `make theory` counts modulo $2^8$: of 65,536 pairs,
the full-period ones are exactly the $64 \cdot 128 = 8192$ with
$\alpha \equiv 1 \pmod 4$ and $\beta$ odd (pinned by
`theory/lcg_count_test.py`).

## 5. Euclid, inverses and linear congruences

**Definition.** The extended Euclidean algorithm returns, for integers $a$
and $\mu$, their gcd and two integers that combine $a$ and $\mu$ into it. If
$\gcd(a, \mu) = 1$ the combination is 1, and the coefficient of $a$ is
$a^{-1}$ modulo $\mu$.

**Formula.** A linear congruence $a \xi \equiv b \pmod{\mu}$ has a solution
exactly when $\gcd(a, \mu)$ divides $b$, and then exactly $\gcd(a, \mu)$
solutions in $\mathbb Z_\mu$, one residue class modulo $\mu / \gcd(a, \mu)$.
Writing $a = \gcd(a, \mu) \cdot a_1$, $b = \gcd(a, \mu) \cdot b_1$ and
$\mu = \gcd(a, \mu) \cdot \mu_1$:

```math
a \xi \equiv b \pmod{\mu} \iff a_1 \xi \equiv b_1 \pmod{\mu_1} \iff \xi \equiv b_1 a_1^{-1} \pmod{\mu_1}
```

Why: $a \xi - b$ is a multiple of $\mu$, hence of $\gcd(a, \mu)$, which
therefore divides $b$; dividing everything by it leaves a congruence modulo
$\mu_1$ in which $a_1$ is coprime to $\mu_1$ and has an inverse. Each solution
modulo $\mu_1$ is $\gcd(a, \mu)$ solutions modulo $\mu$.

**Worked example.** The inverse of 153 modulo 256, needed in section 6.
Euclid's divisions and, read backwards, the combination:

```math
256 = 1 \cdot 153 + 103, \quad 153 = 1 \cdot 103 + 50, \quad 103 = 2 \cdot 50 + 3, \quad 50 = 16 \cdot 3 + 2, \quad 3 = 1 \cdot 2 + 1
```

```math
1 = 3 - 2 = 17 \cdot 3 - 50 = 17 \cdot 103 - 35 \cdot 50 = 52 \cdot 103 - 35 \cdot 153 = 52 \cdot 256 - 87 \cdot 153
```

So $153^{-1} \equiv -87 \equiv 169 \pmod{256}$; check:
$153 \cdot 169 = 25857 = 101 \cdot 256 + 1$. The same way
$77^{-1} \equiv 133 \pmod{256}$ and $5^{-1} \equiv 13 \pmod{16}$. A
congruence with $\gcd(a, \mu) > 1$: $6 \xi \equiv -3 \pmod 9$ has
$\gcd(6, 9) = 3$, which divides $-3$; it becomes $2 \xi \equiv -1 \pmod 3$, so
$\xi \equiv 1 \pmod 3$: the three solutions 1, 4 and 7. Pinned by
`test_the_worked_example_of_euclid_and_the_inverse` and
`test_solve_congruence_with_negative_b_or_large_a_matches_brute_force` in
`arith/modular_test.py`; the inverse and the congruence solver are also
checked against brute force for every modulus up to 200 and 40.

## 6. Solving the LCG under the public modulus

**Definition.** Eve knows some consecutive states (whole keystream words)
and $\mu$. Subtracting consecutive states removes
$\beta$:

```math
\Delta_{i+1} = \rho_{i+2} - \rho_{i+1} \equiv \alpha (\rho_{i+1} - \rho_i) = \alpha \Delta_i \pmod{\mu}
```

**Formula.** When $\gcd(\Delta_i, \mu) = 1$:

```math
\alpha \equiv \Delta_{i+1} \Delta_i^{-1} \pmod{\mu}, \qquad \beta \equiv \rho_{i+1} - \alpha \rho_i \pmod{\mu}
```

**Claim.** If $\mu = 2^{32}$, $\alpha \equiv 1 \pmod 4$ and $\beta$ is odd,
every difference $\Delta_i$ is odd. So three whole words, twelve known bytes,
give $\alpha$ and $\beta$ uniquely.

**Proof.**

1. Parity is well defined modulo $2^{32}$, because 2 divides $2^{32}$: two
   integers that are congruent modulo $2^{32}$ are both odd or both even. Eve
   computes $\Delta_i$ as the plain difference of two words, which is
   congruent to $\rho_{i+1} - \rho_i$, so it has the same parity.
2. $\Delta_0 = \rho_1 - \rho_0 \equiv (\alpha - 1) \rho_0 + \beta$. Here
   $\alpha - 1$ is a multiple of 4, so $(\alpha - 1) \rho_0$ is even, and
   $\beta$ is odd: $\Delta_0$ is odd.
3. $\Delta_{i+1} \equiv \alpha \Delta_i$ with $\alpha$ odd: the product of two
   odd numbers is odd, so by induction every $\Delta_i$ is odd.
4. An odd number shares no factor with $2^{32}$, so each $\Delta_i$ has an
   inverse, and the congruence $\Delta_{i+1} \equiv \xi \Delta_i$ has exactly
   one solution (section 5), $\xi = \alpha$. Three words give
   two differences, enough for $\alpha$, and then $\beta$. ∎

**Worked example.** The same rule with the modulus $2^8$, small enough to do
by hand: $\alpha = 77$ ($77 = 4 \cdot 19 + 1$), $\beta = 29$, $\rho_0 = 200$.
The words are 69, 222, 227, 100, 49, with differences 153, 5, $-127$, $-51$,
all odd. From the first two (section 5 gave $153^{-1} \equiv 169$):

```math
\alpha \equiv 5 \cdot 169 = 845 \equiv 77, \qquad \beta \equiv 222 - 77 \cdot 69 = -5091 \equiv 29 \pmod{256}
```

The third difference checks it: $77 \cdot 5 = 385 \equiv 129 \equiv -127$.
Pinned by `test_the_public_modulus_worked_example` in
`attacks/lcg_solve_test.py`. On seed 1 Eve solved from the first 3 of 16
header words and checked the other 13.

## 7. The secret modulus from a gcd

**Definition.** Without $\mu$, Eve works with the known states as plain
integers, with $\Delta_i$ their integer differences, and forms the terms

```math
\theta_i = \Delta_i \Delta_{i+2} - \Delta_{i+1}^2
```

**Claim.** $\mu$ divides every $\theta_i$.

**Proof.** Because $\Delta_{i+1} \equiv \alpha \Delta_i \pmod{\mu}$, there
are whole numbers $\eta_i$ with $\Delta_{i+1} = \alpha \Delta_i + \eta_i \mu$
for every $i$. Substituting for $\Delta_{i+2}$ in the first product and for
$\Delta_{i+1}$ in the second:

```math
\theta_i = \Delta_i (\alpha \Delta_{i+1} + \eta_{i+1} \mu) - \Delta_{i+1} (\alpha \Delta_i + \eta_i \mu) = \mu \left(\eta_{i+1} \Delta_i - \eta_i \Delta_{i+1}\right)
```

The two terms with $\alpha$ cancel. ∎

So $\mu$ divides $\gcd(\theta_0, \theta_1, \dots)$, and the gcd of a handful
of terms is $\mu$ times a small cofactor. Eve's rule, with $\Gamma$ the gcd of all
her terms (a local name; the programs print it as G):

1. Every candidate is $\Gamma / \omega$ for a whole number $\omega$, with
   $2^{31} < \Gamma / \omega < 2^{32}$ and $\Gamma / \omega$ above every known word, the public
   format's bounds. She tries $\omega$ from the smallest up, so the largest
   candidate first.
2. A candidate is accepted if the congruences
   $\Delta_{i+1} \equiv \alpha \Delta_i$ hold modulo it for every known pair
   with some $\alpha$ coprime to it, alice's own key rule.
3. She takes the first accepted candidate as $\mu$.

The third step is the rule's choice, not a theorem. Multiples of $\mu$ other
than $\mu$ never compete: each is at least $2\mu > 2^{32}$, outside the
bounds. The open case is an in-range divisor of $\Gamma$ that is not a multiple of
$\mu$, such as $3\mu/2$ when $\Gamma$ carries the factor $3\mu$ and $\mu$ is even
(the worked example below meets one): with few words it can pass the
congruences too, and being larger than $\mu$ it is tried first. More words
rule such a candidate out; how many the rule needs in practice is counted by
a test that README step 2 quotes.

**Worked example.** Section 8's example ($\mu = 20$) gives terms
$-160, -160, -160$, each a multiple of 20 and, as section 9 explains, of 80.
At full size the key of `test_the_gcd_carries_the_shared_factor_worked_example`
in `attacks/lcg_solve_test.py` has $\mu = 2147483658 = 6 \cdot 357913943$; its
first 16 words give 13 terms with gcd $\Gamma = 12884901948$. The bounds allow
$\omega = 4, 5, 6$, since $\Gamma / 3 > 2^{32}$ and $\Gamma / 7 < 2^{31}$. At $\omega = 4$ the
candidate 3221225487, which is $3\mu/2$, is rejected, because the congruences
have no common solution modulo it; 5 does not divide $\Gamma$; $\omega = 6$ gives $\mu$.
In my seed-1 run the gcd of 13 terms was $\mu$ itself (cofactor 1).

## 8. When several multipliers fit

**Definition.** Let $g = \gcd(\Delta_0, \mu)$, with alice's $\alpha$ coprime
to $\mu$. Another multiplier $\alpha'$ fits if
$\Delta_1 \equiv \alpha' \Delta_0 \pmod{\mu}$; with it goes
$\beta' = (\rho_1 - \alpha' \rho_0) \bmod \mu$. Write $\rho'_i$ (a local name,
for this section only) for the states the step $x \mapsto (\alpha' x + \beta') \bmod \mu$
generates from $\rho'_0 = \rho_0$.

**Claim.**

1. Exactly $g$ multipliers fit: $\alpha' \equiv \alpha \pmod{\mu / g}$.
2. Every one of them generates the same sequence forwards: $\rho'_i = \rho_i$
   for all $i \ge 0$.
3. Every one of them that is coprime to $\mu$ also steps backwards to the
   same states as alice's key; one that is not cannot be stepped back
   uniquely.

So, contrary to how the attack is often described, a further output does not
pick out the right multiplier: no output tells them apart, and none needs to. And since
$\Delta_i \equiv \alpha^i \Delta_0$ with $\alpha$ coprime to $\mu$, every
$\gcd(\Delta_i, \mu)$ is the same $g$, so Eve, who sees the differences from
wherever her words start, counts the same $g$ multipliers.

**Proof.**

1. $\alpha$ itself fits, so the congruence is solvable, and by section 5 it
   has $g$ solutions, the class of $\alpha$ modulo $\mu / g$.
2. Since $g \mid \mu$, $g \mid \Delta_0$ and
   $\Delta_i \equiv \alpha^i \Delta_0 \pmod{\mu}$, $g$ divides every
   $\Delta_i$. And $\alpha' - \alpha$ is a multiple of $\mu / g$, so
   $(\alpha' - \alpha) \Delta_i$ is a multiple of $(\mu / g) \cdot g = \mu$:
   $\alpha' \Delta_i \equiv \alpha \Delta_i \equiv \Delta_{i+1}$ for every $i$.
   Now induction: $\rho^\prime_0 = \rho_0$ and $\rho^\prime_1 = \alpha' \rho_0 + \beta' = \rho_1$
   by the choice of $\beta'$. If $\rho^\prime_j = \rho_j$ for all $j \le i + 1$, then
   $\rho^\prime_{i+2} - \rho^\prime_{i+1} \equiv \alpha' (\rho^\prime_{i+1} - \rho^\prime_i) = \alpha' \Delta_i \equiv \Delta_{i+1}$,
   so $\rho^\prime_{i+2} = \rho_{i+1} + \Delta_{i+1} = \rho_{i+2}$ (both in $\mathbb Z_\mu$).
3. Alice's step $\rho \mapsto \alpha \rho + \beta$ is a permutation of $\mathbb Z_\mu$
   ($\alpha$ has an inverse), so $\rho_0$ lies on a cycle of length
   $\lambda$, and the state before $\rho_0$ is $\rho_{\lambda - 1}$, a state of
   the forward sequence. By 2, the step with $\alpha'$ also takes
   $\rho_{\lambda - 1}$ to $\rho_\lambda = \rho_0$. If $\alpha'$ is coprime to
   $\mu$, that step is a permutation too, and $\rho_{\lambda - 1}$ is the only
   state it takes to $\rho_0$: both keys step back to the same state, and
   repeating the argument, to the same states all the way. If
   $\gcd(\alpha', \mu) > 1$, the step is not one-to-one: two states, say
   $x$ and $y$, go to the same point exactly when
   $\alpha' (x - y) \equiv 0 \pmod{\mu}$, that is when
   $x \equiv y \pmod{\mu / \gcd(\alpha', \mu)}$, so every point of the
   step's image has exactly $\gcd(\alpha', \mu)$ preimages, and $\rho_0$ has
   that many predecessors. ∎

Eve therefore takes the smallest $\alpha'$ in the class that is coprime to
$\mu$. One exists, because alice's $\alpha$ is one.

**Worked example.** Alice's key $\alpha = 13$, $\beta = 12$, $\mu = 20$,
$\rho_0 = 1$ gives 5, 17, 13, 1, 5, 17, … . Here $\Delta_0 = 4$, so $g = 4$.
Eve sees the words $\rho_1, \dots, \rho_6$ = 5, 17, 13, 1, 5, 17, with
differences $\Delta_1, \dots, \Delta_5$ = 12, $-4$, $-12$, 4, 12 (and
$\gcd(\Delta_1, 20) = 4 = g$); the congruence
$\Delta_2 \equiv \alpha' \Delta_1$, that is $12 \alpha' \equiv -4 \pmod{20}$,
reduces to
$3 \alpha' \equiv -1 \pmod 5$, so $\alpha' \equiv 3 \pmod 5$:

| $\alpha'$ | $\beta' = 5 - \alpha'$ mod 20 | $\gcd(\alpha', 20)$ | states from $\rho_0 = 1$ |
| --- | --- | --- | --- |
| 3 | 2 | 1 | 5, 17, 13, 1, 5, 17 |
| 8 | 17 | 4 | 5, 17, 13, 1, 5, 17 |
| 13 | 12 | 1 | 5, 17, 13, 1, 5, 17 |
| 18 | 7 | 2 | 5, 17, 13, 1, 5, 17 |

All four give alice's sequence; Eve takes 3, which is not alice's 13. With
$\alpha' = 8$ the step back from $\rho_0 = 1$ asks for $8 \xi + 17 \equiv 1$,
which has the four solutions 3, 8, 13 and 18; with 3 it gives
$3^{-1} (1 - 2) = 7 \cdot 19 = 133 \equiv 13 = \rho_3$, the true
predecessor. Pinned by `test_the_worked_example_of_the_maths_notes` in
`attacks/lcg_corrections_test.py`, and the claim itself by
`test_both_facts_hold_for_every_key_of_a_small_modulus`, which checks, for
every key with $\mu \le 24$ (53,144 keys), that there are $g$ solutions, that
each gives the same states forwards, that each coprime one gives the same
states backwards, and that under each other one $\rho_0$ has
$\gcd(\alpha', \mu)$ predecessors.

## 9. The gcd carries the factor g

**Claim.** Every term $\theta_i$ is a multiple of $g \mu$, not only of $\mu$.

**Proof.** By section 8, $g$ divides every $\Delta_i$. In section 7's
formula, $\theta_i = \mu (\eta_{i+1} \Delta_i - \eta_i \Delta_{i+1})$, the
bracket is a sum of multiples of $\Delta_i$ and $\Delta_{i+1}$, hence a
multiple of $g$. ∎

So the gcd of the terms is $\gamma g \mu$ for a cofactor $\gamma \ge 1$, and Eve
must divide out $g \gamma$, not only $\gamma$. That is why her rule (section
7) scans divisors with the format's bounds instead of taking the gcd as the
modulus, and why the README's seed-4 example prints `gcd / mu = 6` beside
`6 multipliers fit`.

**The rate (cited, a heuristic).** For $h$ independent random integers, the
probability that they share no factor is

```math
\Pr[\gcd = 1] = \frac{1}{\zeta(h)}, \qquad \frac{1}{\zeta(2)} = \frac{6}{\pi^2} \approx 0.608, \quad \frac{1}{\zeta(3)} \approx 0.832, \quad \frac{1}{\zeta(4)} = \frac{90}{\pi^4} \approx 0.924
```

(J. E. Nymann, "On the probability that k positive integers are relatively
prime", *Journal of Number Theory* 4(5), 1972). The cofactors of $h$ terms
are not independent random integers: consecutive terms are built from the
same states. Measured, the heuristic overestimates. `make theory` draws
2000 secret-modulus keys per row and finds the gcd of $h$ terms equal to
$g \mu$ in 0.519 of them for $h = 2$, 0.791 for $h = 3$ and 0.902 for $h = 4$,
below 0.608, 0.832 and 0.924 in every row and closer as $h$ grows. The step
prints these numbers and does not assert them. How many whole words Eve's
rule needs is counted by a test that README step 2 quotes; a header holds 15
or 16.

**Worked example.** Section 8's words give
$\theta_1 = \Delta_1 \Delta_3 - \Delta_2^2 = 12 \cdot (-12) - (-4)^2 = -160$,
and $\theta_2$, $\theta_3$ are $-160$ too: multiples of $g \mu = 80$, with $\gamma = 2$ left over. The full
size key of section 7 has $g = 6$ and gcd exactly $6 \mu$, $\gamma = 1$.
Pinned by the two tests named there and in section 8; `zeta(2)` and
`zeta(4)` are checked against $\pi^2 / 6$ and $\pi^4 / 90$ in
`theory/gcd_rate_test.py`.

## 10. Running the LCG backwards

**Formula.** When $\gcd(\alpha, \mu) = 1$:

```math
\rho_i \equiv \alpha^{-1} (\rho_{i+1} - \beta) \pmod{\mu}
```

This undoes one step: $\alpha \cdot \alpha^{-1} (\rho_{i+1} - \beta) + \beta = \rho_{i+1}$.

**Worked example.** Section 3's key: $5^{-1} \equiv 13 \pmod{16}$, because
$5 \cdot 13 = 65 = 4 \cdot 16 + 1$. From $\rho_1 = 6$:
$13 \cdot (6 - 3) = 39 \equiv 7 = \rho_0$. Section 6's key:
$133 \cdot (69 - 29) = 5320 \equiv 200 \pmod{256}$, its $\rho_0$. Pinned by
`test_the_worked_example_of_the_maths_notes` in `generators/lcg_test.py`
and by section 6's test; `test_previous_undoes_next` checks the step on many
states, and `test_previous_needs_a_multiplier_coprime_to_the_modulus` that
an even multiplier modulo $2^{32}$ cannot be undone.

## 11. The linear feedback shift register

**Definition.** A register of $L$ bits with taps $\tau_1, \dots, \tau_L$ in
$\mathbb F_2$, $\tau_L = 1$. Its state at time $i$ is the window
$(\sigma_i, \dots, \sigma_{i+L-1})$; each step outputs $\sigma_i$ and appends

```math
\sigma_{i+L} = \bigoplus_{j=1}^{L} \tau_j \sigma_{i+L-j}, \qquad T(X) = 1 + \tau_1 X + \dots + \tau_L X^L
```

As a matrix over $\mathbb F_2$, the window moves by the companion matrix,
written $\Omega$ here, which shifts every bit up one place and puts the recurrence in the last
row:

```math
\begin{pmatrix} \sigma_{i+1} \\ \vdots \\ \sigma_{i+L-1} \\ \sigma_{i+L} \end{pmatrix} = \begin{pmatrix} 0 & 1 & & \\ & \ddots & \ddots & \\ & & 0 & 1 \\ \tau_L & \tau_{L-1} & \cdots & \tau_1 \end{pmatrix} \begin{pmatrix} \sigma_i \\ \vdots \\ \sigma_{i+L-2} \\ \sigma_{i+L-1} \end{pmatrix}
```

Expanding the determinant along the first column leaves $\pm \tau_L$, and
over $\mathbb F_2$ the sign does not matter: $\Omega$ is invertible exactly when
$\tau_L = 1$. Then the step runs backwards, solving the recurrence for its
oldest bit:

```math
\sigma_i = \sigma_{i+L} \oplus \bigoplus_{j=1}^{L-1} \tau_j \sigma_{i+L-j}
```

**Worked example.** $L = 4$, $T(X) = 1 + X^3 + X^4$ (taps $\tau_3 = \tau_4 = 1$,
so $\sigma_{i+4} = \sigma_{i+1} \oplus \sigma_i$), start
$\sigma_0, \dots, \sigma_3 = 1, 0, 1, 1$:

```math
\sigma_4 = 0 \oplus 1 = 1, \quad \sigma_5 = 1 \oplus 0 = 1, \quad \sigma_6 = 1 \oplus 1 = 0, \quad \sigma_7 = 1 \oplus 1 = 0, \quad \dots
```

The first 16 bits are `1011 1100 0100 1101`, the bytes `bc 4d` (most
significant bit first), and $\sigma_{15} = \sigma_0$: the period is 15.
Backwards from the window $\sigma_1, \dots, \sigma_4 = 0, 1, 1, 1$:
$\sigma_0 = \sigma_4 \oplus \sigma_1 = 1 \oplus 0 = 1$. Pinned by
`test_the_worked_example_of_the_maths_notes` in `generators/lfsr_test.py`.

## 12. The period of an LFSR

**Definition.** $T(X)$ is irreducible if it is not a product of two
polynomials over $\mathbb F_2$ of degree at least 1, and primitive if, in
addition, the smallest $\lambda \ge 1$ with $T(X) \mid X^\lambda - 1$ is
$2^L - 1$.

**Formula (cited).** With $\tau_L = 1$ the step is invertible, so the
$2^L - 1$ non-zero windows fall into cycles (the zero window stays zero), and
the period is at most $2^L - 1$. It equals $2^L - 1$ for every non-zero start
exactly when $T(X)$ is primitive; for an irreducible $T(X)$ every non-zero
start has the period $\lambda$ of that definition. There are

```math
\frac{\varphi(2^L - 1)}{L}
```

primitive polynomials of degree $L$ (R. Lidl and H. Niederreiter, *Finite
Fields*, Cambridge University Press, 2nd ed. 1997: chapter 3 for the count,
as the number of irreducible polynomials of degree $L$ whose order is
$2^L - 1$; chapter 8 for the periods).

**Worked example.** $L = 4$: $\varphi(15) = 8$, and $8 / 4 = 2$ primitive
polynomials, $1 + X + X^4$ and $1 + X^3 + X^4$, both with period 15. A third,
$1 + X + X^2 + X^3 + X^4$, is irreducible but divides $X^5 - 1$, and its
period is 5. Pinned by `test_published_maximal_polynomials_have_full_period`,
`test_a_polynomial_that_is_not_primitive_has_a_shorter_period` and, for the
count of 3 irreducible against 2 primitive,
`test_irreducible_means_maximal_when_2_to_the_l_minus_1_is_prime`
in `theory/lfsr_count_test.py`. `make theory` steps every tap set for $L$ from
2 to 12 and finds 1, 2, 2, 6, 6, 18, 16, 48, 60, 176, 144 maximal ones,
exactly $\varphi(2^L - 1) / L$; for $L = 11$, $\varphi(2047) = 22 \cdot 88 = 1936$
(2047 is $23 \cdot 89$) and $1936 / 11 = 176$ (`arith/modular_test.py`).

## 13. Why a Mersenne exponent makes every irreducible polynomial primitive

**Claim.** If $2^L - 1$ is prime, every irreducible $T(X)$ of degree $L \ge 2$
is primitive. So an LFSR whose $T(X)$ is irreducible has period $2^L - 1$ from
every non-zero start, and its linear complexity is exactly $L$.

**Proof.**

1. Because $T(X)$ is irreducible of degree $L$, the polynomials modulo
   $T(X)$ form a field $\mathbb{F}_{2^L}$ with $2^L$ elements, and its non-zero elements form
   a group under multiplication with $2^L - 1$ elements.
2. $X$ is a non-zero element of the field: $T(X)$ has degree $L \ge 2$, so it
   does not divide $X$. And $X \ne 1$ there, because $T(X)$ does not divide
   $X - 1$, of degree 1.
3. The order of $X$ in that group, the smallest $\lambda \ge 1$ with
   $X^\lambda = 1$ in the field, which is the smallest $\lambda$ with
   $T(X) \mid X^\lambda - 1$, divides the group's size $2^L - 1$
   (Lagrange's theorem).
4. $2^L - 1$ is prime and the order is not 1 by step 2, so it is $2^L - 1$:
   $T(X)$ is primitive.
5. For the linear complexity: a register of length $L$ produces the
   sequence, so $\Lambda \le L$. The cited theorem (Lidl and Niederreiter,
   chapter 8, on the minimal polynomial of a linear recurring sequence) is
   about the infinite periodic sequence and the characteristic polynomial of
   a recurrence, $X^L T(1/X)$, the reciprocal of $T(X)$: the sequence's
   minimal polynomial, of degree $\Lambda$, divides the characteristic
   polynomial of every recurrence the sequence satisfies, in particular
   $X^L T(1/X)$. That polynomial is irreducible, because $T(X)$ is and has
   constant term 1, and a non-zero sequence has a minimal polynomial of
   degree at least 1, so the minimal polynomial is $X^L T(1/X)$ itself and
   $\Lambda = L$. ∎

For an infinite periodic sequence, then, $\Lambda$ is the degree of the
minimal polynomial. A finite string is different: there a shortest register
can have a $T(X)$ of degree below its length, as at bit 1 of section 15.

All four lengths of the lab are such exponents: $2^{61} - 1$, $2^{89} - 1$,
$2^{107} - 1$ and $2^{127} - 1$ are Mersenne primes. So alice only has to test
irreducibility (Rabin's test, in `arith/gf2.py`), never factor $2^L - 1$.

**Worked example.** $L = 5$: $2^5 - 1 = 31$ is prime, and of the 16
polynomials $1 + \dots + X^5$, exactly 6 are irreducible, all 6 primitive:
$\varphi(31) / 5 = 30 / 5 = 6$. The same holds for $L = 2, 3, 7$ (1, 2 and 18).
At $L = 4$, with $15 = 3 \cdot 5$ not prime, section 12's
$1 + X + X^2 + X^3 + X^4$ is irreducible and not primitive. Pinned by
`test_irreducible_means_maximal_when_2_to_the_l_minus_1_is_prime`
in `theory/lfsr_count_test.py`.

## 14. 2L bits as a linear system

**Definition.** If $L$ is known, $2L$ consecutive bits give $L$ equations
in the $L$ unknown taps: the recurrence at $i = 0, \dots, L - 1$.

**Formula.** Over $\mathbb F_2$, with one row per $i$:

```math
\begin{pmatrix} \sigma_{L-1} & \sigma_{L-2} & \cdots & \sigma_0 \\ \sigma_L & \sigma_{L-1} & \cdots & \sigma_1 \\ \vdots & & & \vdots \\ \sigma_{2L-2} & \sigma_{2L-3} & \cdots & \sigma_{L-1} \end{pmatrix} \begin{pmatrix} \tau_1 \\ \tau_2 \\ \vdots \\ \tau_L \end{pmatrix} = \begin{pmatrix} \sigma_L \\ \sigma_{L+1} \\ \vdots \\ \sigma_{2L-1} \end{pmatrix}
```

When the matrix is invertible the taps are unique, and when $\Lambda = L$
it is (section 15).

**Worked example.** Section 11's 8 bits, $1, 0, 1, 1, 1, 1, 0, 0$, and
$L = 4$:

```math
\begin{aligned}
i = 0: &\quad \sigma_4 = \tau_1 \sigma_3 \oplus \tau_2 \sigma_2 \oplus \tau_3 \sigma_1 \oplus \tau_4 \sigma_0 &&\Longrightarrow\quad 1 = \tau_1 \oplus \tau_2 \oplus \tau_4 \\
i = 1: &\quad \sigma_5 = \tau_1 \sigma_4 \oplus \tau_2 \sigma_3 \oplus \tau_3 \sigma_2 \oplus \tau_4 \sigma_1 &&\Longrightarrow\quad 1 = \tau_1 \oplus \tau_2 \oplus \tau_3 \\
i = 2: &\quad \sigma_6 = \tau_1 \sigma_5 \oplus \tau_2 \sigma_4 \oplus \tau_3 \sigma_3 \oplus \tau_4 \sigma_2 &&\Longrightarrow\quad 0 = \tau_1 \oplus \tau_2 \oplus \tau_3 \oplus \tau_4 \\
i = 3: &\quad \sigma_7 = \tau_1 \sigma_6 \oplus \tau_2 \sigma_5 \oplus \tau_3 \sigma_4 \oplus \tau_4 \sigma_3 &&\Longrightarrow\quad 0 = \tau_2 \oplus \tau_3 \oplus \tau_4
\end{aligned}
```

Solved in full: adding the second and third equations leaves
$\tau_4 = 1$. The first then says $\tau_1 \oplus \tau_2 = 0$, so the second
says $\tau_3 = 1$. The fourth gives $\tau_2 = \tau_3 \oplus \tau_4 = 0$, and
so $\tau_1 = 0$. The taps are $(0, 0, 1, 1)$: $T(X) = 1 + X^3 + X^4$, the
register that made the bits, and the only one of length 4 that fits.
Pinned by `test_the_unique_worked_example_of_the_maths_notes` in
`arith/berlekamp_massey_test.py`, which also checks by trying every register
that no other of length 4 or less produces these bits.

## 15. Berlekamp-Massey

**Definition.** The linear complexity $\Lambda(\sigma)$ of a bit string is the
length of the shortest LFSR that produces it (a register of length $\Lambda$
produces $\sigma$ if its first $\Lambda$ bits are the window and the
recurrence holds on every later bit). Berlekamp-Massey finds $\Lambda$ and a
$T(X)$ without knowing $L$, reading one bit at a time.

**Formula.** Before bit $\nu$ it holds a register $(\Lambda, T)$ that produces
bits $0$ to $\nu - 1$. It computes the discrepancy, written
$\mathrm{disc}_\nu$ (a local name), which is 1 when that register gets bit
$\nu$ wrong:

```math
\mathrm{disc}_\nu = \sigma_\nu \oplus \bigoplus_{j=1}^{\Lambda} \tau_j \sigma_{\nu-j}
```

If it is 0 the register also produces bit $\nu$. Otherwise it adds to $T(X)$
a shifted copy of the polynomial it held before its last length change,
which cancels the discrepancy; if $2 \Lambda \le \nu$ the length becomes
$\nu + 1 - \Lambda$. That is $O(\nu^2)$ bit operations for $\nu$ bits.
J. L. Massey ("Shift-register synthesis and BCH decoding", *IEEE
Transactions on Information Theory* 15(1), 1969) proved that the result is a
shortest register, and that once at least $2 \Lambda$ bits are known, the
shortest register is the only one of its length (cited). With fewer bits,
several registers of that length can fit, and they disagree about what comes
next.

**Worked example, unique.** Section 11's bits, $2 \cdot 4 = 8$ of them. The
register after each bit:

| bit $\nu$ | $\sigma_\nu$ | $\mathrm{disc}_\nu$ | $\Lambda$ | $T(X)$ |
| --- | --- | --- | --- | --- |
| 0 | 1 | 1 | 1 | $1 + X$ |
| 1 | 0 | 1 | 1 | $1$ |
| 2 | 1 | 1 | 2 | $1 + X^2$ |
| 3 | 1 | 1 | 2 | $1 + X + X^2$ |
| 4 | 1 | 1 | 3 | $1 + X$ |
| 5 | 1 | 0 | 3 | $1 + X$ |
| 6 | 0 | 1 | 4 | $1 + X + X^2 + X^3 + X^4$ |
| 7 | 0 | 1 | 4 | $1 + X^3 + X^4$ |

The profile, $\Lambda$ after each bit, is 1, 1, 2, 2, 3, 3, 4, 4, and the
final register is section 14's. (For a finite string a length can exceed the
degree of $T(X)$, see section 13: at bit 1 the register of length 1 with
$\tau_1 = 0$ says $\sigma_1 = 0$.)
Pinned row by row by `test_the_unique_worked_example_of_the_maths_notes` in
`arith/berlekamp_massey_test.py`.

**Worked example, too few bits.** The 9 bits $0, 0, 1, 1, 0, 1, 1, 1, 0$ have
$\Lambda = 5$, and 9 is less than $2 \cdot 5$. Two registers of length 5
produce them: $1 + X^3 + X^5$ (which Berlekamp-Massey returns, so
$\sigma_{i+5} = \sigma_{i+2} \oplus \sigma_i$) and $1 + X^2 + X^4 + X^5$. They
part at the next bit: the first gives
$\sigma_9 = \sigma_6 \oplus \sigma_4 = 1 \oplus 0 = 1$, the second
$\sigma_9 = \sigma_7 \oplus \sigma_5 \oplus \sigma_4 = 1 \oplus 1 \oplus 0 = 0$.
This is why Eve waits for $2 \Lambda$ bits, plus a margin of 64 against a
string that only looks short. Pinned by
`test_the_ambiguous_example_of_the_maths_notes` in the same file;
`make theory` shows the same at scale: with $2L$ bits the next bit was
never wrong, with $2L - 1$ bits it was wrong in 108 to 111 of 200 trials,
about as often as a coin flip.

In my seed-1 run the header's 512 bits gave $\Lambda = 61$, reached by bit 121
and unchanged over the other 391 bits, accepted because
$2 \cdot 61 + 64 = 186 \le 512$.

## 16. Linear complexity of random bits

**Formula (cited).** For $\nu$ independent uniform bits (R. A. Rueppel,
*Analysis and Design of Stream Ciphers*, Springer, 1986):

```math
\mathbb{E}[\Lambda] = \frac{\nu}{2} + \frac{4 + (\nu \bmod 2)}{18} - 2^{-\nu} \left( \frac{\nu}{3} + \frac{2}{9} \right)
```

So the profile of random bits climbs along the line $\nu / 2$, while an
LFSR's stops at $L$ after $2L$ bits.

**Worked example.** $\nu = 2$: the strings 00, 01, 10, 11 have $\Lambda$ = 0,
2, 1, 1 (a zero then a one needs length 2; 10 is produced by length 1 with
$\tau_1 = 0$), mean 1; the formula gives
$1 + \tfrac{4}{18} - \tfrac{1}{4} \cdot \tfrac{8}{9} = 1$. Pinned by
`test_expected_complexity_equals_the_average_over_every_string` in
`theory/complexity_test.py`, which averages over every string for $\nu$ up
to 10. For $\nu = 512$ the formula gives 256.222; `make theory` measured
256.080 in my run, over 200 strings of operating-system bits.

The LCG's bits climb like random bits (`make report`: 1024 after 2048 bits)
because the LCG is linear over $\mathbb Z_\mu$, not over $\mathbb F_2$: the
carries of the multiplication mix bits in a way no short XOR recurrence
follows. Passing this test did not protect it from section 7.

## 17. Reading a disk image backwards

**Definition.** A tar archive ends in at least two 512-byte blocks of zeros
(the POSIX ustar format), and the vault encrypts the whole archive with one
keystream from byte 0. Where the plaintext is zero, $c_i = 0 \oplus z_i = z_i$.

**Formula.** For an image of $N$ bytes, the last 1024 are keystream bytes
$N - 1024$ to $N - 1$:

```math
\text{LCG words } \frac{N - 1024}{4} \text{ to } \frac{N}{4} - 1, \qquad \text{LFSR bits } 8 (N - 1024) \text{ to } 8N - 1
```

Eve solves the generator there (sections 7 and 15), then runs it backwards
(sections 10 and 11) to byte 0.

**Worked example.** On seed 1 the archive has $N = 30720$ bytes, so the tail
is bytes 29696 to 30719: words 7424 to 7679 (256 words, 253 terms) and bits
237568 to 245759. The first tail word is $\rho_{7425}$; one step back gives
$\rho_{7424}$, the last state in front of the tail, and 7424 more give
$\rho_0$, the key's start. The LFSR's window at bit 237568 steps back 237568
times to $\sigma_0, \dots, \sigma_{60}$. For both images `make verify` found
the SHA-256 of Eve's archive equal to the vault's.

## 18. The number of keys is not the work

**Formula.** If every key in $\mathcal{K}$ is equally likely, trying keys one
by one finds the right one after $(\lvert \mathcal{K} \rvert + 1) / 2$ trials
on average. With $H(\mathcal{K}) = \log_2 \lvert \mathcal{K} \rvert$:

```math
\mathbb{E}[\text{trials}] = \frac{2^{H(\mathcal{K})} + 1}{2} \approx 2^{H(\mathcal{K}) - 1}
```

**Counting alice's keys.** The programs label each key with its storage size,
the bits its numbers are written in ("96 bits", "128 bits", "2L = 122 bits").
Her rules allow fewer keys than that:

- **Public modulus**, stored in 96 bits. $\alpha \equiv 1 \pmod 4$
  below $2^{32}$, with $\alpha = 1$ excluded: $2^{30} - 1$ choices;
  $\beta$ odd: $2^{31}$; $\rho_0$ anything: $2^{32}$. Together
  $(2^{30} - 1) \cdot 2^{63} \approx 2^{93}$ keys, about $2^{92}$ trials.
- **LFSR with** $L = 61$, stored in $2L = 122$ bits. Both end coefficients of
  $T(X)$ are 1, and $T(X)$ must be irreducible. Since 61 is prime, there are
  $(2^{61} - 2) / 61 \approx 2^{55.1}$ irreducible polynomials of degree 61
  (the count of irreducible polynomials, Lidl and Niederreiter, chapter 3),
  all with constant term 1. The state is any non-zero window, $2^{61} - 1$
  choices. Together about $2^{116.1}$ keys, about $2^{115}$ trials.
- **Secret modulus**, stored in 128 bits. $\mu$ has $2^{31} - 1$ choices,
  $\alpha$ is one of the $\varphi(\mu) - 1$ coprime values other than 1
  (on average about $6 / \pi^2$ of $\mu$), $\beta$ and $\rho_0$ are below
  $\mu$: about $2^{125}$ keys, a little fewer after the redraws for a short
  period.

**Worked example.** Step 1's key: about $2^{92} \approx 5 \cdot 10^{27}$ trials.
Eve's solve took two subtractions, one Euclid run on 32-bit numbers (a few
dozen divisions), two multiplications and 13 checks. The LFSR's key on seed 1:
about $2^{115}$ trials; Berlekamp-Massey on the 512 header bits costs at most
$512^2 = 262144$ bit operations. The lab prints the storage size beside the
known bytes used in every break for this reason: the number of keys says how
hard a key is to guess, not how hard it is to compute from what the generator
gives away.

## 19. The comparison keystream

**Definition.** Block $j$, counting from 0, is SHA-256 of the 32-byte key
followed by $j$ as eight bytes, most significant first; the keystream is the
blocks in order.

**What is measured.** Nothing in this construction is linear over
$\mathbb Z_\mu$ or $\mathbb F_2$ in the way sections 6 to 15 use. In my
seed-1 run the gcd of the header's terms was 1 (no modulus between $2^{31}$
and $2^{32}$ divides it), and the shortest register for its 512 header bits
had length 255, against the at most $(512 - 64) / 2 = 224$ at which Eve
accepts one. On 4096 bits of the disk image's tail it was 2046, close to
$\nu / 2 = 2048$, and that register, run forward, matched 2050 of the next
4096 bits, where guessing matches about 2048. These numbers say that the
two attacks of this lab do not recover this keystream, and nothing more; what
else can be tried against a keystream is part 4.
