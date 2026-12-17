# Cryptography from zero, part 2: the one-time pad, proved and broken

This is part 2 of "Cryptography from zero", a nine-part series that builds
modern cryptography up one idea at a time.
[Part 1](../lab-classical-ciphers-break/) built Caesar, substitution and
Vigenère, broke all three, and ended on the one message its attacks could not
read: a key as long as the message, used once. In this lab I build that
cipher properly, as XOR over bytes, check Shannon's proof that it cannot be
broken by counting every case of one-byte messages with exact fractions, and
then show why nobody runs it: the pad runs out. Alice takes two shortcuts,
starting the pad again and cycling a short key, and Eve, holding no key,
reads both the tapped network and the encrypted disk image through each of
them.

> Companion post: [Cryptography from zero, part 2: build the one-time pad, check the proof that it cannot be broken, then break it by reusing the key](https://techwithugur.dev/posts/xor-one-time-pad-break/)

Everything attacked here is built by the lab itself, in containers on your
own machine, with a public-domain novel as the plaintext. Nothing here targets
anyone else's system.

## Prerequisites

- Docker with Compose v2 (tested with Docker 28.3.2 and Compose v2.39.1).
- GNU Make (tested with 3.81, the version macOS ships).
- A few GB of free disk space for the image, and two to four minutes for the
  full unattended run.

Nothing else: Python, the libraries and the quality tools all live in the
container image.

## Run it

The short path builds the image, runs every step on five different scenarios
and checks every result:

```bash
make up
make e2e
make clean
```

`make e2e` prints every step and ends with a summary line such as
`e2e summary: 5 of 5 seeds passed, repeatable findings: yes, 117s`. A failed
step is named, and the lab is left running so you can look around; on success
it cleans up after itself, so the final `make clean` is harmless either way.
The rest of this README is the long path: the same steps one at a time, with
the mathematics next to each.

## The lecture

`make help` lists the steps in the order below; each runs in a container.
Make prints the `docker compose` command it runs, and Compose adds status
lines (`Container ... Running`) that I've left out; everything else below is
pasted from my seed-1 run.

New in this part: the seed fixes only the scenario, while the pads are drawn
fresh every time. Lines showing pad, key or ciphertext bytes, or computed from
them, change from run to run, and I name them under each output; every other
line you will see exactly as printed here, byte for byte.

### The cast and what each one can see

Six roles, one image, separated only by what each container mounts
(`compose.yaml`). This table is the lab's threat model.

| Role | Pads and key | Messages and sample folder | Capture | Disk images | Findings | Network |
| --- | --- | --- | --- | --- | --- | --- |
| alice, the sender | read-write | reads the messages | – | – | – | `lab` |
| bob, the receiver | read-only | – | – | – | – | `lab` |
| wire, the tapped relay | – | – | read-write | – | – | `lab` |
| vault, which seals the disk | read-only | reads the sample folder and the added note | – | read-write | – | none |
| eve, the attacker | – | – | read-only | read-only | read-write | none |
| verifier, the judge | read-only | reads both | read-only | read-only | read-only | none |

**Pads and key** is a volume that also records what alice sent. **Messages**
is `corpus/messages.txt`; the sample folder is `sample-folder/`, and the added
note sits in `sample-addition/` (step 4). **Capture** is ciphertext only;
**findings** are what Eve recovered. The `lab` network is internal, with no
route to the internet.

Eve gets what a real attacker would have: the ciphertext that crossed the
wire, the stolen disk images, the public scheme (including how each capture
used its pad), and English byte and trigram frequencies learned from
`corpus/statistics.txt`, another part of the same book, baked into the image.
She never sees a pad, a key, the plaintext, the seed or the network; see
[The walls around Eve](#the-walls-around-eve-make-isolation).

### Notation

Used in this README, in [MATHS.md](MATHS.md) and in the code comments (in
plain text there: `XOR`, `wt(u)`, `d_H(a, b)`, `p_b`, `c_1 XOR c_2`). The
rows up to $M$, $C$ are part 1's, unchanged, and keep their meaning; the rest
are new. In this part $N$ counts bytes, and $\log$ is the natural logarithm.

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

### Before step 1: start the lab and draw the pads

`make up` builds the one image and starts bob and the wire. `make keys` then
removes every volume (pads, capture, disk images, findings), restarts bob and
the wire, and draws every pad and the short key, so nothing from an earlier
run can be mistaken for this one.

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
Pads drawn for seed 1
  otp-wire        2048 bytes
  otp-disk        65536 bytes
  restart-wire    240 bytes
  snapshot-disk   65536 bytes
  repeat-disk     37 bytes
  short key       37 bytes long
  stored          in the key store, readable by alice, bob, the vault and the checks, never by eve
Previous captures, images and findings were cleared.
```

The pads are random bytes from the operating system (Python's `secrets`) and
are never printed; the seed only picks the messages and the short key's
length. Each use has its own pad: `otp-wire` and `otp-disk` for step 1,
`restart-wire` for step 3, `snapshot-disk` for step 4; `repeat-disk` is step
5's short key.

### Step 1: the one-time pad

**The idea.** Part 1's control case, on bytes: combine every bit of the
message with a bit of the key by XOR, which is 1 when the two bits differ. The
key, the pad, is random, as long as everything sent, and used once.

**Definition.** A bit is an element of $\mathbb{F}_2$, and XOR is its
addition: $0 \oplus 0 = 1 \oplus 1 = 0$ and $0 \oplus 1 = 1 \oplus 0 = 1$. On a
byte, or a string of $N$ bytes, XOR works bit by bit. It is associative and
commutative, $0$ changes nothing, and every string is its own inverse:

```math
x \oplus x = 0 \qquad\text{so}\qquad (m \oplus k) \oplus k = m \oplus (k \oplus k) = m
```

The one-time pad encrypts and decrypts with the same operation, under a key
$k$ uniform on $\mathcal{K} = \mathbb{F}_2^{8N}$ and used for one message
only:

```math
E_k(m) = m \oplus k, \qquad D_k(c) = c \oplus k, \qquad \mathcal{P} = \mathcal{C} = \mathcal{K} = \mathbb{F}_2^{8N}
```

**By hand.** The letter `w` is the byte 0x77, in bits 0111 0111, and `n` is
0x6e, 0110 1110. XOR writes 1 wherever the two differ, which gives 0001 1001,
the byte 0x19. It is not addition mod 256: 0x77 plus 0x6e is 229, while their
XOR is 25, because XOR never carries from one bit into the next. In the figure
the key byte is on top; each of its 1 bits flips the message bit below it:

![The byte n, 0x6e = 01101110, on top, XORed with w, 0x77 = 01110111, gives 0x19 = 00011001; the five result bits under a 1 of n are shaded: there the bit of w is flipped, everywhere else it passes through unchanged](images/xor-byte.svg)

On a whole message, every byte gets its own pad byte. The lab's unit tests
pin a well-known vector: the 18 bytes of `hit the bull's eye` under the pad
`1c0111001f010100061a024b53535009181c` give
`746865206b696420646f6e277420706c6179`:

![The pad 1c 01 11 00 1f … 18 1c on top, the message hit the bull's eye as 68 69 74 20 … 79 65 under it, and their XOR 74 68 65 20 6b … 61 79 at the bottom, which read as text says the kid don't play](images/otp-message.svg)

Read as text, the ciphertext happens to say `the kid don't play`. Keep that
accident in mind: it is the heart of step 2's proof.

**Run it.** Alice sends messages of 120 to 240 bytes from the book to bob,
each under pad bytes never used before; her 2048-byte pad is deliberately too
short for all 20. Then the vault packs `sample-folder/` into a tar archive,
seals it under its own pad and opens it again:

```bash
make otp
```

Each target is a thin wrapper that prints what it runs (`make -n <target>`
shows it without running). Without Make, the sending half of this step is:

```bash
docker compose --profile steps run --rm alice app send otp
```

**What you should see:**

```text
docker compose --profile steps run --rm alice app send otp
One-time pad: 10 messages sent, each under pad bytes never used before
  plaintext   s his marriage was fixed on. And I think you will agree with...
  ciphertext  77548b17926338dfa9321cea2a11810ac386914adc0db8dd320e2e941dbb...
  pad         1975 of 2048 bytes used, 73 left
  refused     message 11 needs 152 bytes of pad, only 73 are left
  bob         received 10, matched 10
docker compose --profile steps run --rm vault app seal otp
Sealed the sample folder under key otp-disk
  disk-otp.img          30720 bytes, 60 sectors
docker compose --profile steps run --rm vault app open otp
Opened disk-otp.img
  letters.txt           sha256 matches 3888a84cc2a858dc
  notes.txt             sha256 matches 8ca03a409dbd71ce
  readings.csv          sha256 matches 22531ee773e42bbd
  todo.txt              sha256 matches cd94bf0f058b2401
```

*Changes from run to run: the `ciphertext` line.*

**What happened.** Bob decrypted all ten messages (1975 pad bytes) to
exactly what alice sent. Message 11 needed 152 bytes, only 73 were left, and
she refused rather than use a pad byte twice: that is the whole practical
problem of the one-time pad. On the disk, the 30720-byte archive (60 sectors
of 512 bytes) opened again with every file's SHA-256 matching.

A pad carries one session, so running `make otp` again sends nothing and
seals nothing: alice prints `nothing sent, a session already went out under
this pad`, the vault prints that `disk-otp.img is already sealed under this
pad`, and the capture, the sent record and the image stay as they are. Only
`make keys` starts over, with new pads.

**Break it.** Eve runs step 3's two wire attacks on the capture and step 5's
two disk attacks on the image, then builds a decoy key $k'$ that turns the
first ciphertext into a message $m'$ of her choosing:

```math
k' = c \oplus m' \qquad\Longrightarrow\qquad D_{k'}(c) = c \oplus k' = m'
```

```bash
make break-otp
```

**What you should see:**

```text
docker compose --profile steps run --rm eve app break otp
Attacking 10 one-time-pad messages, no key
Crib drag on the first two messages, best placement:
  phrase      ' Elizabeth'
  offset      0
  score       not text
  revealed    '#r%.....T.'
Column solve, its guess for the first message:
  message 1   NN:.,atKj..i"H.D.......L'a..a.3.?.MsnN.d.g...)*.WnP_..NO.hu....
Run the same two attacks against a restarted pad (`make restart`, then `make break-cribdrag` and `make break-restart`) and compare.
Disk image: no key length stands out; the smallest distance is 3.978 bits per byte, against 4 expected of random bytes.
Disk image: the last sector has no short period.
A decoy: a key that makes the first captured message say this:
  decoy       The weather was mild, so we took a long walk by the river af...
  key k'      233cee37e50659abc1576eca5d70f22aaeeffd2ef02dcbb212794bb469d4...
c XOR k' is exactly that message, so the ciphertext is consistent with every message of its length.
2 of 2 checks Eve can evaluate came out empty: key length not confident; no short period in the last sector.
The lab gave every message, and this image, pad bytes used nowhere else. What that does to these attacks is the subject of `make proof`.
```

*Changes from run to run: the `phrase`, `offset`, `score` and `revealed` lines
of the crib drag, the `message 1` guess, the smallest distance (3.978 here, always
close to 4) and the `key k'` line.*

**Why it failed.** Each attack looks for something that repeats, and nothing
does. No known name dragged over the first two messages turns the other into
text, and the column solve's guess is noise. On the disk, the image compared
with itself at every shift differs in about 4 bits per byte, as two unrelated
random bytes do, and the last sector, all zeros in the archive, shows no
repeating key. The decoy is the deepest reason: some key turns this
ciphertext into any message of its length, here a sentence about the
weather, and under a uniform pad that key was exactly as likely as the real
one. Eve cannot rule anything out.
Worked example: [MATHS.md, XOR](MATHS.md#1-xor-as-addition-of-bits) and
[the one-time pad](MATHS.md#2-the-one-time-pad).

### Step 2: the proof, by counting

**The idea.** Step 1 shows that these attacks found nothing. Shannon's
theorem says no attack can; here it is, checked by counting every case of
one-byte messages.

**Definition.** A cipher is perfectly secret if seeing the ciphertext changes
nothing about what is known of the message. With $M$, $C$ and $K$ the message,
ciphertext and key as random variables:

```math
\Pr[M = m \mid C = c] = \Pr[M = m] \quad\text{for all } m \text{ and all } c \text{ with } \Pr[C = c] > 0
```

Equivalently, every message is equally likely to produce a given ciphertext:
$\Pr[C = c \mid M = m] = \Pr[C = c \mid M = \tilde{m}]$ for all $m, \tilde{m} \in \mathcal{M}$
and all $c$.

**The proof.** For the one-time pad, $C = c$ given $M = m$ happens exactly
when the key is $k = m \oplus c$, and the key is uniform and independent of
the message:

```math
\Pr[C = c \mid M = m] = \Pr[K = m \oplus c] = 2^{-8N} \quad\text{for every } m
```

This does not depend on $m$, so the pad is perfectly secret. The price: a
fixed $c$ can come only from the messages $\lbrace D_k(c) : k \in \mathcal{K} \rbrace$,
at most $\lvert \mathcal{K} \rvert$ of them. With fewer keys than possible
messages, $c$ rules out one that could have been sent, so perfect secrecy
forces

```math
\lvert \mathcal{K} \rvert \ge \lvert \mathcal{M} \rvert
```

a key at least as long as everything that is ever sent.

**Run it.** In Eve's container, since it needs no key and no message: one-byte
messages with English byte frequencies as the prior, every pair $(m, c)$ in
exact fractions, under all 256 keys, then under 128 keys with the lowest bit
fixed to 0; then two-byte messages under one key byte used twice:

```bash
make proof
```

**What you should see:**

```text
docker compose --profile steps run --rm eve app proof
Does seeing the ciphertext c change what we know about the message m?
We check every pair (m, c) of one-byte messages and ciphertexts.

              key space  number of keys  pairs checked  posterior equals prior
             all 8 bits        256 keys          65536                   65536
  lowest bit fixed to 0        128 keys          65536                   46080

With 256 keys every ciphertext has probability 1/256, and every pair is unchanged: c tells nothing about m.
With 128 keys 46080 of 65536 pairs stay equal, and all of them have a message that never occurs in the text (256 x 180 = 46080; prior 0 stays 0).

Take the ciphertext 0x00. Of the 76 byte values that occur in the text, 36 are now ruled out, and 40 gain probability.

Message 0x21, ciphertext 0x00: m XOR c is odd, no key can map it to c, so the posterior is 0.
  prior       119/182557 (= 0.00065185)
  posterior   0 (= 0.00000000)

Message 0x20, ciphertext 0x00: m XOR c is even, and the ruled-out probability moved here, so the posterior is above the prior.
  prior       32349/182557 (= 0.17719945)
  posterior   97047/299452 (= 0.32408199)

Two-byte messages, one key used twice: 256 of 65536 messages stay possible for any ciphertext.
```

**What it shows.** With 256 keys every pair keeps its probability exactly.
With 128 keys a ciphertext can come only from the 128 messages whose lowest
bit equals its own: for the ciphertext 0x00 the `!` (0x21) becomes
impossible, and the space (0x20) rises from 17.7% to 32.4% as the ruled-out
probability moves onto the rest. The pairs that stay equal all belong to the
180 byte values that never occur in the text (probability 0 before and
after). The last line: one key byte for two message bytes leaves only the 256
messages whose two bytes XOR to the ciphertext's two bytes XORed, which is
step 3's break in miniature.

**What is and is not shown.** Perfect secrecy is shown here, by exact
counting, for a uniform key, which is what the proof assumes. The running lab
draws its pads from the operating system's generator, which is
computationally strong (no known way to predict it) but not truly random. So
the lab does not prove the running channel unbreakable: step 1 shows the
attacks found nothing, this step shows why a uniform pad used once leaves
nothing to find. The proofs in full:
[MATHS.md, perfect secrecy](MATHS.md#3-perfect-secrecy),
[the proof](MATHS.md#4-the-one-time-pad-is-perfectly-secret),
[the price](MATHS.md#5-the-price-at-least-as-many-keys-as-messages) and
[what make proof counts](MATHS.md#6-what-make-proof-counts).

### Step 3: shortcut one on the wire, the pad restarted

**The idea.** Alice is out of pad, so she starts every message again at the
beginning of the same pad. Bob reads everything, and each ciphertext alone
still looks random. This step has a pad of its own: reusing step 1's would be
truer to the story, but would break step 1's messages after the fact.

**Definition.** Two messages under the same pad bytes $k$:

```math
c_1 \oplus c_2 = (m_1 \oplus k) \oplus (m_2 \oplus k) = m_1 \oplus m_2
```

The pad cancels. What is left is the XOR of two English texts, which is far
from random.

The same thing with bytes: `we go` and `no it` under the pad `3c 5a 11 99 07`.
Alice's side is on the left, what the wire carries on the right; the bottom
rows are equal and neither mentions the pad:

![Alice's two messages on the left, m_1 = we go (77 65 20 67 6f) and m_2 = no it (6e 6f 20 69 74), and the pad 3c 5a 11 99 07 between the two sides; each message XORed with the pad gives c_1 = 4b 3f 31 fe 68 and c_2 = 52 35 31 f0 73; m_1 XOR m_2 and c_1 XOR c_2 are both 19 0a 00 0e 1b, and the 00 marks the position where both messages hold the same byte](images/pad-reuse.svg)

The `00` already tells Eve that both messages hold the same byte at position
2, without telling her which byte (it is a space). Who sees what:

```mermaid
flowchart LR
  A["alice: c_1 = m_1 XOR k, c_2 = m_2 XOR k"] -->|c_1, c_2| W["wire (tapped)"]
  W --> B["bob: decrypts with k"]
  W -.->|"capture: c_1, c_2 only"| E["eve: c_1 XOR c_2 = m_1 XOR m_2"]
```

```bash
make restart
```

**What you should see:**

```text
docker compose --profile steps run --rm alice app send restart
Restart: 20 messages sent, every one from pad offset 0
  plaintext   ble; or at least it was impossible not to try for informatio...
  ciphertext  5c06e720cd5d95983c6661f3e580118c6649f05500500efd9c2200a5af0d...
  bob         received 20, matched 20
```

*Changes from run to run: the `ciphertext` line.*

**Break it, two messages.** Crib-dragging. Eve guesses a phrase $w$ of $\ell$
bytes that probably occurs in one of the messages; a name from the novel is a
good guess. If $w$ sits at offset $i$ of $m_1$, the same bytes of $m_2$ are

```math
m_2[i, i+\ell) = (c_1 \oplus c_2)[i, i+\ell) \oplus w
```

**By hand.** Drag the crib `go`, the bytes `67 6f`, along `19 0a 00 0e 1b`
from above. Each offset reveals two bytes of what $m_2$ would be there:

![The crib go slid along c_1 XOR c_2 = 19 0a 00 0e 1b at offsets 0 to 3; it reveals ~e, mo, ga and it; offset 3 is shaded as the true one, the end of m_2](images/crib-drag.svg)

Offset 3 is right: `go` ends $m_1$ and `it` ends $m_2$. But `mo` and `ga` look
like text as well. A two-byte crib fits too many places by chance, which is
why the lab only drags cribs of nine bytes or more.

She slides $w$ along every offset and scores what falls out by its English
trigrams: wrong offsets give noise, the right one text. She drags 11 names
from a fixed list (`CRIBS` in `src/app/tuning.py`) over the first two
messages:

```bash
make break-cribdrag
```

**What you should see:**

```text
docker compose --profile steps run --rm eve app break cribdrag
Dragging 11 known phrases over the first two restart messages (c_1 XOR c_2, 202 bytes), no key
             phrase  offset   score           revealed
       ' Mr. Darcy'      62   -4.28       ', and that'
        ' Wickham '      49   -6.15        ' informat'
        ' Bingley '     143  -10.23        'aitomlbt.'
      ' Mr. Bennet'      62  -10.69      ', and&ptlht'
       ' Elizabeth'     138  -10.85       ',_cut Ixub'
       ' Longbourn'     143  -10.99       'agrombhx|j'
       ' Pemberley'      18  -11.42       '0P}yeelipd'
     ' Miss Bennet'      88  -11.69     " Jall Tbj'fy"
     ' Netherfield'      88  -11.82     ' Imkwedam,oi'
     ' Mrs. Bennet'     138  -11.83     ',W}o aixodes'
  ' Lady Catherine'      83  -12.51  ':Lhoo Dikwednj,'
If a phrase sits in one of the two messages at its offset, the revealed text is the other message's. Eve cannot tell which is which, because c_1 XOR c_2 is symmetric.
```

**Why it worked.** One row per phrase at its best offset, best first; the
score is the mean log-probability of the revealed trigrams (text around $-4$
to $-6$, noise $-10$ and below). `' Mr. Darcy'` at 62 reveals `', and that'`,
and the verifier confirms below that this is the second message's text. The
runner-up is real too: `' Wickham '` at 49 reveals `' informat'`, from the
first message, so here the name sits in the second
(`... your sister and Mr. Wickham we...`). Which message holds a phrase Eve
cannot tell, because $c_1 \oplus c_2 = c_2 \oplus c_1$. Worked example:
[MATHS.md, key reuse](MATHS.md#7-key-reuse) and
[crib-dragging](MATHS.md#8-crib-dragging).

**Try it yourself.** `make cribdrag` drags your own phrase over the same two
messages. Leading and trailing spaces matter, and Make drops a leading space
from a command-line value, so wrap the phrase in double quotes inside single
quotes:

```bash
make cribdrag CRIB='" Mr. Darcy"'
```

```text
Dragging ' Mr. Darcy' over c_1 XOR c_2, no key; best offsets:
  offset   score      revealed
      62   -4.28  ', and that'
      45  -10.72  ' for zfwgc'
     172  -12.82  '<If?nthy!l'
      17  -12.92  "']r64Calfl"
      26  -13.06  '5Pd}0Ixecd'
If a phrase sits in one of the two messages at its offset, the revealed text is the other message's. Eve cannot tell which is which, because c_1 XOR c_2 is symmetric.
```

A hit is one offset that reads as English, well clear of the rest. A miss has
none: plain `make cribdrag` drags the default phrase `' Elizabeth'`, which is
on the list but in neither message on seed 1, and tops out at $-10.85$
revealing `',_cut Ixub'`. The pad cancels, so you see exactly these lines.
Phrases under 9 bytes fit too many wrong offsets by chance.

**Break it, all twenty messages.** Now Eve needs no guess. All bytes
$c_{r,j}$ at position $j$ were XORed with the same pad byte, so she tries all
256 values $v$ and keeps the one under which the column looks most English:

```math
\hat{k}_j = \arg\max_{v \in \mathbb{Z}_{256}} \sum_{r=1}^{t} \log p(c_{r,j} \oplus v)
```

```bash
make break-restart
```

**What you should see:**

```text
docker compose --profile steps run --rm eve app break restart
Solving 20 messages that share 227 pad positions, no key
  message 1 ble; or at least it was impossible not to try for informatio...
  message 2 r that he had found out where your sister and Mr. Wickham we...
  message 3 ore Monday: as soon as it was, the express was sent off to L...
12 positions are covered by fewer than 3 messages; guesses there are the weakest, so expect wrong letters near the ends.
```

**Why it worked.** Usually one $v$ stands far above the rest for a column of
up to 20 English bytes. The verifier counts 98.4% of the 3555 bytes right, and the
errors sit where few messages reach (they are 120 to 240 bytes long): over
seeds 1 to 5, positions covered by 10 or more messages had no error at all,
by 5 to 9 about one byte in ten wrong, by 1 to 4 more than four in ten.
Worked example:
[MATHS.md, the many-time pad](MATHS.md#9-the-many-time-pad).

### Step 4: shortcut one on the disk, two snapshots

**The idea.** The same shortcut on a disk: the vault seals the folder, a note
is added, and it seals again from the start of the same pad, as a disk does
when a sector's keystream depends only on its position. Two copies of the
image, before and after, are two ciphertexts under one pad.

**Definition.** For snapshots $c_1, c_2$ of archives $m_1, m_2$, and where
the first held zeros (a tar archive ends in zero blocks):

```math
c_1 \oplus c_2 = m_1 \oplus m_2, \qquad m_{1,j} = 0 \;\Longrightarrow\; (c_1 \oplus c_2)_j = m_{2,j}
```

```bash
make snapshot
```

**What you should see:**

```text
docker compose --profile steps run --rm vault app seal snapshot
Sealed the sample folder under key snapshot-disk
  disk-snapshot-1.img   30720 bytes, 60 sectors
  disk-snapshot-2.img   30720 bytes, 60 sectors
docker compose --profile steps run --rm vault app open snapshot
Opened disk-snapshot-1.img
  letters.txt           sha256 matches 3888a84cc2a858dc
  notes.txt             sha256 matches 8ca03a409dbd71ce
  readings.csv          sha256 matches 22531ee773e42bbd
  todo.txt              sha256 matches cd94bf0f058b2401
Opened disk-snapshot-2.img
  letters.txt           sha256 matches 3888a84cc2a858dc
  notes.txt             sha256 matches 8ca03a409dbd71ce
  readings.csv          sha256 matches 22531ee773e42bbd
  todo.txt              sha256 matches cd94bf0f058b2401
  new-entry.txt         sha256 matches 11ae31cce7effb36
```

**What happened.** Both images open; the second holds `new-entry.txt`,
written over the first archive's trailing zero blocks, so every earlier
sector is unchanged.

**Break it.** Eve XORs the two images:

```bash
make break-snapshot
```

**What you should see:**

```text
docker compose --profile steps run --rm eve app break snapshot
XORing two snapshots of 30720 and 30720 bytes sealed under one pad (c_1 XOR c_2 = m_1 XOR m_2), no key
Sector numbers count from 0.
  changed     47, 48
  file name   new-entry.txt
  file size   275 bytes
  content:
    Tuesday. The meeting with the printers has been moved to Thursday
    afternoon, so the morning is free after all. I will use it to finish the
    garden plan and to answer the letters that have piled up on the desk.
    Remember to bring the blue folder and the spare pens on Thursday.
```

**Why it worked.** Where the archives agree the XOR is zero, so sectors 47
(the new tar header) and 48 (the note) stand out, and since the first archive
held zeros there, the XOR is the new plaintext itself, header and all. Worked
example:
[MATHS.md, two snapshots](MATHS.md#14-two-snapshots-under-one-pad).

### Step 5: shortcut two on the disk, a short key cycled

**The idea.** The other shortcut: a short random key, repeated. This is part
1's Vigenère cipher with XOR in place of addition mod 26, and as in part 1
each 512-byte sector starts again at key position 0.

**Definition.** For a key $k = (k_0, \dots, k_{L-1})$ of $L$ bytes, within
each sector:

```math
c_i = m_i \oplus k_{i \bmod L}
```

**By hand.** Another vector the lab's tests pin: `Burning 'em` under the key
`ICE`, so $L = 3$. Every third byte is XORed with the same key byte, shaded
alike in the figure; at $i = 3$ the key starts over at `I`:

![The key ICE, 49 43 45, repeated in four periods over the message Burning 'em (42 75 72 6e 69 6e 67 20 27 65 6d); each key cell is marked k_0, k_1 or k_2 and shaded by its position; the ciphertext is 0b 36 37 27 2a 2b 2e 63 62 2c 2e](images/key-cycle.svg)

```bash
make disk
```

**What you should see:**

```text
docker compose --profile steps run --rm vault app seal repeat
Sealed the sample folder under key repeat-disk
  disk-repeat.img       30720 bytes, 60 sectors
docker compose --profile steps run --rm vault app open repeat
Opened disk-repeat.img
  letters.txt           sha256 matches 3888a84cc2a858dc
  notes.txt             sha256 matches 8ca03a409dbd71ce
  readings.csv          sha256 matches 22531ee773e42bbd
  todo.txt              sha256 matches cd94bf0f058b2401
```

**What happened.** The disk works, which is what makes this mistake easy
to make.

**Break it, by statistics.** Part 1 found the key length with the index of
coincidence; here the same idea is counted in bits, with the Hamming distance:

```math
d_H(u, z) = \mathrm{wt}(u \oplus z)
```

Eve compares the image with itself moved by a shift $s$. If $L \mid s$, each
pair met the same key byte, the key cancels, and English against English
differs in few bits:

```math
d_H(c_i, c_{i+s}) = d_H(m_i, m_{i+s}) \quad\text{when } L \mid s, \qquad \mathbb{E}\bigl[d_H \text{ per byte}\bigr] = \sum_{b=0}^{7} 2\, p_b (1 - p_b)
```

That sum is 2.63 bits per byte for the lab's English; at other shifts two key
bytes meet and a random key gives 4. The smallest shift at the minimum is $L$,
and then each key byte falls to step 3's column scoring.

First, though, identical sectors. The key restarts per sector, so equal
plaintext sectors, like a tar archive's many zero blocks, give equal
ciphertext: a leak of their own, since anyone sees which sectors hold the same
data. They would also hand Eve $L$ for free (distance 0 at its multiples), so
she sets repeated sectors aside; the statistical route then runs on the prose
and a few tar headers, and never sees the zero sectors the second route reads.

**Break it, from the zeros.** The second route reads exactly those sectors:
$0 \oplus k = k$, so the all-zero last sector is the key written out again
and again, with smallest period $L$.

```bash
make break-disk
```

**What you should see:**

```text
docker compose --profile steps run --rm eve app break disk
The image has 60 sectors of 512 bytes; 13 were dropped because their ciphertext repeats.
Bits per byte between the image and itself moved by a shift:
  shift  bits per byte
     37          2.344  <- key length
     74          2.357
     44          3.614
      7          3.617
     67          3.619
     30          3.633
     76          3.749
     35          3.749
      2          3.753
     39          3.758
Key length 37 (confident).
  statistics  9e428b6051ad95e747e35985e4b557d7f01fe54bb38f36ec3eba5276d837fb18c650d9e484
  padding     9e428b6051ad95e747e35985e4b557d7f01fe54bb38f36ec3eba5276d837fb18c650d9e484
The two routes agree.
  unsealed    "Well, my dear," said he, when she ceased speaking, "I have ...
```

*Changes from run to run: the eight rows below 74 (which shifts come next and
their values depend on the key) and the two key lines. The rows for 37 and 74
do not: at a multiple of the key length the key cancels.*

**Why it worked.** The ten smallest distances: 37 and 74 sit near 2.35 bits
per byte (below 2.63 because tar headers and file tails hold zeros); the
other eight rows of this run sit between 3.61 and 3.76, near the 4 bits of
unrelated bytes. Two routes that share no step print the same 37-byte
key, which unseals the image. $2^{296}$ keys are far too many to try;
repetition gave it away, as in part 1. Worked example:
[MATHS.md, repeating-key XOR](MATHS.md#11-repeating-key-xor),
[Hamming distance](MATHS.md#12-hamming-distance),
[zero plaintext](MATHS.md#13-zero-plaintext) and
[unicity distance](MATHS.md#16-unicity-distance).

### Which assumption each shortcut broke

Step 2's proof needs a key that is uniform, as long as the message, and used
once:

| Shortcut | Where | Assumption broken | What Eve used |
| --- | --- | --- | --- |
| restart the pad | the wire, step 3 | used once | $c_1 \oplus c_2 = m_1 \oplus m_2$: crib-dragging, then the column solve |
| restart the pad | the disk, step 4 | used once | the XOR of two snapshots, read where the first held zeros |
| cycle a short key | the disk, step 5 | as long as the message | Hamming distances at multiples of $L$, and the key in the zero sectors |

One property belongs to the pad itself: flip a bit of $c$ and the same bit of
the message flips, $D_k(c \oplus \delta) = m \oplus \delta$. Perfect secrecy
covers reading, not changing; see [MATHS.md](MATHS.md#15-malleability). The
running demonstration belongs to a later part of the series, on integrity.

### Checking every break: make verify

So far you have taken Eve's word for it. The verifier is the one role that sees
both sides, the pads and the plaintexts, and Eve's findings, and it judges
every break against the truth:

```bash
make verify
```

**What you should see:**

```text
docker compose --profile steps run --rm verifier app verify
group    check               result  detail
works    otp wire            PASS    10 messages decrypt to what was sent, offsets back to back, 1975 pad bytes used once, refused 152 bytes with 73 left
works    otp disk            PASS    the real pad unseals 1 of 1 images into the sample folder (30720 bytes)
works    snapshot disk       PASS    the real pad unseals 2 of 2 images into the sample folder (61440 bytes)
works    repeat disk         PASS    the real key (L = 37) unseals 1 of 1 images into the sample folder (30720 bytes)
works    restart wire        PASS    20 of 20 messages decrypt to what was sent, every offset 0
breaks   crib-drag           PASS    ' Mr. Darcy' at offset 62 (true offset 62), revealed bytes equal message 2
breaks   many-time pad       PASS    accuracy 98.4% over 3555 bytes (needs 95%)
breaks   snapshots           PASS    sectors 47-48 changed, sectors exact, name exact, 275 bytes of content exact
breaks   key length          PASS    L = 37, confident (true L = 37)
breaks   key                 PASS    all 37 key bytes match
breaks   zero padding        PASS    padding key equals the key
control  crib-drag fails     PASS    none of 11 placements reveals either message's bytes
control  column solve fails  PASS    accuracy at most 10% over 1975 bytes
control  no key length       PASS    key length not confident
control  no padding key      PASS    no short period, no key
control  decoy key           PASS    c XOR k' = m', k' differs from the real pad (235 bytes)
theory   uniform key         PASS    65536 of 65536 pairs keep their prior
theory   one bit fixed       PASS    46080 of 65536 pairs keep their prior (256 x 180 bytes that never occur)
theory   one-byte key        PASS    256 of 65536 messages fit each of 256 ciphertexts
theory   pad cancels         PASS    c_1 XOR c_2 = m_1 XOR m_2 over 202 bytes
theory   Hamming distance    PASS    expected 2.627 at multiples of L / 4 elsewhere, measured L=4 2.637/4.057, L=8 2.642/4.030, L=16 2.644/3.975, L=32 2.642/4.003 (within 0.3)
21 of 21 checks passed
```

- **works**: the real pads decrypt what crossed the wire and what sits on the
  disk to exactly what was sent and sealed, and in step 1 no pad byte was used
  twice. A break of a broken system would prove nothing.
- **breaks**: every break of steps 3 to 5 equals the truth (the column solve
  needs 95% of bytes).
- **control**: the attacks on step 1 found nothing, the key-length estimate
  stopped at "not confident", and the decoy key works and is not the real pad.
  An attack that makes its output look English lands on a few right bytes by
  luck: over 205 seeds the column solve got at most 2.7% right against the
  one-time pad (1.7% on average), far below the 17.7% of guessing a space
  everywhere; the check allows 10%. See
  [MATHS.md, an honest baseline](MATHS.md#10-an-honest-baseline-for-the-control).
- **theory**: the counts of `make proof`, the pad cancelling bit for bit on
  step 3's frames, and an experiment with 32 random keys per length $L$ = 4,
  8, 16, 32 on step 3's messages: the mean distance per byte sits within 0.3
  of the formula's 2.627 at multiples of $L$, and of 4 elsewhere.

The output never prints a key or a message, only whether they matched.

### How fast a shared pad falls: make report

Step 3 used 20 messages. How many does Eve need? `make report` runs the
column solve on the first 2, 3, …, 20 messages of a separate session, all
under one test pad, and plots the share of bytes it recovers:

```bash
make report
```

**What you should see:**

```text
docker compose --profile steps run --rm verifier app report
  plot        /app/output/accuracy-vs-messages.png
  table       /app/output/sweep.md
```

The paths are inside the container; on your machine both files are in
`output/`. This is the plot from my seed-1 run:

![Bytes recovered by the column solve against the number of messages sharing one pad: 32% with 2 messages, 70% with 4, 95% with 10 and above 99% from 18](images/accuracy-vs-messages.png)

A pad used twice is broken, and every further use adds a vote to each column
it reaches. `output/sweep.md` holds the same numbers; they change with the
seed, never with the pad, and are reported, not asserted.

### The figures: make figures

The figures of steps 1, 3 and 5 are not drawn by hand. `make figures` runs
the hand examples through the lab's own XOR and draws what comes out:

```bash
make figures
```

**What you should see:**

```text
docker compose --profile steps run --rm verifier app figures
Figures of the hand examples, drawn by the lab's own XOR
  figure      /app/output/xor-byte.svg
  figure      /app/output/otp-message.svg
  figure      /app/output/pad-reuse.svg
  figure      /app/output/crib-drag.svg
  figure      /app/output/key-cycle.svg
```

The files land in `output/`. They come out the same, byte for byte, on every
run, and `make e2e` checks that each one equals its copy in `images/`, the one
this README shows.

### The walls around Eve: make isolation

Eve works from ciphertext alone only if the containers really keep her away
from the pads, the plaintext and the seed. `make isolation` audits the
rendered Compose file: Eve's row of the cast table, who may write the
findings, and that the wire holds no pads:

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
running container that the pad, message and sample paths do not exist.

### Everything at once: make e2e

`make e2e` is the whole lecture, unattended: the quality gate, `make up`, the
isolation audit, a check on the real filesystems that Eve cannot see the
plaintext or the pads, then every step and `make verify` on seeds 1 to 5. It
then deletes Eve's findings, reruns every break, and requires byte-identical
findings (the attacks use no clock and no randomness), runs `make otp` a
second time and requires the refusal, runs `make report`, and finally runs
`make figures` and requires every figure to equal its copy in `images/`. It
takes two to four minutes on a laptop, the quality gate included, and less
once the lab image is built (117 seconds on mine). It ends with:

```text
The figures equal the committed copies in images/.

e2e summary: 5 of 5 seeds passed, repeatable findings: yes, 117s
```

A successful run ends with `make clean`, so the lab, its volumes, images and
`output/` files are gone; `E2E_KEEP=1 make e2e` keeps them, with seed 5's
state. A failed run leaves everything in place, pads included, so the pad that
caused it can be inspected; `make clean` tidies up after either.

### When a step fails

A step that cannot run prints one line saying what to do. For example,
`make break-restart` straight after `make keys`, before anything was sent:

```text
docker compose --profile steps run --rm eve app break restart
The command 'break' failed: no captured restart traffic, run `make restart` first

make: *** [break-restart] Error 1
```

The one-shot steps log at `critical` so that line is all you see. To see a
step's structured JSON log, raise the level (bob and the wire log at `info`
all the time; `docker compose logs bob wire` shows them):

```bash
LOG_LEVEL=info make break-restart
```

## How the code is laid out

```text
src/app/
├── xor/        XOR of byte strings, Hamming distance, smallest period
├── keystream/  where each key byte comes from: strict, restart or repeat
├── secrecy/    the exact counting of `make proof`
├── stats/      English byte and trigram statistics
├── attacks/    crib-drag, column solve, snapshot XOR, key length, key bytes, zero padding, decoy
├── keys/       drawing the pads, choosing messages, the key store
├── net/        frames, protocol, alice, the wire and bob
├── vault/      tar archive and sector-by-sector XOR of the disk
├── verify/     the verifier's checks and the isolation audit
├── report/     the accuracy sweep and its plot
├── figures/    the README's figures, drawn from the lab's own XOR
├── commands/   one module per `app` command, which the Make targets run
├── tuning.py   every attack constant, each with the measurement behind it
└── __main__.py the `app` entrypoint; settings, errors, logging and output
                live in small modules beside it
```

Every module names the step it implements, and every line that implements a
formula quotes it in the notation above. Start with `xor/`, then `keystream/`
and `attacks/`. Tests (`*_test.py`) sit beside their modules; `make test` runs
Ruff, mypy in strict mode, deptry and pytest.

## What to keep, and where the series goes next

The one-time pad is perfect and impractical for the same reason: the key must
be as long as everything ever sent, and used once, and every break here came
from relaxing that. The sentence to keep is **never reuse a keystream**: not
for a second message, not for a new version of a disk sector, not as a short
key cycled.

Which leaves the next question of the series: can two people stretch a short
shared key, say 16 bytes, into a long keystream that looks random to anyone
without the key and never repeats?

## Clean up

```bash
make clean
```

This stops the lab, deletes its containers, network and volumes, empties
`output/`, and removes both images the lab built (the one `make up` builds and
the quality-gate image of `make test` and `make e2e`).

The text in `corpus/` and `sample-folder/letters.txt` is from a public-domain
novel; see [corpus/ATTRIBUTION.md](corpus/ATTRIBUTION.md).
