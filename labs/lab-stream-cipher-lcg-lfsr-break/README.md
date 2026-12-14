# Cryptography from zero, part 3: stream ciphers from an LCG and an LFSR, rebuilt from known bytes

This is part 3 of "Cryptography from zero", a nine-part series that builds
modern cryptography up one idea at a time.
[Part 2](../lab-xor-one-time-pad-break/) proved the one-time pad perfectly
secret and broke every shortcut around its one demand, a key as long as
everything ever sent, used once. It ended on a rule, never reuse a keystream,
and a problem: such a key is not practical. This lab takes the way out
everyone reaches for, a short key that a generator stretches into a
keystream. Alice builds two classic generators, a linear congruential
generator (LCG) and a linear feedback shift register (LFSR), and never uses a
keystream byte twice. Eve, holding no key, still reads the tapped network and
the encrypted disk images, because both generators are linear: a few known
bytes of plaintext give her keystream, from which she solves for the whole
generator and runs it forwards and backwards.

Everything attacked here is built by the lab itself, in containers on your
own machine, with a public-domain novel as the plaintext. Nothing here targets
anyone else's system.

## Prerequisites

- Docker with Compose v2 (tested with Docker 28.3.2 and Compose v2.39.1).
- GNU Make (tested with 3.81, the version macOS ships).
- A few GB of free disk space for the image, and about five minutes for the
  full unattended run.

Nothing else: Python, the libraries and the quality tools all live in the
container image.

## Run it

The short path builds the image, runs every step on five different scenarios
and checks every result:

```bash
make up
make e2e
```

`make e2e` prints every step and ends with a summary line such as
`e2e summary: 5 of 5 seeds passed, repeatable findings: yes, checks passed: 255 of 255, 241s`.
A failed check is named with its seed and step. The rest of this README is the
long path: the same steps one at a time, with the mathematics next to each.

## The lecture

`make help` lists the steps in the order below; each runs in a container.
Make prints the `docker compose` command it runs, and Compose adds status
lines (`Container ... Running`) that I've left out; everything else below is
pasted from my seed-1 run, with long tables cut where a `...` line says so.

As in part 2, the seed fixes only the scenario (which messages are sent, and
the length of the LFSR), while every key is drawn fresh from the operating
system's random source by `make keys`. Lines showing keystream, ciphertext or
key numbers, or computed from them, change from run to run, and I name them
under each output; every other line you will see exactly as printed here.

### The cast and what each one can see

Seven roles, one image, separated only by what each container mounts
(`compose.yaml`). This table is the lab's threat model.

| Role | Keys and sent record | Messages and sample folder | Capture | Disk images | Findings | Network |
| --- | --- | --- | --- | --- | --- | --- |
| alice, the sender | read-write | reads the messages | – | – | – | `lab` |
| bob, the receiver | read-only | – | – | – | – | `lab` |
| wire, the tapped relay | – | – | read-write | – | – | `lab` |
| vault, which seals the disk | read-only | reads the sample folder | – | read-write | – | none |
| eve, the attacker | – | – | read-only | read-only | read-write | none |
| verifier, the judge | read-only | reads the sample folder | – | – | read-only | none |
| reporter, for `make report` | – | – | – | – | – | none |

**Keys and sent record** also counts the keystream bytes each key has used.
**Messages** is `corpus/messages.txt`; **capture** is offsets and ciphertext
only. The reporter draws keys of its own and writes only into `output/`. The
`lab` network has no route to the internet.

