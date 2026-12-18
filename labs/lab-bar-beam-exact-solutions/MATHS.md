# The mathematics of part 1

This is the formal side of the lab: the notation, the sign conventions, every
result in one table, every derivation of the [README](README.md) written out
step by step, the short proof that explains step 5, and more worked numbers.
Every field below is the one `make derive` prints, sometimes with its terms
grouped differently; the numbers come from the answer key in
[src/answer_key/](src/answer_key/__init__.py) at the reference numbers.

## Notation

The notation table is shared across the series: later parts reuse these
symbols with the same meaning and add to the list.

| Symbol | Meaning |
| --- | --- |
| $x$, $L$ | position along the axis, length |
| $u$, $w$, $\varphi$ | axial displacement, deflection, rotation of the cross-section |
| $\varepsilon$, $\gamma$, $\sigma$ | normal strain, shear strain, normal stress |
| $N$, $V$, $M$ | normal force, shear force, bending moment |
| $q$, $q_0$, $P$ | distributed load, its peak value, point force |
| $E$, $G$, $\nu$ | Young's modulus, shear modulus, Poisson's ratio |
| $A$, $A_0$, $I$, $b$, $h$ | cross-section area, area at $x=0$, second moment of area, width, height |
| $\alpha$ | taper ratio, $A(x) = A_0(1-\alpha x/L)$, $0 \lt \alpha \lt 1$ |
| $\kappa$ | shear correction factor ($5/6$ for a rectangle, taken from the literature) |
| $EA$, $EI$, $\kappa GA$ | axial, bending and shear stiffness, each one symbol |
| $\Omega$ | $EI/(\kappa GA L^2)$, shear flexibility relative to bending |
| $C_1, \dots, C_4$ | integration constants |
| $R$ | support reaction: $R_0$ at $x = 0$, $R_L$ at $x = L$ |
| $M_0$, $M_L$ | clamping moments, $M(0)$ and $M(L)$ |
| $\langle x-a\rangle^n$ | Macaulay bracket |

## Sign conventions

