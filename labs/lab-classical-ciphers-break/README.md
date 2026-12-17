# Cryptography from zero, part 1: Caesar, substitution and Vigenère, built and broken

In this lab I build the three classical ciphers, Caesar, substitution and
Vigenère, in plain Python, use them to protect messages on a tapped network
and an encrypted disk image, and then break every one of them without the key.
It ends on a control case, a key as long as the message, that the same attack
cannot break. This is part 1 of a nine-part series, "Cryptography from zero",
which builds modern cryptography up one idea at a time, starting from ciphers
you could work out with pencil and paper.

> Companion post: [Cryptography from zero, part 1: build Caesar, substitution and Vigenère encryption, then break all three without the key](https://techwithugur.dev/posts/classical-ciphers-break/)

![The index of coincidence of a Vigenère ciphertext against key length: the measured values follow the formula from about 0.067 at key length 1 down towards 1/26 at key length 16](images/index-of-coincidence.png)

*A longer Vigenère key flattens the index of coincidence towards 1/26, and the
measurement follows the formula. `make report` draws this figure into `output/`.*

Everything attacked here is built by the lab itself, in containers on your
own machine, with a public-domain novel as the plaintext. Nothing here targets
anyone else's system.

## Prerequisites

- Docker with Compose v2 (tested with Docker 28.3.2 and Compose v2.39.1).
- GNU Make (tested with 3.81, the version macOS ships).
- A few GB of free disk space for the image, and about three minutes for
  the full unattended run.

Nothing else: Python, the libraries and the quality tools all live in the
container image.

## Run it

The short path builds the image, runs every step on five different key sets
and checks every result:

```bash
make up
make e2e
make clean
```

`make e2e` prints every step as it goes and ends with a summary line such as
`e2e summary: 5 of 5 seeds passed, repeatable findings: yes, 139s`. If a step
fails, it names the seed and the step and leaves the lab running so you can
look around. On success it cleans up after itself, so the final `make clean`
only matters after a failure; it is harmless either way.

The rest of this README is the long path: the same steps one at a time, with
the mathematics next to each.

## The lecture

`make help` lists the steps in the order below. Every step is a Make target
that runs in a container. Make prints the `docker compose` command before it
runs it, and Compose adds its own status lines (`Container ... Running`,
`Volume ... Created`); I've left those status lines out of the outputs below,
and everything else is pasted exactly as my seed-1 run printed it. With the
same seed you will see the same output, byte for byte.

### The cast and what each one can see

Six roles, one image. What separates them is only what each container mounts,
which is set in `compose.yaml`. This table is the lab's threat model.

| Role | Keys | Messages and sample folder | Capture | Disk images | Findings | Network |
| --- | --- | --- | --- | --- | --- | --- |
| alice, the sender | read-write | reads the book | – | – | – | `lab` |
| bob, the receiver | read-only | – | – | – | – | `lab` |
| wire, the tapped relay | – | – | read-write | – | – | `lab` |
| vault, which seals the disk | read-only | reads the sample folder | – | read-write | – | none |
| eve, the attacker | – | – | read-only | read-only | read-write | none |
| verifier, the judge | read-only | reads both | read-only | read-only | read-only | none |

- **Keys** is a volume holding every key and a record of what alice sent.
- **Messages** is `corpus/messages.txt`, the part of the book alice encrypts.
  The sample folder is `sample-folder/`, the files the vault seals.
- **Capture** is what the wire recorded: ciphertext only.
- **Findings** is where Eve writes her recovered keys and plaintexts.
- The `lab` network is internal: it has no route to the internet. Eve,
  the vault and the verifier have no network at all.

Eve gets exactly what a real attacker would have: the ciphertext that crossed
the wire, a stolen disk image, and a public description of English (letter
frequencies learned from `corpus/statistics.txt`, the other part of the same
book, which is baked into the image). She never sees a key, the plaintext, the
seed or the network. `make isolation` audits this against the rendered Compose
file; see [The walls around Eve](#the-walls-around-eve-make-isolation).

### Notation

These symbols are used in this README, in [MATHS.md](MATHS.md) and in the code
comments (which write them in plain text: `pi`, `kappa`, `chi2`, `k_{i mod L}`).
The same table is shared by every part of the series.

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

### Before step 1: start the lab and draw the keys

`make up` builds the one image and starts the two long-running roles, bob and
the wire. `make keys` then draws every key of the session from one seed. New
keys mean a new session, so it first removes every volume (keys, capture, disk
images, findings) and restarts bob and the wire; nothing from an earlier seed
can be mistaken for this one.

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
Keys drawn from seed 1
  stored      in the key store, readable by alice, bob, the vault and the verifier, never by eve or the wire
Previous captures, images and findings were cleared.
```

The keys are never printed. Every step from here on reads them from the key
store, and only alice, bob, the vault and the verifier can open it.

### Step 1: Caesar, a shift of the alphabet

**The idea.** Move every letter the same number of places along the alphabet,
wrapping from Z back to A. The key is that number. It is the oldest cipher in
the book, and it has only 26 keys.

**Definition.** Letters are numbers in $\mathbb{Z}_{26}$. For a key
$k \in \mathbb{Z}_{26}$:

```math
E_k(x) = (x + k) \bmod n, \qquad D_k(y) = (y - k) \bmod n, \qquad |\mathcal{K}| = n
```

**By hand.** With $k = 13$ the shift is ROT13, and `ATTACKATDAWN` encrypts
to `NGGNPXNGQNJA`. Each letter of the alphabet sits over the letter it
becomes: A = 0 goes to $(0 + 13) \bmod 26 = 13$, which is N, and T = 19 goes
to $(19 + 13) \bmod 26 = 6$, which is G, because past Z the count wraps back
to A.

![The alphabet A to Z, numbered 0 to 25, over the same alphabet shifted by k = 13, N to M, which wraps from Z back to A under column 13; the seven letters of ATTACKATDAWN are shaded and arrowed down to what they become; below, the message ATTACKATDAWN over its ciphertext NGGNPXNGQNJA](images/caesar-shift.svg)

**Run it.** Alice cuts 20 messages of 200 letters from the book, encrypts each
one and sends it through the wire to bob:

```bash
make caesar
```

The Make target is a thin wrapper, and it prints the command it runs. Without
Make, the same step is:

```bash
docker compose --profile steps run --rm alice app send caesar
```

Every other target works the same way; `make -n <target>` shows its commands
without running them.

**What you should see:**

```text
docker compose --profile steps run --rm alice app send caesar
Caesar: 20 messages sent through the wire
  plaintext   ENTPEOPLEWHERETHEYMAYEACHHAVEACHARACTERTOPRESERVETHEYWILLBOT...
  ciphertext  JSYUJTUQJBMJWJYMJDRFDJFHMMFAJFHMFWFHYJWYTUWJXJWAJYMJDBNQQGTY...
  bob         received 20, matched 20
```

**What just happened.** Compare the first letters: E became J, N became S, T
became Y. Each moved five places, so this session's key is 5. The last line is
bob's receipt: he decrypted all 20 messages with the shared key, and every one
matched what alice recorded sending. The cipher works. Meanwhile the wire wrote
every ciphertext into the capture, which is all Eve gets.

**Break it.** Eve tries all 26 keys, decrypts the whole capture under each,
and keeps the key whose result looks most like English by the chi-squared
distance between its letter counts $O_i$ and the counts $E_i = N p_i$ that
English would give:

```math
\chi^2 = \sum_{i} \frac{(O_i - E_i)^2}{E_i}, \qquad \hat{k} = \arg\min_k \chi^2\bigl(D_k(c)\bigr)
```

```bash
make break-caesar
```

**What you should see:**

```text
docker compose --profile steps run --rm eve app break caesar
Breaking Caesar from 4000 captured letters, no key
  best key    F  (shift 5; chi-squared 27.6; runner-up key 17 at 9911.3)
  recovered   ENTPEOPLEWHERETHEYMAYEACHHAVEACHARACTERTOPRESERVETHEYWILLBOT...
```

**Why it worked.** Only one of the 26 decryptions is English, and English has a
very uneven letter distribution (in the lab's statistics text E is 12.9% of the
letters, Z 0.17%). The right key gives $\chi^2 = 27.6$; the best wrong key
gives 9911.3, so there is no contest. The key space is the whole problem: 26
keys can simply be tried.
Worked example: [MATHS.md, Caesar](MATHS.md#2-caesar-a-shift) and
[chi-squared](MATHS.md#5-the-chi-squared-statistic).

### Step 2: substitution, a shuffled alphabet

**The idea.** Instead of shifting, replace each letter by another one according
to a shuffled alphabet. Now there are $26! \approx 4 \times 10^{26}$ keys, far
too many to try. Yet every plaintext letter is always replaced by the same
ciphertext letter, so the statistics of English survive, only relabelled.

**Definition.** The key is a permutation $\pi$ of $\mathbb{Z}_{26}$:

```math
E_\pi(x) = \pi(x), \qquad D_\pi(y) = \pi^{-1}(y), \qquad |\mathcal{K}| = 26! \approx 2^{88.4}
```

```bash
make substitution
```

**What you should see:**

```text
docker compose --profile steps run --rm alice app send substitution
Substitution: 20 messages sent through the wire
  plaintext   HATASSOONASTHECEREMONYWASOVERTHEYSHOULDPROCEEDTOLONGBOURNELI...
  ciphertext  EXOXUUHHAXUOEWLWMWQHAYIXUHDWMOEWYUEHPRKVMHLWWKOHRHAFZHPMAWRT...
  bob         received 20, matched 20
```

**What just happened.** H became E, A became X and T became O, and the double
letters stay double: `SS` in `HATASSOON` became `UU`, `OO` became `HH`. A
substitution hides which letter is which, but not which positions hold the
same letter.

The key of that run is drawn from SEED 1, so it is the same on every machine.
Here it is as a table, with the letters of `HATASSOON` traced through it:

![The alphabet A to Z over the substitution key of seed 1, XZLKWBFETNJRQAHVGMUOPDICYS; the six letters of HATASSOON are shaded and arrowed down to what they become; below, HATASSOON over its ciphertext EXOXUUHHA, with UU and HH bracketed under the ciphertext: SS to UU and OO to HH, same letter, same disguise](images/substitution-table.svg)

Every S becomes U and every O becomes H, wherever they stand. This table is
the one Eve recovers below.

**Break it.** Trying $2^{88}$ keys is out of the question, so Eve climbs
instead. She scores a candidate decryption by how English its groups of four
letters (quadgrams) look,

```math
F(m) = \sum_{j} \log p(g_j)
```

and climbs: she keeps swapping two letters of the key whenever the swap raises
$F$, until no swap helps. She climbs from 20 starting keys: the first matches
letters by frequency rank, and the other 19 are random shuffles of it. To stay
fast, each climb scores only the first 1500 letters; the best key then
decrypts all 4000.

```bash
make break-substitution
```

**What you should see:**

```text
docker compose --profile steps run --rm eve app break substitution
Breaking substitution from 4000 captured letters, no key
  plain       ABCDEFGHIJKLMNOPQRSTUVWXYZ
  cipher      XZLKWBFETNJRQAHVGMUOPDICYS
  recovered   HATASSOONASTHECEREMONYWASOVERTHEYSHOULDPROCEEDTOLONGBOURNELI...
```

**Why it worked.** The two lines `plain` and `cipher` are the key Eve
recovered, written as a table: A encrypts to X, H to E, T to O, as we saw
above. A huge key space does not help when each step of a search can be
judged: $F$ rises as more of the key is right, so the climber can improve the
key one swap at a time instead of guessing it whole. Shannon's unicity distance
says about 28 letters already pin the key down in principle; with 4000 there
is no doubt. Worked example:
[MATHS.md, substitution](MATHS.md#3-substitution-a-permutation),
[n-gram fitness](MATHS.md#9-n-gram-fitness) and
[unicity distance](MATHS.md#11-unicity-distance).

### Step 3: Vigenère, a repeating key

**The idea.** Use several shifts in turn. The key is a sequence of letters
(traditionally a word); its first letter shifts the first plaintext letter,
its second letter the second, and so on, starting over when the key runs out.
The same plaintext letter now encrypts to different ciphertext letters, so
letter counts flatten out. For about three centuries it had a reputation as
the indecipherable cipher.

**Definition.** For a key $k = (k_0, \dots, k_{L-1})$ of length $L$:

```math
c_i = (m_i + k_{i \bmod L}) \bmod n
```

Every message starts again at key position 0.

**By hand.** The textbook pair is `ATTACKATDAWN` under the key `LEMON`, so
$L = 5$, giving `LXFOPVEFRNHR`. The key is written out again and again under
the message, and each letter is shifted by the key letter under it: A + L is
0 + 11 = 11, which is L, and T + E is 19 + 4 = 23, which is X. At $i = 5$
the key starts over at L, and the two Ts at positions 1 and 2 become
different letters, X and F.

![ATTACKATDAWN with its positions i = 0 to 11, the key LEMON written under it twice and then LE, and the ciphertext LXFOPVEFRNHR; each key position k_0 to k_4 has its own shade, which the ciphertext letter it produced shares; brackets mark the full periods i = 0 to 4 and i = 5 to 9](images/vigenere-key.svg)

```bash
make vigenere
```

**What you should see:**

```text
docker compose --profile steps run --rm alice app send vigenere
Vigenere: 20 messages sent through the wire
  plaintext   EADINGASERMONHOWEVERIDIDNOTHEARABOVEONEWORDINTENFORIWASTHINK...
  ciphertext  EUUIZGUJEDMIEHAWYMEDIXZDZONYEMRUSOHEIEEIOLUIZTYEFARCNAETBZNW...
  bob         received 20, matched 20
```

**What just happened.** The `E` at position 0 stayed `E` (key letter A, a
shift of 0), but the `E` at position 16 became `Y`, while the `E` at position
12 of the ciphertext came from an `N`. One letter, several disguises; one
disguise, several letters. Bob, holding the key, still decrypted all 20
messages correctly.

**Break it.** The weakness is the repetition. If the key has length $L$, then
the letters at positions $0, L, 2L, \dots$ were all shifted by the same $k_0$:
that column is a plain Caesar cipher. In the hand example, with $L = 5$, the
twelve letters split into five such columns:

![ATTACKATDAWN under LEMON split by key position: k_0 = L (shift 11) takes A, K, W at i = 0, 5, 10 to L, V, H; k_1 = E (shift 4) takes T, A, N to X, E, R; k_2 = M (shift 12) takes T, T to F, F; k_3 = O (shift 14) takes A, D to O, R; k_4 = N (shift 13) takes C, A to P, N](images/vigenere-columns.svg)

Each row of the figure is one column: every letter in it moves by the same
amount, so the two Ts in the $k_2$ row, key letter M, both became F. Each
column is a Caesar cipher of its own.

Eve finds $L$ with the index of coincidence, the probability that two
letters drawn from a text are equal:

```math
\kappa = \frac{\sum_{i} n_i (n_i - 1)}{N (N - 1)}
```

It is about 0.067 for English and $1/26 \approx 0.038$ for uniformly random
letters. For each candidate $L$ from 1 to 20 she splits the ciphertext into $L$
columns and averages their $\kappa$. With the right $L$ every column is a
Caesar cipher of English, and a shift does not change $\kappa$, so the columns
look like English. Then each column falls to the chi-squared attack of step 1.

```bash
make break-vigenere
```

**What you should see:**

```text
docker compose --profile steps run --rm eve app break vigenere
Breaking vigenere from 4000 captured letters, no key
  length  column IC  Kasiski
       1     0.0447      108
       2     0.0447       51
       3     0.0446       30
       4     0.0447       25
       5     0.0670       84  <- chosen
       6     0.0444       16
       7     0.0445       10
       8     0.0447       11
       9     0.0444        9
      10     0.0669       41
      11     0.0448       11
      12     0.0443        6
      13     0.0450        6
      14     0.0446        6
      15     0.0667       25
      16     0.0443        5
      17     0.0443        7
      18     0.0443        3
      19     0.0444        4
      20     0.0668       21
  English columns reach 0.058 or more; random ones ~0.038
  key length  5
  key         AURAM   (0 20 17 0 12)
  recovered   EADINGASERMONHOWEVERIDIDNOTHEARABOVEONEWORDINTENFORIWASTHINK...
```

**Why it worked.** Read the `column IC` column. Every wrong length sits near
0.044, between English and random, because its columns mix letters shifted by
different key letters. At $L = 5$ the index jumps to 0.0670, English. Lengths
10, 15 and 20 jump too, because they are multiples of 5 and so split the same
columns further; the attack takes the smallest length that reaches 0.058.
Length 1 is the ciphertext as a whole, and its 0.0447 sits within 2% of the
0.0441 that the formula for a period-$L$ cipher predicts (the figure at the top
plots that formula; [MATHS.md](MATHS.md#7-expected-index-of-a-period-l-cipher)
explains why one key lands a little off it). The key matches what we saw: A
leaves the first `E` alone, U turns `A` into `U`.

The `Kasiski` column is the older method, shown as a second opinion: a run of
three or more letters that repeats in a message was probably encrypted under
the same key letters, so $L$ divides the distance $d$ between the repeats.
Each count is how many repeat distances that length divides. Length 1 divides
everything, which is why it always leads; among the rest, 5 stands out with 84.
Worked example: [MATHS.md, Vigenère](MATHS.md#4-a-repeating-key),
[index of coincidence](MATHS.md#6-index-of-coincidence), its
[expected value for a period-L cipher](MATHS.md#7-expected-index-of-a-period-l-cipher)
and [Kasiski](MATHS.md#8-kasiski-examination).

### Step 4: an encrypted disk image

**The idea.** Ciphers do not care whether they encrypt letters or bytes; only
$n$ changes, from 26 to 256. Here the vault packs `sample-folder/` (three small
text files) into a tar archive and encrypts it sector by sector, as a disk
encryption layer would: once with a byte shift, once with a byte Vigenère key
of 8 to 16 bytes. Each 512-byte sector is encrypted on its own, starting from
key position 0.

**Definition.** The same ciphers over bytes, applied per sector:

```math
c_i = (m_i + k) \bmod 256 \qquad\text{and}\qquad c_i = (m_i + k_{i \bmod L}) \bmod 256
```

```bash
make disk
```

**What you should see:**

```text
docker compose --profile steps run --rm vault app seal
Sealed the sample folder (10240 bytes) into two images
  disk-shift.img      10240 bytes, shift cipher
  disk-vigenere.img   10240 bytes, vigenere cipher
docker compose --profile steps run --rm vault app open
Opened disk-shift.img
  notes.txt           sha256 matches 8ca03a409dbd71ce
  readings.csv        sha256 matches 22531ee773e42bbd
  todo.txt            sha256 matches cd94bf0f058b2401
Opened disk-vigenere.img
  notes.txt           sha256 matches 8ca03a409dbd71ce
  readings.csv        sha256 matches 22531ee773e42bbd
  todo.txt            sha256 matches cd94bf0f058b2401
```

**What just happened.** Three files became a 10240-byte archive (20 sectors),
and each image is exactly as large. Then the vault opened both images with
its keys and compared a SHA-256 fingerprint of every file with the original:
all match, so sealing loses nothing.

**Break it.** This time Eve uses no statistics at all. The tar format promises
two things about every archive: it ends in blocks of zero bytes, and its first
header holds the magic `ustar` followed by a zero byte at offset 257. That is
plaintext she knows without any key. For a byte where she knows $m_i$:

```math
k = (c_i - m_i) \bmod 256, \qquad\text{and with } m_i = 0:\quad k = c_i
```

So the last byte of the shift image is the shift key, and the last sector of
the Vigenère image, being encrypted zeros, is the key itself written out over
and over; its period is $L$. She checks each key by decrypting the first sector
and looking for `ustar` at offset 257.

```bash
make break-disk
```

**What you should see:**

```text
docker compose --profile steps run --rm eve app break disk
Breaking the two disk images, no key
  disk-shift.img      key b0 (1 byte), ustar check confirmed
  disk-vigenere.img   key d80e71e0fd77b07670eb94 (11 bytes), ustar check confirmed
```

**Why it worked.** Encryption of a zero byte is the key byte itself, and the
archive format guaranteed zeros where Eve looked. 512 is not a multiple of 11,
but that does not matter: the key restarts in every sector, so the last sector
always begins with $k_0$. The `ustar` check is her own confirmation, made
without knowing the true key. Worked example:
[MATHS.md, known plaintext on the disk](MATHS.md#10-known-plaintext-on-the-disk).

### Ciphertext-only versus known-plaintext

The two kinds of break above are different attacks, and it is worth naming them.

- **Steps 1 to 3 are ciphertext-only attacks.** Eve had nothing but the
  captured ciphertext and general knowledge of English. The attacks are
  statistical: they need enough text (each step used 4000 letters; see
  [make report](#how-much-traffic-is-enough-make-report) for how little is
  really needed) and they return the most likely key.
- **Step 4 is a known-plaintext attack.** Eve knew some plaintext bytes and
  where they sit, because a file format fixed them. The attack is exact
  arithmetic, needs a handful of bytes, and comes with a confirmation.

Known plaintext sounds like a special case. It is not: file systems, archive
and document formats, protocol headers and padding all put predictable bytes
in predictable places. Any cipher that a few known bytes give away is broken
in practice, which is why every modern cipher is designed to resist
known-plaintext (and stronger) attacks.

### Step 5: the control case, a key as long as the message

**The idea.** Every break above found something that repeats: one shift for
the whole text, one table for every letter, a key that comes round again. Take
the repetition away. Encrypt one 200-letter message with a Vigenère key that is
also 200 letters long, drawn at random and used once. This is a one-time pad
(with one limit in this lab, explained below).

**Definition.** Vigenère with $L = N$, every $k_i$ uniform in $\mathbb{Z}_{26}$
and independent of the others. Shannon showed this gives perfect secrecy: the
ciphertext tells you nothing about the plaintext,

```math
\Pr[M = m \mid C = c] = \Pr[M = m] \quad\text{for all } m, c
```

```bash
make control
```

**What you should see:**

```text
docker compose --profile steps run --rm alice app send control
Control: 1 message of 200 letters, one-time key
  plaintext   YALLTHECONSEQUENTEXPLANATIONSSHEFOLLOWEDHERFATHERTOTHEFIREPL...
  ciphertext  ODPBRCSMCBCDULPOZWTMYHRCEKSGMWGFFMJGZXLAEXWATLFIJQOUWEJVBRMM...
  bob         received 1, matched 1
```

**What just happened.** One message, one key of the same length, and bob, who
holds that key, decrypted it. The capture now holds 200 letters of ciphertext.
Under a short repeating key, 200 letters were already enough for the step 3
attack (see the table in [make report](#how-much-traffic-is-enough-make-report));
here nothing in them repeats.

**Break it.** Eve runs exactly the Vigenère attack of step 3:

```bash
make break-control
```

**What you should see:**

```text
docker compose --profile steps run --rm eve app break control
Breaking control from 200 captured letters, no key
  length  column IC  Kasiski
       1     0.0375        1
       2     0.0362        1
       3     0.0385        1
       4     0.0353        1
       5     0.0428        0
       6     0.0369        1
       7     0.0376        1
       8     0.0354        1
       9     0.0353        0
      10     0.0426        0
      11     0.0350        0
      12     0.0381        1
      13     0.0432        0
      14     0.0377        1
      15     0.0442        0  <- chosen
      16     0.0316        0
      17     0.0371        0
      18     0.0394        0
      19     0.0305        0
      20     0.0344        0
  English columns reach 0.058 or more; random ones ~0.038
No key length stands out: no column looks like English.
The output below should not be trusted.
  best guess  WLCOYVFJLXPDDIJ   (22 11 2 14 24 21 5 9 11 23 15 3 3 8 9)
  recovered   SSNNTHNDRENARDGSOUFODCIRHVPDENKUDYLLUOADPUTSKPUGVSTPNTMGYOED...
```

**Why it failed.** Every length scatters around $1/26 \approx 0.038$; nothing
comes near 0.058. There is no length at which the columns become English,
because no key position is ever reused: no two message positions are
encrypted under the same position of the key, so there is no period, and
each key position covers a single letter. The attack still has to print
something, so it takes the length with the highest index (15, by chance) and
the chi-squared shift of each column, and says plainly that the result is not
to be trusted. The recovered text is noise.

On short text a column can look English by chance: at $L = 16$ each column
holds only 12 or 13 of the 200 letters, and a few chance repeats can push its
index over 0.058. So the attack only trusts a key length whose columns hold at
least 25 letters on average; on a seed where a length crosses by chance (26 is one),
it names that length and its column size and still says not to trust it.

How much noise? `make verify` below measures that this guess agrees with the
true plaintext on 6.5% of the letters (13 of 200), more than the
$1/26 \approx 3.8\%$ of a blind guess only because chi-squared steers every
column towards common English letters, which the true plaintext favours too
(over 300 further seeds: mean 5.3%, maximum 12%, against the check's ceiling
of 15%). A failed attack is not one that scores zero but one that does no
better than the language's statistics alone; see
[MATHS.md, perfect secrecy](MATHS.md#12-perfect-secrecy-the-control-case) for
the arithmetic.

**A limit of this lab.** A real one-time pad needs true randomness. The lab
draws the pad from a generator seeded with the session seed, so that a run
repeats exactly: the key is pseudo-random, and with a seed the effective key
space is the seed space, not $26^{200}$. Eve is not given the seed and does
not attack the generator. The control case therefore shows what the
statistical attack cannot do against a key with no repetition; it is not a
claim that the lab's pad is perfectly secret. Drawing a key from a weak
generator is an attack surface of its own, which a later part of the series
takes up.

This leaves the question that part 2 of the series answers: if a key as long
as the message is unbreakable, why does nobody encrypt like this, and what
goes wrong the moment the same pad is used twice? Background:
[MATHS.md, perfect secrecy](MATHS.md#12-perfect-secrecy-the-control-case).

### Checking every break: make verify

So far you have taken Eve's word for it. The verifier is the one role that sees
both sides, the keys and the plaintext, and Eve's findings, and it judges every
break against the truth:

```bash
make verify
```

**What you should see:**

```text
docker compose --profile steps run --rm verifier app verify
PASS  caesar-network  accuracy 100.0% over 4000 letters, key matches
PASS  substitution-network  accuracy 100.0% over 4000 letters (needs 99%)
PASS  vigenere-network  accuracy 100.0% over 4000 letters, key matches
PASS  disk-shift  key matches, ustar confirmed, found key opens the image
PASS  disk-vigenere  key matches, ustar confirmed, found key opens the image
PASS  control  accuracy 6.5% (at most 15%), not confident
PASS  works-network-caesar  20 of 20 captured messages decrypt to what was sent
PASS  works-network-substitution  20 of 20 captured messages decrypt to what was sent
PASS  works-network-vigenere  20 of 20 captured messages decrypt to what was sent
PASS  works-network-control  1 of 1 captured messages decrypt to what was sent
PASS  works-vault-shift  the true key unseals the image into the sample folder
PASS  works-vault-vigenere  the true key unseals the image into the sample folder
PASS  theory-corpus-index  index 0.0654, English 0.0667 +/- 0.005
PASS  theory-caesar-index  ciphertext 0.064574, plaintext 0.064574
PASS  theory-substitution-index  ciphertext 0.064172, plaintext 0.064172
PASS  theory-vigenere-key-length  estimated 5, real 5
PASS  theory-index-period-1  measured 0.0667, formula 0.0667, gap 0.0000 (at most 0.006)
PASS  theory-index-period-2  measured 0.0522, formula 0.0526, gap 0.0004 (at most 0.006)
PASS  theory-index-period-4  measured 0.0454, formula 0.0455, gap 0.0001 (at most 0.006)
PASS  theory-index-period-8  measured 0.0417, formula 0.0420, gap 0.0002 (at most 0.006)
PASS  theory-index-period-16  measured 0.0402, formula 0.0402, gap 0.0000 (at most 0.006)
21 of 21 checks passed
```

The checks come in three groups.

- **It breaks** (the first six lines): Eve's recovered keys and plaintexts
  equal the truth. Caesar and Vigenère must match exactly, key included.
  Substitution is judged on letters, not on the key: a letter that never
  occurs cannot be placed in the key, and a rare one (J, Q, Z) can end up
  swapped, so 99% of the letters must be right. The disk keys must also open
  their images. The control passes only if Eve's guess is poor and she does
  not claim it is right.
- **It works** (`works-...`): decrypting what really crossed the wire, and
  what really sits on the disk, with the true keys gives back exactly what was
  sent and sealed. A break of a broken system would prove nothing.
- **Theory matches measurement** (`theory-...`): the statistics text has the index
  of English; Caesar and substitution leave the index exactly unchanged, to six
  decimal places, because they only relabel letters (the proof is in
  [MATHS.md](MATHS.md#6-index-of-coincidence)); Eve found the true key length;
  and the measured index under keys of length 1, 2, 4, 8 and 16 sits within
  0.006 of the formula. That last experiment is what the figure at the top
  draws.

The output never prints a key or a message, only whether they matched.

### How much traffic is enough: make report

Steps 1 to 3 used 4000 letters each. How few would do? `make report` reruns each
network attack on sessions of 50 to 3200 letters under this session's real
keys, and draws the index-of-coincidence figure:

```bash
make report
```

**What you should see:**

```text
docker compose --profile steps run --rm verifier app report
  plot        /app/output/index-of-coincidence.png
  table       /app/output/sweep.md
```

The paths are inside the container; on your machine both files are in
`output/`. My `output/sweep.md` for seed 1:

| Letters captured | Caesar | Substitution | Vigenere |
|---:|---:|---:|---:|
| 50 | 100.0% | 78.0% | 4.0% |
| 100 | 100.0% | 100.0% | 80.0% |
| 200 | 100.0% | 100.0% | 100.0% |
| 400 | 100.0% | 100.0% | 100.0% |
| 800 | 100.0% | 100.0% | 100.0% |
| 1600 | 100.0% | 100.0% | 100.0% |
| 3200 | 100.0% | 100.0% | 100.0% |

Each cell is the share of letters recovered. Caesar falls to a single
50-letter message. Substitution and Vigenère need more: the climber needs
enough quadgrams to tell a better key from a worse one, and Vigenère must find
$L$ and then break $L$ separate Caesar columns of only $N/L$ letters each.

Read the two small rows with care. A session of 50 or 100 letters is one short
sample, and those rows change from seed to seed: with `make keys SEED=2` the
substitution cells read 94.0% and 58.0% and the Vigenère cells 0.0% and 20.0%
(Caesar stays at 100%), and across seeds 1 to 5 the substitution and Vigenère
cells of those rows ranged from 0% to 100%. From 200 letters on, every
attack recovered every letter on each seed whose full table I read (1, 2
and 5). These are
measurements, reported and not asserted; nothing fails if they move.

### The figures: make figures

The figures of steps 1, 2 and 3 are not drawn by hand. `make figures` runs
the hand examples through the lab's own ciphers and draws what comes out:

```bash
make figures
```

**What you should see:**

```text
docker compose --profile steps run --rm verifier app figures
Figures of the hand examples, drawn by the lab's own ciphers
  figure      /app/output/caesar-shift.svg
  figure      /app/output/substitution-table.svg
  figure      /app/output/vigenere-key.svg
  figure      /app/output/vigenere-columns.svg
```

The files land in `output/`. They come out the same, byte for byte, on every
run, and `make e2e` checks that each one equals its copy in `images/`, the one
this README shows.

### The walls around Eve: make isolation

The lecture's claim that Eve works from ciphertext alone holds only if the
containers really keep her away from the keys, the plaintext and the seed.
`make isolation` renders the Compose file and audits the walls that matter for
that claim: Eve's row of the cast table, who may write the findings, and that
the wire holds no keys:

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

Eve's mounts are an allow-list: exactly the capture and the disk read-only and
her findings writable; any other mount, any network, any environment variable
beyond the log level and her paths, or any mention of a seed fails the audit.
The audit reads the configuration only; `make e2e` additionally looks inside
Eve's running container and checks that the key, message and sample-folder
paths do not exist there.

### Everything at once: make e2e

`make e2e` is the whole lecture, unattended: the quality gate, `make up`, the
isolation audit, a check on the real filesystems that Eve cannot see the
plaintext or the keys, then every step and `make verify` on seeds 1 to 5. It
then deletes Eve's findings, reruns every break, and requires byte-identical
findings (the attacks use no clock and no randomness that is not derived from
the ciphertext), runs `make report`, and finally runs `make figures` and
requires every figure to equal its copy in `images/`. On my machine it took
139 seconds, the quality gate included. It ends with:

```text
The findings are identical after rerunning every break.
docker compose --profile steps run --rm verifier app report
  plot        /app/output/index-of-coincidence.png
  table       /app/output/sweep.md
The report wrote its plot and its table.
docker compose --profile steps run --rm verifier app figures
Figures of the hand examples, drawn by the lab's own ciphers
  figure      /app/output/caesar-shift.svg
  figure      /app/output/substitution-table.svg
  figure      /app/output/vigenere-key.svg
  figure      /app/output/vigenere-columns.svg
The figures equal the committed copies in images/.

e2e summary: 5 of 5 seeds passed, repeatable findings: yes, 139s
```

A successful run then runs `make clean`, so the lab, its volumes and images,
and the plot, table and figures it wrote to `output/` are all gone afterwards. To keep
them, for example to look at the report, run it as `E2E_KEEP=1 make e2e`: the
lab stays running with seed 5's state and `output/` keeps everything it wrote. A failed
run always leaves everything in place; `make clean` tidies up after either.

### When a step fails

A step that cannot run prints one line saying what to do. For example,
`make break-caesar` straight after `make keys`, before anything was sent:

```text
docker compose --profile steps run --rm eve app break caesar
The command 'break' failed: no captured caesar traffic, run `make caesar` first

make: *** [break-caesar] Error 1
```

The one-shot steps log at `critical` so that line is all you see. To
see a step's structured JSON log, raise the level:

```bash
LOG_LEVEL=info make break-caesar
```

Bob and the wire run all the time and log at `info`; read them with
`docker compose logs bob wire`.

## How the code is laid out

```text
src/app/
├── ciphers/    shift, substitution and Vigenère over any alphabet Z_n
├── stats/      letter counts, chi-squared, index of coincidence, n-grams
├── attacks/    the breaks: shift, hill climb, key length, Kasiski, disk
├── keys/       drawing the keys from a seed, choosing messages, the key store
├── net/        frames, protocol, alice, the wire and bob
├── vault/      tar archive and sector-by-sector encryption of the disk
├── verify/     the verifier's checks and the isolation audit
├── report/     the index plot and the traffic sweep
├── figures/    the README's figures, drawn from the hand examples
├── commands/   one module per `app` command, which the Make targets run
├── tuning.py   every attack constant, each with the measurement behind it
└── __main__.py the `app` entrypoint; settings, errors, logging and output
                live in small modules beside it
```

Every module says which step of this lecture it implements, and every line
that implements a formula quotes it in the notation above. Start with
`ciphers/` (short, and the definitions above in code), then `attacks/`. Each
`*_test.py` sits next to the module it tests, and `make test` runs the quality
gate: Ruff, mypy in strict mode, deptry and pytest.

## Clean up

```bash
make clean
```

This stops the lab, deletes its containers, network and volumes (keys,
capture, disk images, findings), empties `output/`, and removes both images
the lab built: the one `make up` builds and the one `make test` and `make e2e`
build for the quality gate. The next `make up` builds the image again.

The text in `corpus/` is from a public-domain novel; see
[corpus/ATTRIBUTION.md](corpus/ATTRIBUTION.md).