Eve gets what a real attacker would have: the ciphertext that crossed the
wire, the stolen disk images, and the public scheme: the header every message
starts with, the frame layout, which generator family each capture and image
used, the word and bit order below, and how a tar archive ends. She never sees
a key, a message body, the seed or the network; see
[The walls around Eve](#the-walls-around-eve-make-isolation).

### Notation

Used in this README, in [MATHS.md](MATHS.md) and in the code comments (in
plain text there: `rho_{i+1} = (alpha * rho_i + beta) mod mu`,
`sigma_{i+L} = XOR_j tau_j * sigma_{i+L-j}`). The rows up to $\delta$ are
parts 1 and 2's, unchanged, and keep their meaning; the rest are new.
Textbooks usually write the LCG as $x_{n+1} = (a x_n + c) \bmod m$ and the
LFSR with $s_n$, $c_i$ and $C(x)$, but in this series those letters already
mean the alphabet size, the message, the ciphertext and a single symbol, so
everything that belongs to a generator gets a Greek letter of its own.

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

### One convention for words and bits

Used by alice, Eve, the tests and [MATHS.md](MATHS.md) alike:

- **LCG.** The key holds $\rho_0$, which is never output. Keystream word $i$
  (from 0) is $\rho_{i+1}$, written as four bytes, most significant first, so
  keystream byte $o$ lies in word $\lfloor o / 4 \rfloor$.
- **LFSR.** The key holds $\sigma_0, \dots, \sigma_{L-1}$, the first $L$
  keystream bits. Bit $i$ sits in byte $\lfloor i / 8 \rfloor$ at the bit of
  value $2^{7 - (i \bmod 8)}$: most significant bit first.
- **The cipher** is part 2's XOR on bytes, $c = m \oplus z$.

### Before step 1: start the lab and draw the keys

`make up` builds the image and starts bob and the wire. `make keys` removes
every volume (keys, capture, images, findings), restarts bob and the wire and
draws every key; it is also how you start over at any point.

```bash
make up
make keys SEED=1
```

What you should see from `make keys` (Compose's own lines cut to `...`):

```text
docker compose --profile steps down --volumes --remove-orphans
...
docker compose up -d --wait
...
docker compose --profile steps run --rm alice app keys --seed 1
Keys drawn for seed 1
  lcg-wire         LCG, public modulus, 96 bits (alpha, beta, rho_0)
  lcg-secret-wire  LCG, secret modulus, 128 bits (mu, alpha, beta, rho_0)
  lfsr-wire        LFSR, 122 bits (2L: taps and state)
  control-wire     control, 256 bits (SHA-256 key)
  lcg-disk         LCG, secret modulus, 128 bits (mu, alpha, beta, rho_0)
  lfsr-disk        LFSR, 122 bits (2L: taps and state)
  control-disk     control, 256 bits (SHA-256 key)
  LFSR length      L = 61
  stored           in the key store, readable by alice, bob, the vault and the checks, never by eve
Previous captures, images and findings were cleared.
```

Every scene has its own key, never printed. The seed fixes the register
length, $L = (61, 89, 107, 127)$ at position $(\text{seed} - 1) \bmod 4$, so
seeds 1 to 4 meet all four. How alice draws a good key:

- **LCG, public modulus.** $\mu = 2^{32}$, $\alpha \equiv 1 \pmod 4$ and not 1,
  $\beta$ odd, $\rho_0$ anything: the Hull-Dobell conditions for $2^{32}$, so
  the state runs through all $2^{32}$ values before it repeats.
- **LCG, secret modulus.** $\mu$ is drawn between $2^{31}$ and $2^{32}$, so it
  still needs the whole four-byte word; $\alpha$ is coprime to $\mu$ and not 1,
  so the step can be undone; $\beta$ and $\rho_0$ are anything below $\mu$. A
  key whose state returns to an earlier one within $2^{16}$ words is drawn
  again. That bound, 262,144 keystream bytes, is all the period this lab claims
  for the key, and a send that would pass it is refused.
- **LFSR.** The taps are drawn, with $\tau_L = 1$, until $T(X)$ is irreducible
  over $\mathbb{F}_2$ (tested from scratch in `src/app/arith/gf2.py`). For
  61, 89, 107 and 127, $2^L - 1$ is a prime, so every irreducible $T(X)$ gives
  the longest period, $2^L - 1$, without factoring anything
  ([proof](MATHS.md#13-why-a-mersenne-exponent-makes-every-irreducible-polynomial-primitive)).
  A zero start state, which gives only zeros, is drawn again.

### Step 1: the LCG, with a public modulus

**The idea.** A generator $G$ stretches a short key $k$ into a keystream
$z = G(k)$, used as part 2's pad. With far fewer keys than messages perfect
secrecy is gone; what is asked of $G$ instead is that nobody can predict its
next bit from the ones before better than a coin flip. The oldest generator
is one line of modular arithmetic.

**Definition.** The LCG multiplies, adds and reduces; its states, four bytes
each, are the keystream:

```math
\rho_{i+1} = (\alpha \rho_i + \beta) \bmod \mu, \qquad z = \rho_1 \Vert \rho_2 \Vert \rho_3 \Vert \dots
```

Every message starts with the same public header, and wherever Eve knows the
plaintext she knows the keystream, $z_i = c_i \oplus m_i$.

```bash
make lcg
```

**What you should see:**

```text
docker compose --profile steps run --rm alice app send lcg
Generator: LCG, rho_{i+1} = (alpha * rho_i + beta) mod 2^32: the modulus is public
  header  From: alice\nTo: bob\nContent-Type: text/plain; charset=us-ascii\n\n
  message  offset  length                                                       ciphertext
        1       0     278  147ae2d8249959ac82f081799b2ff9ae72a3d0db877e8688050552e296a4...
        2     278     264  86cec2fabaaf4c365ba92ff9e8422d4d7917e77bda04abde1da89ae07230...
...
        8    1788     287  08f363bfdfcf7c993865620aae103a932b9edfc48931f565bf193b110c4b...
bob opened 8 of 8 messages
keystream bytes used so far: 2075
each message starts where the previous one ended: yes
bytes used so far equal the end of the last message: yes
```

*Changes from run to run: the `ciphertext` column.*

**What happened.** Eight messages (the 64-byte header and 120 to 240 bytes of
the book) went out back to back in one keystream, none used twice, and bob
opened all eight. Each frame carries its keystream offset in clear: where a
message starts, not what the keystream is.

**Run it twice.** A generator does not run out, so a second `make lcg` (or
`lcg-secret`, `lfsr`) continues: alice prints `continues at keystream byte
2075; nothing starts again`, and the capture holds the new session. Run the
break again too; `make verify` reminds you.

**Break it.** XOR under the header gives 16 keystream words, the states
$\rho_1$ to $\rho_{16}$. Subtracting consecutive states removes $\beta$, and
each difference is $\alpha$ times the one before:

```math
\Delta_{i+1} \equiv \alpha \Delta_i \pmod{\mu} \quad\Longrightarrow\quad \alpha \equiv \Delta_{i+1} \Delta_i^{-1}, \qquad \beta \equiv \rho_{i+1} - \alpha \rho_i \pmod{\mu}
```

Under $\mu = 2^{32}$ and alice's key rule every $\Delta_i$ is odd, so it has an
inverse, and three words fix $\alpha$ and $\beta$ uniquely.

```bash
make break-lcg
```

**What you should see:**

```text
docker compose --profile steps run --rm eve app break lcg
Known plaintext: the public header of the first captured lcg message
  header      From: alice\nTo: bob\nContent-Type: text/plain; charset=us-ascii\n\n
  offset      keystream byte 0 (sent in clear in the frame)
  keystream z = c XOR m under the header, 64 bytes:
    52088db51eb938c0eb93e473cf40c38e
...
Whole keystream words: 16, keystream words 0 to 15, i.e. the states rho_1 to rho_16
   state     decimal         hex  Delta to the next
   rho_1  1376292277  0x52088db5         -860837109
   rho_2   515455168  0x1eb938c0         3436882867
   rho_3  3952338035  0xeb93e473         -475209957
...
  rho_16  2713881986  0xa1c28d82
Solving Delta_1 = alpha * Delta_0 (mod 2^32) from the first 3 words
  alpha       2276305657
  beta        (rho_2 - alpha * rho_1) mod 2^32 = 1878798771
  check       13 of 13 other header words follow from them
  rho_0       1133783698, 1 step back from rho_1
key: 96 bits (alpha, beta, rho_0); known plaintext used: 64 bytes of one header
The rebuilt generator reproduces the header of 7 of 7 other messages
  message 1   h him, to lay his private actions open to the world. His cha...
...
  message 8   y, "I believed myself perfectly calm and cool, but I am sinc...
Predicted keystream: the 64 bytes after the capture, from byte 2075, which alice has not used yet
    cf9e29c50a71377c6df83d99b8b552e5
...
```

*Changes from run to run: the keystream lines, the table of states, `alpha`,
`beta`, `rho_0` and the predicted keystream.*

**Why it worked.** Three words gave $\alpha$ and $\beta$, the other 13 header
words check them, and one step back gives $\rho_0$: the whole 96-bit key, from
12 known bytes. It reads every body, and its next 64 bytes are keystream alice
has not used yet (`make verify` compares them).
Worked examples: [MATHS.md, the LCG](MATHS.md#3-the-linear-congruential-generator),
[Euclid and inverses](MATHS.md#5-euclid-inverses-and-linear-congruences) and
[why the differences are odd](MATHS.md#6-solving-the-lcg-under-the-public-modulus).

### Step 2: hide the modulus

**The idea.** Alice keeps $\mu$ secret too, so Eve cannot even reduce.

**Definition.** Computed from the known states as plain integers, every term
$\theta_i$ is a multiple of $\mu$, because $\Delta_{i+1} \equiv \alpha \Delta_i$
and $\Delta_{i+2} \equiv \alpha^2 \Delta_i$:

```math
\theta_i = \Delta_i \Delta_{i+2} - \Delta_{i+1}^2 \equiv \alpha^2 \Delta_i^2 - \alpha^2 \Delta_i^2 = 0 \pmod{\mu}
```

So $\mu$ divides the gcd of a few terms, which is $\mu$ times a small
cofactor. Eve removes the cofactor with the public format's bounds: $\mu$ lies
between $2^{31}$ and $2^{32}$ and above every known word, and the recurrence
must hold on every known word with a multiplier coprime to $\mu$ (alice's own
key rule). Of the divisors that pass, she takes the largest.

```bash
make lcg-secret
make break-lcg-secret
```

`make lcg-secret` prints step 1's table again (1893 bytes on seed 1, bob
opened 8 of 8), under `... mod mu: the modulus is secret too`. The break:

```text
docker compose --profile steps run --rm eve app break lcg-secret
Known plaintext: the public header of the first captured lcg-secret message
...
Whole keystream words: 16, keystream words 0 to 15, i.e. the states rho_1 to rho_16
...
Secret modulus: gcd of the terms Delta_i * Delta_{i+2} - Delta_{i+1}^2
  terms       13
  gcd         2650564205
  mu          2650564205 (0x9dfc666d), the largest divisor that fits every word
  cofactor    gcd / mu = 1
Solving Delta_{i+1} = alpha * Delta_i (mod mu) for all 14 pairs of consecutive differences at once
  alpha       314333463
  beta        (rho_2 - alpha * rho_1) mod mu = 569551722
  rho_0       782642518, 1 step back from rho_1
key: 128 bits (mu, alpha, beta, rho_0); known plaintext used: 64 bytes of one header
The rebuilt generator reproduces the header of 7 of 7 other messages
...
Predicted keystream: the 64 bytes after the capture, from byte 1893, which alice has not used yet
...
```

*Changes from run to run: everything cut to `...` but the messages, `gcd`,
`mu`, `cofactor`, `alpha`, `beta`, `rho_0`, and on some key draws an extra
line under `beta` (below).*

**Why it worked.** Thirteen terms gave the modulus itself, and the rest is
step 1 modulo $\mu$. Two points of this attack are usually stated loosely; this
lab found both by counting every small case (all 53,144 keys with
$\mu \le 24$, in `src/app/attacks/lcg_corrections_test.py`):

1. **Several multipliers can fit, and all of them are right.** When
   $g = \gcd(\Delta_0, \mu) > 1$, the congruence
   $\Delta_1 \equiv \alpha' \Delta_0 \pmod{\mu}$ has $g$ solutions, and no
   further output picks one out: every later difference is a multiple of $g$
   too, so each solution, with $\beta' = \rho_1 - \alpha' \rho_0$, generates the
   same forward sequence from the same state as alice's key. Eve's $\alpha'$
   need not be alice's $\alpha$. She takes the smallest one coprime to $\mu$,
   because only an invertible multiplier can be run backwards (alice's own is
   one, so one exists).
2. **The gcd is a multiple of $g \mu$, not only of $\mu$.** Each term carries
   the factor $g$ on top of $\mu$, which is why Eve divides out a small
   cofactor with the format's bounds instead of taking the gcd as $\mu$.

Seed 1's key has $g = 1$. On about two key draws in five $g > 1$, and the
break then shows it, as in this seed-4 run of mine:

```text
  cofactor    gcd / mu = 6
...
  beta        (rho_2 - alpha * rho_1) mod mu = 1388816526
  6 multipliers fit this congruence; all of them generate the same keystream
```

The `multipliers fit` line is how you recognise the case, and the cofactor is
then a multiple of $g$. `make verify` then asks for $\alpha$ only
modulo $\mu / g$, and for $\mu$, $\rho_0$ and the keystream exactly. Proofs:
[MATHS.md, the modulus from a gcd](MATHS.md#7-the-secret-modulus-from-a-gcd),
[several multipliers](MATHS.md#8-when-several-multipliers-fit) and
[the factor g](MATHS.md#9-the-gcd-carries-the-factor-g).

How many terms are needed? For independent random integers, $h$ cofactors
would share no factor with probability $1/\zeta(h)$: 0.608 for two, 0.832 for
three. That is a heuristic, and here it overestimates, because consecutive
terms are built from the same states; step 5 measures by how much. On 20,000
random keys Eve's rule needed at most 10 whole words, and a header holds 15
or 16.

### Step 3: the LFSR

**The idea.** A register of $L$ bits: each step outputs the oldest bit and
feeds back the XOR of some of them. It is cheap in hardware, has a long
provable period, and is linear over $\mathbb{F}_2$.

**Definition.** With taps $\tau_1, \dots, \tau_L$ and $\tau_L = 1$:

```math
\sigma_{i+L} = \bigoplus_{j=1}^{L} \tau_j \sigma_{i+L-j}, \qquad T(X) = 1 + \tau_1 X + \tau_2 X^2 + \dots + \tau_L X^L
```

The linear complexity $\Lambda(\sigma)$ is the length of the shortest LFSR
that produces $\sigma$. Berlekamp-Massey finds $\Lambda$ and a $T(X)$ from
$\nu$ bits in $O(\nu^2)$ bit operations, and once it has seen $2\Lambda$ bits
its register is the only one of that length.

```bash
make lfsr
make break-lfsr
```

`make lfsr` prints step 1's table (1929 bytes on seed 1, bob opened 8 of 8)
under `Generator: LFSR: its length, taps and state are all secret`. The break,
with the taps cut (the line `T(X)` shows them):

```text
docker compose --profile steps run --rm eve app break lfsr
Known plaintext: the public header of the first captured lfsr message
  header      From: alice\nTo: bob\nContent-Type: text/plain; charset=us-ascii\n\n
  offset      keystream byte 0 (sent in clear in the frame)
  keystream z = c XOR m under the header, 64 bytes:
    d85a01cf22cc4c4e8ab789b52cba969e
...
Known keystream bits: 512
Linear complexity profile: the shortest register for the first n bits
    n  Lambda
   64      32
  122      61
  123      61
  128      61
  384      61
  512      61
  the shortest register that produces the first 118 bits has length 61; the other 394 bits did not lengthen it
  L           61
...
  T(X)        X^61 + X^60 + X^59 + X^56 + X^51 + X^49 + X^46 + X^45 + X^44 +
              X^43 + X^42 + X^41 + X^37 + X^35 + X^34 + X^33 + X^29 + X^28 +
              X^26 + X^24 + X^23 + X^21 + X^20 + X^19 + X^18 + X^16 + X^14 +
              X^10 + X^9 + X^8 + X^6 + X^4 + X^3 + X + 1
  accepted    2L + 64 = 186 <= 512 known bits, and tau_L = 1
  state       0x1b0b4039e4598989 = sigma_0 .. sigma_{L-1}; no steps back: the header starts at keystream bit 0
key: 2L = 122 bits (taps and state); known plaintext used: 64 bytes of one header
The rebuilt generator reproduces the header of 7 of 7 other messages
  message 1   ing day arrived; and Jane and Elizabeth felt for her probabl...
...
Predicted keystream: the 64 bytes after the capture, from byte 1929, which alice has not used yet
...
```

*Changes from run to run: the keystream lines, the `Lambda` at 64 bits, the
bit count under the profile (118 here), the taps, `T(X)`, `state` and the
predicted keystream. `L` changes with the seed only.*

**Why it worked.** The profile climbs about one cell per two bits, reaches 61
and stays there for the other 394 bits: Eve was never told $L$, the profile
showed it. She accepts a register only if $2L$ plus a margin of 64 bits fits
in what she knows ($186 \le 512$), which a random-looking string, whose
shortest register is about half its length, never does; and only with
$\tau_L = 1$, which she needs to step back. That gives the whole key, a
secret length included, from 64 bytes. Worked examples:
[MATHS.md, the LFSR](MATHS.md#11-the-linear-feedback-shift-register),
[the 2L linear system](MATHS.md#14-2l-bits-as-a-linear-system) and
[Berlekamp-Massey](MATHS.md#15-berlekamp-massey).

### Step 4: the disk, read backwards

**The idea.** The vault packs `sample-folder/` into a tar archive and XORs it
with one keystream from its first byte, once under a secret-modulus LCG and
once under an LFSR; no keystream byte is used twice. But a tar archive ends in
at least two blocks of 512 zero bytes, which is public knowledge about the
format, and $0 \oplus z_i = z_i$: the end of each image is keystream.

**Definition.** Eve solves the generator on the last 1024 bytes and runs it
in reverse to the first byte:

```math
\rho_i = \alpha^{-1} (\rho_{i+1} - \beta) \bmod \mu, \qquad \sigma_i = \sigma_{i+L} \oplus \bigoplus_{j=1}^{L-1} \tau_j \sigma_{i+L-j}
```

The first needs $\gcd(\alpha, \mu) = 1$, the second $\tau_L = 1$; alice's key
rules guarantee both, and Eve's solvers insist on them.

```bash
make disk
```

**What you should see:**

```text
docker compose --profile steps run --rm vault app seal disk
Sealed the sample folder under the LCG with a secret modulus keystream
  image           disk-lcg.img
  archive         30720 bytes, 60 sectors
  first 16 bytes  2ad7f5131e1d047df317de1badd9734a
  last 16 bytes   833a1f5b6a0846fe5266bc919e5a2406
Sealed the sample folder under the LFSR keystream
  image           disk-lfsr.img
  archive         30720 bytes, 60 sectors
  first 16 bytes  4b4f032fb4defb682f6914827ebe5daf
  last 16 bytes   5db806f8abc45aa05f65b8ea51275936
A tar archive ends in zero bytes, so the last bytes of each image are keystream bytes themselves.
docker compose --profile steps run --rm vault app open disk
Opened disk-lcg.img
          file                                                            sha256  matches the sample folder
   letters.txt  3888a84cc2a858dccb421d36662195f42b964058ea9345eb21a668390a3876c4                        yes
...
      todo.txt  cd94bf0f058b2401e9650a203a8dd40a3700f4f8d033410de675d61e4fc8a69a                        yes
Opened disk-lfsr.img
...
```

*Changes from run to run: the `first 16 bytes` and `last 16 bytes` lines.
Both images open with four rows, one per file, each `yes`.*

A second `make disk` under the same keys seals nothing (see
[When a step fails](#when-a-step-fails)): sealing a changed folder from the
start of the same keystream would be part 2's snapshot mistake.

**Break it.**

```bash
make break-disk
```

**What you should see** (the LFSR half cut where it repeats the LCG half or
step 3):

```text
docker compose --profile steps run --rm eve app break disk
Image disk-lcg.img: 30720 bytes, 60 sectors of 512 bytes
Public fact: a tar archive ends in at least two blocks of 512 zero bytes, so the last 1024 bytes of the image, bytes 29696 to 30719, are c = 0 XOR z: keystream itself
...
Secret modulus, from 256 whole words (keystream words 7424 to 7679): gcd of Delta_i * Delta_{i+2} - Delta_{i+1}^2
  terms       253
  gcd         2981584131
  mu          2981584131 (0xb1b75d03), the largest divisor that fits every word
  cofactor    gcd / mu = 1
  alpha       1751193424
  beta        (rho_7426 - alpha * rho_7425) mod mu = 1280440144
key: 128 bits (mu, alpha, beta, rho_0); known keystream used: 1024 bytes at the end of the image
Running the generator backwards from sector 57 to sector 0
  step  rho_i = alpha^-1 * (rho_{i+1} - beta) mod mu, one step per word
  sector 57  ...............................................................
  sector 46  To do..- water the plants.- return the library books.- draft...
  sector 0   letters.txt....................................................
  rho_0       1285818125, 7424 steps back from the tail
  files   4: letters.txt, notes.txt, readings.csv, todo.txt
  sha256  574c024382a919e5f52a8fa968452fcde5636a578b15baa65cf144b06986fcda
The first header's magic reads ustar: yes

Image disk-lfsr.img: 30720 bytes, 60 sectors of 512 bytes
...
Berlekamp-Massey on the tail's 8192 known bits
  L           61
...
  accepted    2L + 64 = 186 <= 8192 known bits, and tau_L = 1
key: 2L = 122 bits (taps and state); known keystream used: 1024 bytes at the end of the image
Running the generator backwards from sector 57 to sector 0
  step  sigma_i = sigma_{i+L} XOR (XOR over j = 1..L-1 of tau_j * sigma_{i+L-j}), one step per bit
...
  state       0x04e54eeb7a359108 (sigma_0 .. sigma_{L-1}), 237568 steps back from the tail
  files   4: letters.txt, notes.txt, readings.csv, todo.txt
  sha256  574c024382a919e5f52a8fa968452fcde5636a578b15baa65cf144b06986fcda
The first header's magic reads ustar: yes
```

*Changes from run to run: the tail bytes (cut), `gcd`, `mu`, `cofactor`,
`alpha`, `beta`, `rho_0`, `state`, and the cut taps and `T(X)`. The archive's SHA-256 does not: it is the vault's archive.*

**Why it worked.** The last 1024 bytes are words 7424 to 7679 of the LCG's
keystream and bits 237568 to 245759 of the LFSR's. Eve solved each generator
there, then stepped back 7424 words and 237568 bits to the start state,
decrypting every sector on the way. No keystream was reused; known plaintext
at the end and a generator that runs backwards were enough. Worked examples: [MATHS.md, running backwards](MATHS.md#10-running-the-lcg-backwards)
and [the disk](MATHS.md#17-reading-a-disk-image-backwards).

### Step 5: the theory, by counting

**The idea.** Both breaks rest on statements about periods, how many bits pin
a register down, what random bits look like and how fast a gcd finds a
modulus. This step checks the first four by exact counting on small cases and
measures the fifth. For $\nu$ random bits the expected linear complexity is
(cited in MATHS.md):

```math
\mathbb{E}[\Lambda] = \frac{\nu}{2} + \frac{4 + (\nu \bmod 2)}{18} - 2^{-\nu} \left( \frac{\nu}{3} + \frac{2}{9} \right)
```

In Eve's container, since it needs no key:

```bash
make theory
```

**What you should see:**

```text
docker compose --profile steps run --rm eve app theory
1. Period of the LCG modulo 2^8
Every pair (alpha, beta) is stepped from the state 0 until it returns; a full period is a return after exactly 2^8 steps and not before. The count is compared with the Hull-Dobell conditions.
  pairs  full period  Hull-Dobell holds  disagree
  65536         8192               8192         0
The stepped count equals the Hull-Dobell count, pair by pair: yes

2. Tap sets with the maximal period 2^L - 1
Every tap set of length L (tau_L = 1, the other L - 1 taps free) is stepped from the window 1 until it returns; the count of those taking exactly 2^L - 1 steps is compared with phi(2^L - 1) / L.
   L  tap sets  maximal  phi(2^L - 1) / L
   2         2        1                 1
   3         4        2                 2
...
  12      2048      144               144
The count equals phi(2^L - 1) / L at every length: yes

3. Berlekamp-Massey given 2L bits, and fewer
For each L, 200 registers with irreducible taps and a non-zero start are cut after 2L - d bits; the table counts the trials in which the register Berlekamp-Massey returns gets the next bit wrong.
   L  d = 0  d = 1  d = 2  d = 4  d = 8
   8      0    108    149    118    106
  16      0    111    147    122    111
  32      0    111    153     98     97
With 2L bits no register got the next bit wrong: yes
L = 8: Lambda equals L at 2L bits and at 4L bits in all 200 trials: yes
...

4. Linear complexity of random bits
The mean Lambda of 200 strings of 512 bits from the operating system's random source is compared with n/2 + (4 + n mod 2)/18 - 2^-n (n/3 + 2/9), n = the number of bits.
  expected    256.222
  measured    256.245 (changes from run to run)
  difference  +0.023
Within 0.5 of the expected value (changes from run to run): yes

5. How often h gcd terms give the modulus
For 2000 keys per row, drawn as the secret-modulus key is drawn, the gcd G of h terms Delta_i * Delta_{i+2} - Delta_{i+1}^2 is compared with g * mu, g = gcd(Delta_0, mu). The share of keys with G = g * mu is printed next to 1/zeta(h), the rate expected if the terms were independent random integers. They are not, so this row is reported, not checked.
  h  G = g * mu  1 / zeta(h)  difference
  2       0.519        0.608      -0.088
  3       0.791        0.832      -0.041
  4       0.902        0.924      -0.022
In every row the measured rate is below 1/zeta(h), and the gap shrinks as h grows.

theory checks that held: 4 of 4
```

*Changes from run to run: `measured`, `difference` and the line under them in
item 4, which uses fresh random bits. Every other trial uses a fixed seed.*

**What it shows.** The 8,192 full-period pairs are exactly the Hull-Dobell
ones (64 multipliers $\alpha \equiv 1 \pmod 4$ times 128 odd increments).
The maximal tap sets number $\varphi(2^L - 1)/L$ at every length. With $2L$
bits the register is never wrong, with fewer it misses the next bit about half
the time or more: hence Eve's $2L$ plus a margin. Random bits sit near
$\nu/2$, which step 6 and the report compare with. The gcd of $h$ terms is
exactly $g \mu$ a little less often than $1/\zeta(h)$ in every row, closer as
$h$ grows: the heuristic overestimates. Item 5 is a measurement beside an
estimate, not a check, and does not decide the step's exit code.

In full: [MATHS.md, the period of an LCG](MATHS.md#4-the-period-of-an-lcg),
[of an LFSR](MATHS.md#12-the-period-of-an-lfsr),
[random bits](MATHS.md#16-linear-complexity-of-random-bits) and
[the gcd rate](MATHS.md#9-the-gcd-carries-the-factor-g).

### Step 6: a keystream built differently

**The idea.** For comparison, the same channel and folder under a keystream of
another kind: block $j$ is SHA-256 of a 32-byte key followed by $j$ as eight
bytes, and the keystream is the blocks in order. It is not linear over
$\mathbb{Z}_\mu$ or $\mathbb{F}_2$ in the way the two breaks need. Both
solvers run against it, and the step prints what they return.

```bash
make control
make break-control
```

`make control` sends eight messages (1855 bytes, bob opened 8 of 8), then
seals and opens `disk-control.img` with step 4's four rows. The break:

```text
docker compose --profile steps run --rm eve app break control
Wire: the header of the first captured control message
  known bytes             64 (512 bits); the first header
  gcd of the terms        1
  modulus in range        none
  shortest register       256; half of the known bits = 256; a register is accepted at 224 or below
  generator accepted      none
  held out                the header keystream bits of the other 7 messages
  predicted by            the shortest register, run forward from the known bits
  held-out bits matched   1716 of 3584, where guessing gives about 1792, give or take 30

Disk: the last 1024 bytes of disk-control.img
  known bytes             512 (4096 bits); the first half of the image's last 1024
  gcd of the terms        1
  modulus in range        none
  shortest register       2048; half of the known bits = 2048; a register is accepted at 2016 or below
  generator accepted      none
  held out                the other 512 bytes of that tail
  predicted by            the shortest register, run forward from the known bits
  held-out bits matched   2077 of 4096, where guessing gives about 2048, give or take 32

These are the two attacks of this lab: the gcd rule and the congruence for the LCG, Berlekamp-Massey for the LFSR. What they returned for this keystream is the numbers above. Why this keystream is built differently, and what else can be tried against a keystream, is the subject of part 4 of the series.
```

*Changes from run to run: `gcd of the terms` (nearly always 1), `shortest
register` and `held-out bits matched`.*

**What it shows.** Measurements, not a verdict. The gcd was 1, so no modulus
in range divides it; the shortest register sat at half the known bits, as for
random bits, far above where one is accepted; run forward anyway it matched
1716 of 3584 and 2077 of 4096 held-out bits, within the spread of guessing.
The lab claims nothing more about this keystream than that it was not
recovered by these two attacks. What else can be tried against one is part 4.

### Checking every break: make verify

So far you have taken Eve's word for it. The verifier is the one role that sees
both sides, the keys and what alice sent, and Eve's findings, and it compares
them value by value:

```bash
make verify
```

**What you should see:**

```text
docker compose --profile steps run --rm verifier app verify
lcg
  check                         expected                 found                    match
  keystream bytes 0..2138       sha256 50d0c8541e992b59  sha256 50d0c8541e992b59  yes
  multiplier alpha              2276305657               2276305657               yes
  increment beta                1878798771               1878798771               yes
  start rho_0                   1133783698               1133783698               yes
  messages                      8 of 8                   8 of 8                   yes
  prediction, bytes 2075..2138  sha256 118e155516483c3f  sha256 118e155516483c3f  yes
lcg-secret
  check                           expected                 found                    match
  modulus mu                      2650564205               2650564205               yes
...
lfsr
  check                         expected                 found                    match
  length L                      61                       61                       yes
...
control
  check                                            expected              found    match
...
  wire: shortest register for 4096 keystream bits  2048 give or take 16  2049     yes
...
checks passed: 43 of 43; targets not run: none
```

*Changes from run to run: every key number, hash and count computed from the
keys, in both columns; the row names and the `yes` column do not. I cut 34
rows of the same kind.*

For each wire break the verifier compares Eve's key numbers, her keystream
from byte 0 to the end of her prediction (by SHA-256), the messages and the 64
predicted bytes; when $g > 1$ the row reads `multiplier alpha mod mu/g`, with
a note on how many multipliers fit. For each image it compares the key
numbers, the whole keystream, the archive's SHA-256, the file names and the
tar magic. For the control it checks that step 6's counts are counts of what
was sent and sealed, that the key appears nowhere in Eve's file, and that the
shortest register for 4096 bits of each control keystream, computed from the
key, is within 16 of half. Breaks not run yet are named
(`targets not run`); one row that does not match fails the step.

### What a linear test sees: make report

`make report` draws fresh keys of its own (an LFSR of length 127, a
secret-modulus LCG and a control key), plots the linear complexity profile of
each keystream beside operating-system random bytes, and measures how many
known keystream bytes each attack needs:

```bash
make report
```

**What you should see:**

```text
docker compose --profile steps run --rm reporter app report
Linear complexity of 2048 bits of each keystream
  plot        /app/output/linear-complexity.png
  LFSR, length L = 127: after 2048 bits the shortest register has length 127 (n/2 = 1024)
  LCG, secret modulus (its bytes as bits): after 2048 bits the shortest register has length 1024 (n/2 = 1024)
  SHA-256 counter keystream: after 2048 bits the shortest register has length 1023 (n/2 = 1024)
  operating-system random bytes: after 2048 bits the shortest register has length 1024 (n/2 = 1024)
  The LCG's profile climbs like the random one because the LCG is linear over the integers modulo mu, not over bits; this test alone does not tell it apart from the others, and the gcd attack does not use it.

Recovered from the first k known keystream bytes (25 fresh keys per column; recovered = the next 64 bytes are reproduced)
  known bytes  LCG public  LCG secret  LFSR L=61  LFSR L=89  LFSR L=107  LFSR L=127
            8     0 of 25     0 of 25    0 of 25    0 of 25     0 of 25     0 of 25
           12    25 of 25     0 of 25    0 of 25    0 of 25     0 of 25     0 of 25
           16    25 of 25     0 of 25    0 of 25    0 of 25     0 of 25     0 of 25
           20    25 of 25    23 of 25    0 of 25    0 of 25     0 of 25     0 of 25
           24    25 of 25    25 of 25   25 of 25    0 of 25     0 of 25     0 of 25
           32    25 of 25    25 of 25   25 of 25   25 of 25     0 of 25     0 of 25
           40    25 of 25    25 of 25   25 of 25   25 of 25    25 of 25    25 of 25
           48    25 of 25    25 of 25   25 of 25   25 of 25    25 of 25    25 of 25
           64    25 of 25    25 of 25   25 of 25   25 of 25    25 of 25    25 of 25
  table       /app/output/known-bytes.csv
```

*Changes from run to run: the three register lengths of the random-looking
keystreams (by one or two), and a count where a rule just starts to work (23
of 25 at 20 bytes here).*

Both files land in `output/` on your machine. This is the plot from one of my
runs:

![The shortest LFSR that reproduces the first n bits of four keystreams: the LFSR of length 127 climbs along n/2 and stops at 127 after 254 bits, while the secret-modulus LCG, the SHA-256 counter keystream and operating-system random bytes all climb along n/2 to about 1024 at 2048 bits](images/linear-complexity.png)

The LFSR climbs along $\nu/2$ and stops at $L = 127$ after $2L = 254$ bits;
that flat line is what Berlekamp-Massey reads. The LCG's bits climb like
random bits to 1024 at 2048 bits, because the LCG is linear over the integers
modulo $\mu$, not over bits. The LCG passes this test, and passing it did not
save it: step 2 needed one header and a gcd.

The table counts, of 25 fresh keys, those whose next 64 bytes an attack
reproduced from the first $k$ keystream bytes. Each attack has a threshold,
all or nothing on either side:

- **LCG public**: 3 whole words, 12 bytes, the two differences that fix
  $\alpha$.
- **LCG secret**: 5 whole words, 20 bytes, the fewest that give two gcd terms.
  At exactly 5 words a key now and then keeps a cofactor the bounds do not
  remove (23 of 25 here); from 6 words on every key fell.
- **LFSR**: $2L + 64$ bits, shown at the next row: 186 bits (24 bytes) for
  $L = 61$, 242 (32 bytes) for 89, 278 and 318 (40 bytes) for 107 and 127.

A 64-byte header is past every threshold. Reported, not asserted.

### The walls around Eve: make isolation

Eve works from ciphertext alone only if the containers really keep her away
from the keys, the plaintext and the seed. `make isolation` audits the
rendered Compose file: Eve's row of the cast table, who may write the
findings, and that the wire holds no keys:

```bash
make isolation
```

**What you should see:**

```text
docker compose --profile steps config --format json | docker compose --profile steps run --rm -T verifier app check-isolation
PASS  eve-no-keys-volume  no keys volume
PASS  eve-no-plaintext-mount  no plaintext source
PASS  eve-no-seed  no seed
PASS  eve-no-network  network_mode is none
PASS  eve-no-inherited-access  nothing inherited
PASS  eve-environment-allow-list  only log level and path settings
PASS  eve-mounts-allow-list  capture and disk read-only, findings writable
PASS  eve-inputs-read-only  all inputs read-only
PASS  findings-only-eve-and-verifier  eve writes it, the verifier reads it, nobody else
PASS  wire-no-keys-volume  no keys volume
10 of 10 checks passed
```

Eve's mounts are an allow-list; any other mount, network, environment
variable beyond the log level and her paths, or mention of a seed fails. The
audit reads the configuration only; `make e2e` also checks inside Eve's
running container that the key, message and sample paths do not exist.

### Everything at once: make e2e

`make e2e` is the whole lecture, unattended: the quality gate, `make up`, the
isolation audit and `make theory`, then for each seed from 1 to 5 `make keys`,
every step and `make verify`, with the walls probed from inside the
containers on seed 1. On seed 5 it then deletes Eve's findings, reruns every
break and requires byte-identical findings (the attacks use no clock and no
randomness), runs each sending step a second time and requires it to continue
the keystream and its break to pass again, and requires a second seal to be
refused. Last comes `make report`. It takes about five minutes on a laptop,
the quality gate included, and ends with:

```text
PASS  output/known-bytes.csv exists and is not empty

e2e summary: 5 of 5 seeds passed, repeatable findings: yes, checks passed: 255 of 255, 241s
```

Pass or fail, it ends with `make clean`; `KEEP=1 make e2e` leaves everything
as the run left it, for a look around (then `make clean`).

### When a step fails

A step that cannot run prints one line saying what to do. A wire break before
anything was sent, the disk break before `make disk`, and `make verify`
before any break:

```text
docker compose --profile steps run --rm eve app break lcg
The command 'break' failed: no captured lcg traffic, run `make lcg` first

make: *** [break-lcg] Error 1
docker compose --profile steps run --rm eve app break disk
The command 'break' failed: disk-lcg.img not found, run `make disk` first

make: *** [break-disk] Error 1
docker compose --profile steps run --rm verifier app verify
The command 'verify' failed: no findings to compare yet: run a break first, such as `make break-lcg`

make: *** [verify] Error 1
```

Findings older than the capture (a second `make lcg` without a second
`make break-lcg`) show up in the verifier's table as a prediction that does
not match, with a note under it:

```text
  prediction, bytes 4150..4213  sha256 e86dc771bc345b80  from byte 2075           no
  these findings may be from before the last send; run make break-lcg again
...
checks passed: 5 of 6; targets not run: lcg-secret, lfsr, disk, control
The command 'verify' failed: 1 of 6 rows did not match
```

A second `make disk` is not an error; it prints this and opens the images
that are there:

```text
The image was already sealed under these keys; a keystream is used once, so draw new keys with `make keys` to seal again.
```

The one-shot steps log at `critical`, so one line is all you see. To see a step's
structured JSON log, raise the level (bob and the wire log at `info` all the
time; `docker compose logs bob wire` shows them):

```bash
LOG_LEVEL=info make break-lcg
```

## How the code is laid out

```text
src/app/
├── xor/        XOR of byte strings
├── arith/      Euclid, inverses, congruences, Euler's phi, polynomials over F_2, Berlekamp-Massey
├── generators/ the LCG and how a secret-modulus key is drawn, the LFSR, the SHA-256 counter
├── keystream/  one interface over the three generators: the bytes from any offset on
├── keys/       drawing the keys, the scenario a seed fixes, the messages, the key store
├── net/        the message header, frames, protocol, alice, the wire and bob
├── vault/      tar archive and one keystream over the whole image
├── attacks/    known keystream, the gcd rule and congruences, the register fit, the disk tail
├── theory/     the counting of `make theory`
├── verify/     the verifier's checks and the isolation audit
├── report/     linear complexity profiles, the known-bytes table and the plot
├── commands/   one module per `app` command, which the Make targets run
├── tuning.py   every constant, each with the measurement behind it
└── __main__.py the `app` entrypoint; settings, errors, logging and output
                live in small modules beside it
```

Every module names the step it implements, and every line that implements a
formula quotes it in the notation above. Start with `generators/`, then
`arith/` and `attacks/`. Tests (`*_test.py`) sit beside their modules, and
each worked example in MATHS.md is pinned by one; `make test` runs Ruff, mypy
in strict mode, deptry and pytest, with the `galois` package as an
independent cross-check of Berlekamp-Massey in the tests only.

## What to keep, and where the series goes next

A short key stretched by a generator gives up perfect secrecy, and needs
instead a keystream nobody can predict. Both generators here have long,
provable periods, and no keystream byte was used twice; still, a few known
bytes, which real protocols and file formats always provide, gave the whole
generator, forwards and backwards. The sentence to keep: **a keystream must be
unpredictable from its own past, not just long**.

Which leaves the next question of the series: how is a keystream built that
these tools cannot read, and what else can be tried against one? Part 4 takes
a stream cipher that was used in practice for years, RC4.

## Clean up

```bash
make clean
```

This stops the lab, deletes its containers, network and volumes, empties
`output/`, and removes both images the lab built (the one `make up` builds and
the quality-gate image of `make test` and `make e2e`).

The text in `corpus/` and `sample-folder/letters.txt` is from a public-domain
novel; see [corpus/ATTRIBUTION.md](corpus/ATTRIBUTION.md).