As fixed, with figures, in [the README](README.md#sign-conventions): $x$ runs
from the left end; bars have $u$ and $q$ positive along $+x$; beams have $z$,
$w$ and $q$ positive downwards. On a cut with outward normal $+x$, $N$ is
positive in tension, $V$ positive along $+z$ and $M$ positive when it
stretches the fibres at $z \gt 0$ (sagging). The rotation is positive when
$u_x = -z\varphi$. A reaction is the force a support puts on the member,
positive against the positive load direction: $R_0 = N(0)$ and
$R_L = -N(L)$ for bars, $R_0 = V(0)$ and $R_L = -V(L)$ for beams; the
clamping moments are $M_0 = M(0)$ and $M_L = M(L)$ as they are.

The equations, numbered as in the README and in the code:

| | Equilibrium | Kinematics and material | Section forces | Governing |
| --- | --- | --- | --- | --- |
| Bar | $N' + q = 0$ (1) | $\varepsilon = u'$ (2), $\sigma = E\varepsilon$ (3) | $N = EAu'$ (4) | $(EAu')' + q = 0$ |
| Euler-Bernoulli | $V' = -q$ (5), $M' = V$ (6) | $\varepsilon = -zw''$ (7) | $M = -EIw''$ (8) | $(EIw'')'' = q$ (9) |
| Timoshenko | (5), (6) | $\gamma = w' - \varphi$ | $M = -EI\varphi'$ (10), $V = \kappa GA(w' - \varphi)$ (11) | (12), (13) |

with (12) $\bigl(\kappa GA(w' - \varphi)\bigr)' + q = 0$ and (13)
$(EI\varphi')' + \kappa GA(w' - \varphi) = 0$.

## All results

The key results of the 16 solutions. A Timoshenko result is the
Euler-Bernoulli one plus a shear term, except for the propped cantilever.

| Case | Theory | Result |
| --- | --- | --- |
| `bar-tip-force` | bar | $u(L) = PL/EA$, $R_0 = P$ |
| `bar-own-weight` | bar | $u(L) = qL^2/2EA$, $R_0 = qL$ |
| `bar-fixed-fixed-ramp` | bar | $R_0 = q_0 L/6$, $R_L = q_0 L/3$ |
| `bar-taper-tip-force` | bar | $u(L) = -PL\ln(1 - \alpha)/(EA_0 \alpha)$, $R_0 = P$ |
| `beam-cantilever-tip-force` | Euler-Bernoulli | $w(L) = PL^3/3EI$, $R_0 = P$, $M_0 = -PL$ |
| | Timoshenko | $w(L) = PL^3/3EI + PL/\kappa GA$ |
| `beam-cantilever-uniform` | Euler-Bernoulli | $w(L) = qL^4/8EI$, $R_0 = qL$, $M_0 = -qL^2/2$ |
| | Timoshenko | $w(L) = qL^4/8EI + qL^2/2\kappa GA$ |
| `beam-simple-uniform` | Euler-Bernoulli | $w(L/2) = 5qL^4/384EI$, $R_0 = R_L = qL/2$ |
| | Timoshenko | $w(L/2) = 5qL^4/384EI + qL^2/8\kappa GA$ |
| `beam-simple-midspan-force` | Euler-Bernoulli | $w(L/2) = PL^3/48EI$, $R_0 = R_L = P/2$ |
| | Timoshenko | $w(L/2) = PL^3/48EI + PL/4\kappa GA$ |
| `beam-fixed-fixed-uniform` | Euler-Bernoulli | $w(L/2) = qL^4/384EI$, $R_0 = R_L = qL/2$, $M_0 = M_L = -qL^2/12$ |
| | Timoshenko | $w(L/2) = qL^4/384EI + qL^2/8\kappa GA$, the same reactions |
| `beam-propped-uniform` | Euler-Bernoulli | $R_0 = 5qL/8$, $R_L = 3qL/8$, $M_0 = -qL^2/8$ |
| | Timoshenko | $R_L = \frac{3qL}{8} \frac{1+4\Omega}{1+3\Omega}$, $R_0 = \frac{qL(5+12\Omega)}{8(1+3\Omega)}$, $M_0 = -\frac{qL^2}{8(1+3\Omega)}$ |

## Bars

Every bar is solved by integrating (1) and then (4):

```math
N = -\int q \mathrm{d}x + C_1, \qquad u = \int \frac{N}{EA} \mathrm{d}x + C_2
```

Every bar here is fixed at $x = 0$, so the first boundary equation is always
$u(0) = 0$, which gives $C_2 = 0$ (the tapered bar's logarithm is also zero
there).

### Bar 1: tip force

No distributed load: $N = C_1$ and $u = C_1 x/EA + C_2$. The free end carries
$P$, so $N(L) = P$ gives $C_1 = P$:

```math
u(x) = \frac{Px}{EA}, \qquad N(x) = P, \qquad R_0 = P
```

**Worked numbers.** $PL/EA = 10^4/(1.05 \cdot 10^9)$ m $= 0.00952$ mm.

### Bar 2: own weight

A uniform load $q$ (for the steel rod, its weight per metre
$q = \rho g A = 7850 \cdot 9.81 \cdot 0.005 = 385.04$ N/m). Then
$N = C_1 - qx$ and $u = C_1 x/EA - qx^2/2EA + C_2$. The free end is unloaded,
$N(L) = 0$, so $C_1 - Lq = 0$:

```math
u(x) = \frac{qx(2L - x)}{2EA}, \qquad N(x) = q(L - x), \qquad R_0 = qL, \qquad u(L) = \frac{qL^2}{2EA}
```

**Worked numbers.** $u(L) = 385.04/(2 \cdot 1.05 \cdot 10^9)$ m $= 0.000183$ mm,
and the support carries $R_0 = 385.04$ N, the whole weight.

### Bar 3: fixed at both ends, rising load

With $q = q_0 x/L$:

```math
N = C_1 - \frac{q_0 x^2}{2L}, \qquad u = \frac{C_1 x}{EA} + C_2 - \frac{q_0 x^3}{6EAL}
```

The boundary equations are $u(0) = 0$, so $C_2 = 0$, and $u(L) = 0$:

```math
\frac{C_1 L}{EA} + C_2 - \frac{L^2 q_0}{6EA} = 0 \quad\Rightarrow\quad C_1 = \frac{q_0 L}{6}
```

```math
u(x) = \frac{q_0 x(L - x)(L + x)}{6EAL}, \qquad N(x) = \frac{q_0 (L^2 - 3x^2)}{6L}, \qquad R_0 = \frac{q_0 L}{6}, \qquad R_L = \frac{q_0 L}{3}
```

The reactions add up to the total load, $q_0 L/6 + q_0 L/3 = q_0 L/2$, as
the statics check confirms. $N$ changes sign at $x = L/\sqrt{3}$: the left
part is in tension, the right part in compression.

**Worked numbers.** $R_0 = 1.67$ kN, $R_L = 3.33$ kN, and the largest
displacement is 0.000611 mm, at $x = L/\sqrt{3}$ where $N = 0$.

### Bar 4: tapered bar, tip force

With $A = A_0(1 - \alpha x/L)$ the stiffness is $EA_0(1 - \alpha x/L)$. There
is no distributed load, so $N = C_1$, and the tip force gives $C_1 = P$ as in
bar 1. The displacement needs one integral:

```math
\int \frac{\mathrm{d}x}{1 - \alpha x/L} = -\frac{L}{\alpha} \ln\left(1 - \frac{\alpha x}{L}\right)
```

Differentiate the right-hand side to check: the chain rule gives
$-\frac{L}{\alpha} \cdot \frac{-\alpha/L}{1 - \alpha x/L}$, which is the
integrand. For $0 \lt \alpha \lt 1$ and $0 \le x \le L$ the argument
$1 - \alpha x/L$ lies between $1 - \alpha$ and 1, so the logarithm is real
on the whole bar. So

```math
u(x) = -\frac{PL}{EA_0 \alpha} \ln\left(1 - \frac{\alpha x}{L}\right) + C_2
```

and $u(0) = 0$ gives $C_2 = 0$, since $\ln 1 = 0$. (`make derive` prints the
argument as $(L - \alpha x)/L$, the same number.) At the tip:

```math
u(L) = \frac{PL}{EA_0} \cdot \frac{-\ln(1 - \alpha)}{\alpha}
```

As $\alpha \to 0$, $-\ln(1 - \alpha)/\alpha \to 1$ and the uniform bar's
$PL/EA$ comes back.

**The trap.** SymPy's default `integrate` returns this integral as a
logarithm of $\alpha x - L$, which is negative everywhere on the bar. The
logarithm of a negative number is complex, $\ln(-y) = \ln y + i\pi$, so the
result differs from the real one by an imaginary constant. Any constant is
allowed in an antiderivative, so SymPy is not wrong, but a displacement with
an imaginary part is useless. The lab integrates with SymPy's step-by-step
integrator (`manual=True`), rewrites any logarithm whose argument is negative
at $x = 0$ with the argument negated, differentiates the result to make sure
it still gives the integrand, and refuses any result that keeps an imaginary
unit (`src/app/solve/integrate.py`).

**Worked numbers.** With $\alpha = 0.5$, $-\ln(0.5)/0.5 = 2\ln 2 = 1.386$, so
the tip moves $1.386 \cdot 0.00952$ mm $= 0.0132$ mm: the bar whose end has
half the area stretches 39 per cent more than the uniform one.

## Letting SymPy integrate

Three details make SymPy behave like a careful person with a pencil:

- **Assumptions on symbols.** Lengths, loads and stiffnesses are declared
  positive and $x$ non-negative (`src/app/symbols.py`); otherwise SymPy must
  allow for $L \lt 0$ and answers with case splits.
- **A real logarithm.** The integral of the tapered bar is done step by step
  and checked by differentiation; see [bar 4](#bar-4-tapered-bar-tip-force).
- **A tidy display.** A small step flips each factor to be positive at
  $x = 0$, so $-(x - 3L)$ prints as $3L - x$, and Timoshenko results print as
  a bending term plus a shear term where that split exists (the propped
  cantilever's with $\Omega$). The display form is for reading only; the
  checks and the answer key use the solver's own expressions.

## Beams

All beams are integrated the same way, from (5), (6) and (8) in
Euler-Bernoulli theory and from (5), (6), (10) and (11) in Timoshenko theory:

```math
V = -\int q \mathrm{d}x + C_1, \qquad M = \int V \mathrm{d}x + C_2, \qquad \varphi = -\int \frac{M}{EI} \mathrm{d}x + C_3, \qquad w = \int (\varphi + \gamma) \mathrm{d}x + C_4
```

with $\gamma = 0$ in Euler-Bernoulli theory and $\gamma = V/\kappa GA$ in
Timoshenko theory. For a uniform load $q$ this gives

```math
V = C_1 - qx, \qquad M = C_1 x + C_2 - \frac{qx^2}{2}, \qquad \varphi = -\frac{C_1 x^2}{2EI} - \frac{C_2 x}{EI} + C_3 + \frac{qx^3}{6EI}
```

```math
w = -\frac{C_1 x^3}{6EI} - \frac{C_2 x^2}{2EI} + C_3 x + C_4 + \frac{qx^4}{24EI} \quad \left[ {} + \frac{C_1 x - qx^2/2}{\kappa GA} \right]
```

where the bracket is the Timoshenko shear term (SymPy prints the same terms
grouped differently). For the tip force set $q = 0$. In general the shear
term is

```math
\int_0^x \frac{V}{\kappa GA} \mathrm{d}x = \frac{M(x) - M(0)}{\kappa GA}
```

by (6), which is why it so often comes out as a multiple of the moment
diagram. The supports give the boundary equations: a clamp $w = 0$ and
$\varphi = 0$; a pin or roller $w = 0$ and $M = 0$; a free end $M = 0$ and
$V$ equal to the force on it.

### Beam 1: cantilever, tip force

Clamped at $x = 0$, a force $P$ at the free end. The boundary equations, in
the order `make derive` prints them: $w(0) = 0$ gives $C_4 = 0$;
$\varphi(0) = 0$ gives $C_3 = 0$; $M(L) = 0$ gives $C_1 L + C_2 = 0$;
$V(L) = P$ gives $C_1 = P$. So $C_2 = -PL$ in both theories, and

```math
w(x) = \frac{Px^2(3L - x)}{6EI} \quad \left[ {} + \frac{Px}{\kappa GA} \right], \qquad \varphi(x) = \frac{Px(2L - x)}{2EI}, \qquad M(x) = -P(L - x), \qquad V(x) = P
```

At the tip, $w(L) = PL^3/3EI$ $[{}+PL/\kappa GA]$. The reactions are
$R_0 = P$ and $M_0 = -PL$.

### Beam 2: cantilever, uniform load

Clamped at $x = 0$, free at $x = L$. As before $C_4 = 0$ and $C_3 = 0$;
$M(L) = 0$ gives $C_1 L + C_2 - qL^2/2 = 0$ and $V(L) = 0$ gives
$C_1 - Lq = 0$, so $C_1 = qL$ and $C_2 = -qL^2/2$ in both theories:

```math
w(x) = \frac{qx^2(6L^2 - 4Lx + x^2)}{24EI} \quad \left[ {} + \frac{qx(2L - x)}{2\kappa GA} \right], \qquad \varphi(x) = \frac{qx(3L^2 - 3Lx + x^2)}{6EI}
```

```math
M(x) = -\frac{q(L - x)^2}{2}, \qquad V(x) = q(L - x), \qquad w(L) = \frac{qL^4}{8EI} \quad \left[ {} + \frac{qL^2}{2\kappa GA} \right]
```

### Beam 3: simply supported, uniform load

A pin at $x = 0$, a roller at $x = L$. $w(0) = 0$ gives $C_4 = 0$; $M(0) = 0$
gives $C_2 = 0$; $M(L) = 0$ gives $C_1 L + C_2 - qL^2/2 = 0$, so
$C_1 = qL/2$. The last equation, $w(L) = 0$, contains $C_3$:

```math
-\frac{C_1 L^3}{6EI} - \frac{C_2 L^2}{2EI} + C_3 L + C_4 + \frac{L^4 q}{24EI} \quad \left[ {} + \frac{C_1 L - qL^2/2}{\kappa GA} \right] = 0 \quad\Rightarrow\quad C_3 = \frac{qL^3}{24EI}
```

The Timoshenko bracket is zero for $C_1 = qL/2$, so $C_3$ is the same in both
theories, and

```math
w(x) = \frac{qx(L - x)(L^2 + Lx - x^2)}{24EI} \quad \left[ {} + \frac{qx(L - x)}{2\kappa GA} \right], \qquad \varphi(x) = \frac{q(L - 2x)(L^2 + 2Lx - 2x^2)}{24EI}
```

```math
M(x) = \frac{qx(L - x)}{2}, \qquad V(x) = \frac{q(L - 2x)}{2}, \qquad w(L/2) = \frac{5qL^4}{384EI} \quad \left[ {} + \frac{qL^2}{8\kappa GA} \right]
```

### Macaulay brackets

A force $P$ at one point $x = a$ is a distributed load that is zero
everywhere except at $a$ and adds up to $P$. Macaulay brackets (SymPy's
`SingularityFunction`) write it, and its integrals, in one expression:

```math
\langle x - a\rangle^n = \begin{cases} 0 & x < a \\ (x - a)^n & x \ge a \end{cases} \quad (n \ge 0), \qquad \langle x - a\rangle^{-1} = \delta(x - a)
```

```math
\int \langle x - a\rangle^{-1} \mathrm{d}x = \langle x - a\rangle^0, \qquad \int \langle x - a\rangle^n \mathrm{d}x = \frac{\langle x - a\rangle^{n+1}}{n + 1} \quad (n \ge 0)
```

So $\langle x - a\rangle^0$ is a unit step at $a$, $\langle x - a\rangle^1$ a
ramp starting there, and the integration rules are those of ordinary powers.
One expression holds on both sides of the load, which keeps four constants
instead of eight. At $x = a$ itself SymPy takes $\langle 0\rangle^0 = 1$, so
$V$ evaluated exactly at the load is the value just to its right.

### Beam 4: simply supported, force at midspan

With $q = P\langle x - L/2\rangle^{-1}$ the integration gives

```math
V = C_1 - P\langle x - L/2\rangle^0, \qquad M = C_1 x + C_2 - P\langle x - L/2\rangle^1, \qquad \varphi = C_3 - \frac{C_1 x^2/2 + C_2 x - P\langle x - L/2\rangle^2/2}{EI}
```

```math
w = C_3 x + C_4 - \frac{C_1 x^3/6 + C_2 x^2/2 - P\langle x - L/2\rangle^3/6}{EI} \quad \left[ {} + \frac{C_1 x - P\langle x - L/2\rangle^1}{\kappa GA} \right]
```

At $x = L$ the brackets are $\langle L/2\rangle^n = (L/2)^n$. $w(0) = 0$ and
$M(0) = 0$ give $C_4 = 0$ and $C_2 = 0$; $M(L) = 0$ gives
$C_1 L + C_2 - LP/2 = 0$, so $C_1 = P/2$; and $w(L) = 0$ reads

```math
C_3 L + C_4 - \frac{C_1 L^3/6 + C_2 L^2/2 - L^3 P/48}{EI} \quad \left[ {} + \frac{C_1 L - LP/2}{\kappa GA} \right] = 0 \quad\Rightarrow\quad C_3 = \frac{L^2 P}{16EI}
```

again with a zero bracket. The fields:

```math
w(x) = \frac{L^2 Px}{16EI} - \frac{Px^3}{12EI} + \frac{P\langle x - L/2\rangle^3}{6EI} \quad \left[ {} + \frac{Px}{2\kappa GA} - \frac{P\langle x - L/2\rangle^1}{\kappa GA} \right]
```

```math
\varphi(x) = \frac{L^2 P}{16EI} - \frac{Px^2}{4EI} + \frac{P\langle x - L/2\rangle^2}{2EI}, \qquad M(x) = \frac{Px}{2} - P\langle x - L/2\rangle^1, \qquad V(x) = \frac{P}{2} - P\langle x - L/2\rangle^0
```

At midspan the brackets are zero and
$w(L/2) = PL^3/32EI - PL^3/96EI = PL^3/48EI$ $[{}+PL/4\kappa GA]$. $V$ jumps
from $P/2$ to $-P/2$ at the force, which is where $M$ has its kink and its
largest value, $PL/4$.

### Beam 5: clamped at both ends, uniform load

$w(0) = 0$ and $\varphi(0) = 0$ give $C_4 = 0$ and $C_3 = 0$. The two
conditions at $x = L$ are

```math
\varphi(L) = 0: \quad -\frac{C_1 L^2}{2EI} - \frac{C_2 L}{EI} + C_3 + \frac{L^3 q}{6EI} = 0
```

```math
w(L) = 0: \quad -\frac{C_1 L^3}{6EI} - \frac{C_2 L^2}{2EI} + C_3 L + C_4 + \frac{L^4 q}{24EI} \quad \left[ {} + \frac{C_1 L - qL^2/2}{\kappa GA} \right] = 0
```

Their solution is $C_1 = qL/2$ and $C_2 = -qL^2/12$ in both theories (the
bracket is zero for $C_1 = qL/2$; see the proof below):

```math
w(x) = \frac{qx^2(L - x)^2}{24EI} \quad \left[ {} + \frac{qx(L - x)}{2\kappa GA} \right], \qquad \varphi(x) = \frac{qx(L - 2x)(L - x)}{12EI}
```

```math
M(x) = -\frac{q(L^2 - 6Lx + 6x^2)}{12}, \qquad V(x) = \frac{q(L - 2x)}{2}, \qquad M_0 = M_L = -\frac{qL^2}{12}, \qquad w(L/2) = \frac{qL^4}{384EI} \quad \left[ {} + \frac{qL^2}{8\kappa GA} \right]
```

### Beam 6: propped cantilever, uniform load

Clamped at $x = 0$, a roller at $x = L$. The boundary equations, in the order
`make derive` prints them: $w(0) = 0$ and $\varphi(0) = 0$ give $C_4 = 0$ and
$C_3 = 0$; $w(L) = 0$ is the same equation as for beam 5; and $M(L) = 0$ gives
$C_1 L + C_2 - qL^2/2 = 0$. In Euler-Bernoulli theory the solution is
$C_1 = 5qL/8$ and $C_2 = -qL^2/8$:

```math
w(x) = \frac{qx^2(L - x)(3L - 2x)}{48EI}, \qquad \varphi(x) = \frac{qx(6L^2 - 15Lx + 8x^2)}{48EI}, \qquad M(x) = -\frac{q(L - 4x)(L - x)}{8}, \qquad V(x) = \frac{q(5L - 8x)}{8}
```

In Timoshenko theory the bracket in $w(L) = 0$ is not zero, and the
constants change:

```math
C_1 = \frac{12EILq + 5L^3 q \kappa GA}{24EI + 8L^2 \kappa GA} = \frac{qL(12\Omega + 5)}{8(3\Omega + 1)}, \qquad C_2 = -\frac{L^4 q \kappa GA}{24EI + 8L^2 \kappa GA} = -\frac{qL^2}{8(3\Omega + 1)}
```

The second forms divide numerator and denominator by $L^2 \kappa GA$. The
fields, as `make derive` prints them with $\Omega$:

```math
w(x) = \frac{qx(L - x)(72L^2\Omega^2 + 30L^2\Omega + 6L\Omega x + 3Lx - 6\Omega x^2 - 2x^2)}{48EI(3\Omega + 1)}, \qquad \varphi(x) = \frac{qx(6L^2 - 36L\Omega x - 15Lx + 24\Omega x^2 + 8x^2)}{48EI(3\Omega + 1)}
```

```math
M(x) = -\frac{q(L - x)(L - 12\Omega x - 4x)}{8(3\Omega + 1)}, \qquad V(x) = \frac{q(12L\Omega + 5L - 24\Omega x - 8x)}{8(3\Omega + 1)}
```

For $\Omega = 0$ each one is the Euler-Bernoulli field. The reactions are
$R_0 = C_1$, $M_0 = C_2$ and

```math
R_L = -V(L) = \frac{3qL}{8} \cdot \frac{1 + 4\Omega}{1 + 3\Omega}
```

## Why V and M do not depend on the theory

**Claim.** In a statically determinate beam, $V$ and $M$ are the same in
Euler-Bernoulli and Timoshenko theory.

**Proof.** $V = -\int q \mathrm{d}x + C_1$ and $M = \int V \mathrm{d}x + C_2$
contain only $C_1$ and $C_2$, and neither theory enters these two
integrations: they are (5) and (6), the equilibrium of the slice. A beam is
statically determinate when its supports give exactly two static boundary
conditions, on $V$ or $M$ (the cantilever: $M(L) = 0$ and $V(L) = P$; the
simply supported beam: $M(0) = 0$ and $M(L) = 0$). These two equations
contain only $C_1$, $C_2$ and the load, so they fix $C_1$ and $C_2$, and with
them $V$ and $M$, before any kinematic condition is used. The kinematic
conditions only fix $C_3$ and $C_4$, which appear in $\varphi$ and $w$ alone.
The theory enters only through $\gamma$ in $w$, so it can change $w$ but not
$V$ or $M$. $\square$

**Indeterminate beams.** With fewer than two static conditions, a kinematic
condition must help fix $C_1$ or $C_2$. Conditions on $\varphi$ do not involve
the theory, since $\varphi' = -M/EI$ in both. A condition on $w$ at the far
end does: by the identity in [Beams](#beams), Timoshenko's $w(L)$ is
Euler-Bernoulli's plus

```math
\frac{M(L) - M(0)}{\kappa GA}
```

If the Euler-Bernoulli constants make this term zero, they solve the
Timoshenko equations as well, and since the solution is unique the two
theories agree. That is what happens to the beam clamped at both ends: by
symmetry $M(L) = M(0) = -qL^2/12$. For the propped cantilever,
$M(L) = 0$ but $M(0) = -qL^2/8$, the term is not zero, and the forces differ.
So indeterminacy is necessary for a difference, but not sufficient.

**The propped reaction by superposition.** Remove the roller and the beam is
a cantilever under $q$, whose tip moves down by $qL^4/8EI + qL^2/2\kappa GA$
(beam 2). The roller's force $R_L$, upwards, moves the tip up by
$R_L(L^3/3EI + L/\kappa GA)$ (beam 1). The roller allows no movement, so the
two are equal:

```math
R_L = qL \cdot \frac{1/8 + \Omega/2}{1/3 + \Omega} = \frac{3qL}{8} \cdot \frac{1 + 4\Omega}{1 + 3\Omega}
```

after dividing both tip deflections by $L^3/EI$ and using
$EI/(\kappa GA L^2) = \Omega$. The textbook check compares the solver's
reaction with this formula.

## Worked numbers

**The section.** $A = bh = 0.005$ m², $I = bh^3/12 = 4.167 \cdot 10^{-6}$ m⁴,
$G = E/2(1+\nu) = 80.77$ GPa, so $EA = 1.05 \cdot 10^9$ N,
$EI = 8.75 \cdot 10^5$ N m² and $\kappa GA = 3.365 \cdot 10^8$ N. These do not
depend on the length. $\Omega$ does:

```math
\Omega = \frac{EI}{\kappa GA L^2} = \frac{E}{12\kappa G}\left(\frac{h}{L}\right)^2 = \frac{1+\nu}{6\kappa}\left(\frac{h}{L}\right)^2
```

which is $0.0026$ for $L = 1$ m ($L/h = 10$) and $0.065$ for $L = 0.2$ m
($L/h = 2$).

**Deflections in both theories.** With $P = 10$ kN and $q = 10$ kN/m at both
lengths. The last column is the closed form of the ratio, which follows from
the table in [All results](#all-results) by dividing the shear term by the
bending term.

At $L/h = 10$, $L = 1$ m, $\Omega = 0.0026$:

| Case | Where | EB (mm) | T (mm) | T / EB | Closed form |
| --- | --- | --- | --- | --- | --- |
| `beam-cantilever-tip-force` | $w(L)$ | 3.810 | 3.839 | 1.0078 | $1 + 3\Omega$ = 1.0078 |
| `beam-cantilever-uniform` | $w(L)$ | 1.429 | 1.443 | 1.0104 | $1 + 4\Omega$ = 1.0104 |
| `beam-simple-uniform` | $w(L/2)$ | 0.1488 | 0.1525 | 1.0250 | $1 + 9.6\Omega$ = 1.0250 |
| `beam-simple-midspan-force` | $w(L/2)$ | 0.2381 | 0.2455 | 1.0312 | $1 + 12\Omega$ = 1.0312 |
| `beam-fixed-fixed-uniform` | $w(L/2)$ | 0.02976 | 0.03348 | 1.1248 | $1 + 48\Omega$ = 1.1248 |

At $L/h = 2$, $L = 0.2$ m, $\Omega = 0.065$:

| Case | Where | EB (mm) | T (mm) | T / EB | Closed form |
| --- | --- | --- | --- | --- | --- |
| `beam-cantilever-tip-force` | $w(L)$ | 0.03048 | 0.03642 | 1.1950 | $1 + 3\Omega$ = 1.1950 |
| `beam-cantilever-uniform` | $w(L)$ | 0.002286 | 0.002880 | 1.2600 | $1 + 4\Omega$ = 1.2600 |
| `beam-simple-uniform` | $w(L/2)$ | 0.0002381 | 0.0003867 | 1.6240 | $1 + 9.6\Omega$ = 1.6240 |
| `beam-simple-midspan-force` | $w(L/2)$ | 0.001905 | 0.003390 | 1.7800 | $1 + 12\Omega$ = 1.7800 |
| `beam-fixed-fixed-uniform` | $w(L/2)$ | 4.762e-05 | 0.0001962 | 4.1200 | $1 + 48\Omega$ = 4.1200 |

The same $\Omega$ costs the clamped-clamped beam far more than the
cantilever, because its bending deflection is 384 times smaller than
$qL^4/EI$ while its shear term is the simply supported beam's. For a short,
deep beam with both ends clamped, Euler-Bernoulli theory misses most of the
deflection.

**The propped reaction.** $R_L/(qL)$ is 0.3750 in Euler-Bernoulli theory at
both lengths, and in Timoshenko theory 0.3760 at $L/h = 10$ and 0.3954 at
$L/h = 2$, as `make compare` prints. The clamping moment at $L/h = 10$ is
$-1.25$ kNm against $-1.24$ kNm.
