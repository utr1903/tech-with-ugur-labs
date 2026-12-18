# Computational mechanics from zero, part 1: bars and beams solved exactly

In this lab I derive the handbook formulas for bars and beams from scratch and
let SymPy solve them exactly: cut a thin slice out of the member, write down
its equilibrium, add one assumption about how the cross-section moves and
Hooke's law, and out comes a differential equation. Integrate it, fix the
constants from the supports, and you arrive at $PL^3/3EI$ and the rest of the
table you may once have memorised. The lab does this for the axial bar, the
Euler-Bernoulli beam and the Timoshenko beam over ten load cases, prints every
step, and then checks each result in several independent ways. If you
remember from school what a derivative and an integral are, you can follow
every line.

This is part 1 of a series, "Computational mechanics from zero". The exact
solutions are exported as an answer key, a small plain-Python package, so
that the later parts can test numerical methods (starting with finite
elements) against results that are known to be exact.

> Companion post: [Computational mechanics from zero, part 1: bars and beams solved exactly](https://techwithugur.dev/posts/bar-beam-exact-solutions/)

## Prerequisites

- Docker with Compose v2 (tested with Docker 28.3.2 and Compose v2.39.1).
- GNU Make (tested with 3.81, the version macOS ships).
- A few minutes for the first build, which downloads the Python image and
  the libraries; after that the full unattended run took 100 seconds on my
  machine.

Nothing else: Python, SymPy, NumPy, SciPy, matplotlib and the quality tools
all live in the container image. The lab needs no network at run time, no
accounts and no secrets.

## Run it

The short path builds the image, prints every solution with its checks, and
then runs every step and verifies it:

```bash
make up
make e2e
make clean
```

The rest of this README is the long path: the same steps one at a time, with
the mechanics next to each. These are the steps, in the order `make help`
lists them:

| Command | What it does |
| --- | --- |
| `make up` | Build the lab image and take the tour of every solution |
| `make cases` | List the load cases |
| `make derive` | Print one derivation: `make derive CASE=<name> [THEORY=...] [FORMAT=latex]` |
| `make check` | Run every check on every solution |
| `make compare` | Compare the two beam theories over the slenderness |
| `make figures` | Draw the README's figures from the exact solutions |
| `make key` | Write the exact solutions as plain Python functions |
| `make e2e` | Run every step from a clean build and verify it (a few minutes; longer on the first build) |
| `make test` | Run the quality gate |
| `make clean` | Stop the lab; delete its output and both lab images |

## The lecture

Every step is a Make target that runs in a container. Make prints the
`docker compose` command before it runs it. Every output below is pasted from
one session on my machine, run in the order of this README after a
`make clean`; long outputs are shortened, and every cut is marked with `...`
and said in the text. The lab's results use no clock and no randomness, so
you will see the same text.

The symbols follow one notation table, shared by the whole series; it is at
the top of [MATHS.md](MATHS.md#notation). Code comments spell the symbols in
plain text (`phi`, `kGA`). The stiffnesses are single symbols: $EA$ is one
quantity, the product of $E$ and $A$, and SymPy treats it as one positive
symbol, which keeps the printed results in the form a handbook uses.

### Sign conventions

Every formula in this lab, and in the later parts, uses the conventions
below. They are fixed once, here, in three figures.

- The axis $x$ runs along the member from the left end, $0 \le x \le L$.
- Bars: the displacement $u$ and the load $q$ are positive along $+x$.
- Beams: $z$ points down. The deflection $w$ and the load $q$ are positive
  along $+z$, so a beam under gravity has positive $q$ and sags with
  positive $w$.
- On a cut whose outward normal points along $+x$ (the right-hand face of a
  slice): $N$ is positive along $+x$ (tension), $V$ is positive along $+z$
  (down), and $M$ is positive when it stretches the fibres at $z \gt 0$, the
  bottom (sagging). On the left-hand face, with outward normal $-x$, each of
  them acts the other way round.
- The rotation $\varphi$ of a cross-section is positive when a point at depth
  $z$ moves by $u_x = -z\varphi$ along the axis. In Euler-Bernoulli theory
  this makes $\varphi = w'$.

![A short bar slice of length dx with the axis x and the displacement u pointing right; the normal force N acts to the left on the left face and N + dN to the right on the right face, and the load q dx acts to the right along the slice; all arrows are positive as drawn](images/bar-slice.svg)

![A short beam slice of length dx with x to the right and z and w pointing down; the load q dx presses down on top; on the left face the shear force V points up and the moment M turns one way, on the right face V + dV points down and M + dM turns the other way; all arrows are positive as drawn](images/beam-slice.svg)

![Two bent beams side by side. Left, Euler-Bernoulli: the cross-section stays perpendicular to the deflected axis, so its rotation equals the slope, phi = w'. Right, Timoshenko: the cross-section rotates by its own angle phi, and the gap between the slope w' and phi is the shear strain gamma = w' - phi](images/beam-kinematics.svg)

The arrows on the slices are the positive directions, not the directions of
any particular load. The third figure is the one assumption that separates
the two beam theories; it returns in step 4.

### Before step 1: build the lab and take the tour

```bash
make up
make cases
```

`make up` builds the one image every step runs in and then prints every
solution at a glance: its key result, its support reactions, and a count for
each check (step 6 explains them). What you should see (Docker's build output
and 15 of the 16 solutions cut):

```text
docker compose --profile steps build lab
...
docker compose --profile steps run --rm lab app tour
Bar, tip force (bar)
--------------------
         L⋅P
  u(L) = ───
         EA 
  R(0) = P
  residual    5 of 5 differences are exactly 0
  textbook    3 of 3 differences are exactly 0
  statics     1 of 1 differences are exactly 0
  solve_bvp   largest relative difference 1.6e-15 over u, N (limit 1e-06)

...

Next: `make derive CASE=<name>` shows one derivation step by step,
`make check` prints every check, `make compare` sets the
theories side by side.
```

The fractions are SymPy's own text rendering. `make cases` lists the ten load
cases, the names `make derive` takes, one per line with the theories it is
solved in: the bars `bar-tip-force`, `bar-own-weight`, `bar-fixed-fixed-ramp`
and `bar-taper-tip-force`, and the beams `beam-cantilever-tip-force`,
`beam-cantilever-uniform`, `beam-simple-uniform`,
`beam-simple-midspan-force`, `beam-fixed-fixed-uniform` and
`beam-propped-uniform`, each beam in `euler-bernoulli` and `timoshenko`
theory: 16 solutions in all.

### The reference section

To turn formulas into millimetres, every figure and every numerical check uses
one steel rectangle: $E = 210$ GPa, $\nu = 0.3$, width $b = 0.05$ m, height
$h = 0.1$ m, $\kappa = 5/6$ (the shear correction factor, step 4), and
$L = 1$ m, so the slenderness is $L/h = 10$.
The loads are $P = 10$ kN, $q = 10$ kN/m and $q_0 = 10$ kN/m; the hanging
bar carries its own weight $q = \rho g A$ with $\rho = 7850$ kg/m³ and
$g = 9.81$ m/s², and the tapered bar has $\alpha = 0.5$. From these:

```math
A = bh = 0.005\ \text{m}^2, \qquad I = \frac{bh^3}{12} = 4.167 \cdot 10^{-6}\ \text{m}^4, \qquad G = \frac{E}{2(1+\nu)} = 80.77\ \text{GPa}
```

```math
EA = 1.05 \cdot 10^{9}\ \text{N}, \qquad EI = 8.75 \cdot 10^{5}\ \text{N m}^2, \qquad \kappa GA = 3.365 \cdot 10^{8}\ \text{N}, \qquad \Omega = \frac{EI}{\kappa GA L^2} = 0.0026
```

$\Omega$ measures the shear flexibility against the bending flexibility; it
matters in steps 4 and 5.

The lab holds these numbers in one module, `src/app/reference/section.py`.

### Step 1: the bar

**The idea.** A bar carries load only along its axis: a rod hanging from the
ceiling, or a tie in a roof truss. Each cross-section moves by $u(x)$ along
the axis, and the bar stretches where $u$ changes.

**Equilibrium.** Cut a slice of length $\mathrm{d}x$ out of the bar (the first
figure above). On its left face the normal force $N$ pulls to the left, on its
right face $N + \mathrm{d}N$ pulls to the right, and the load on the slice is
$q\mathrm{d}x$. The forces along $x$ add up to zero,
$-N + (N + \mathrm{d}N) + q\mathrm{d}x = 0$, and dividing by $\mathrm{d}x$
gives (1). **Kinematics.** Two points $\mathrm{d}x$ apart move by $u$ and
$u + \mathrm{d}u$, so the stretch per unit length, the strain, is (2).
**Material law.** Hooke's law for a linear elastic material is (3).

```math
N' + q = 0 \qquad (1) \qquad\qquad \varepsilon = u' \qquad (2) \qquad\qquad \sigma = E\varepsilon \qquad (3)
```

**Section force.** The normal force is the stress summed over the
cross-section. By (2) and (3) the stress is the same at every point of the
section, so

```math
N = \int_A \sigma \mathrm{d}A = EAu' \qquad (4)
```

Put (4) into (1) and you have the governing equation of the bar,
$(EAu')' + q = 0$: second order in $u$, so two constants and two boundary
conditions.

**Boundary conditions** come in two kinds. A *kinematic* condition
prescribes a displacement: a fixed end has $u = 0$. A *static* condition
prescribes a force: a free end with a force $P$ on it has $N(L) = P$, an
unloaded free end has $N(L) = 0$.

**By hand: the tip force.** No load along the bar, so (1) gives $N' = 0$ and
$N = C_1$. The free end says $N(L) = P$, so $C_1 = P$. Then (4) gives
$u' = P/EA$, so $u = Px/EA + C_2$, and the fixed end, $u(0) = 0$, gives
$C_2 = 0$:

```math
u(x) = \frac{Px}{EA}, \qquad u(L) = \frac{PL}{EA} = \frac{10^4 \cdot 1}{1.05 \cdot 10^9}\ \text{m} = 0.00952\ \text{mm}
```

That is the first line of the tour. Each load case has a figure with three
panels: the structure with its supports and load, the internal force, and the
displacement. The diagrams draw positive values above their axis line; for
$N$ that is tension.

![Bar, tip force: a bar fixed at the left wall with a force P pulling at its right end; the normal force N is 10 kN, constant along the length; the displacement u rises linearly to 0.00952 mm at the tip](images/bar-tip-force.svg)

**Own weight.** Hang the bar and let it carry itself: $q = \rho g A$ along the
whole length, $N(L) = 0$ at the free end. The same two integrations give
$N = q(L - x)$ and $u = qx(2L - x)/2EA$, so the top section carries the whole
weight, $R_0 = qL$, and the tip moves $qL^2/2EA$. For the steel rod
$q = 385.04$ N/m, and the tip moves 0.000183 mm.

![Bar, own weight: a bar fixed at the left with a uniform axial load along it; the normal force falls linearly from 0.385 kN at the support to zero at the free end; the displacement grows along a parabola to 0.000183 mm at the tip](images/bar-own-weight.svg)

**A statically indeterminate bar.** Fix both ends and load the bar with
$q = q_0 x/L$, rising from zero on the left. Equilibrium alone cannot say how
the two supports share the load; that depends on the stretching, and the
second boundary condition $u(L) = 0$ settles it. Here is the end of the
derivation as the lab prints it (the first three steps and the
solving of the boundary equations, $C_1 = q_0 L/6$ and $C_2 = 0$, cut):

```bash
make derive CASE=bar-fixed-fixed-ramp
```

```text
docker compose --profile steps run --rm lab app derive bar-fixed-fixed-ramp  
Bar fixed at both ends, linearly rising load (bar)

...

Write one equation per boundary condition
  C₂ = 0
               2       
  C₁⋅L        L ⋅q₀    
  ──── + C₂ - ───── = 0
   EA         6⋅EA     

...

Put the constants into the fields
         q₀⋅x⋅(L - x)⋅(L + x)
  u(x) = ────────────────────
                6⋅EA⋅L       
            ⎛ 2      2⎞
         q₀⋅⎝L  - 3⋅x ⎠
  N(x) = ──────────────
              6⋅L      

Reactions
         L⋅q₀
  R(0) = ────
          6  
         L⋅q₀
  R(L) = ────
          3  
```

The two boundary equations are $u(0) = 0$ and $u(L) = 0$, in that order. A
reaction is the force the support puts on the bar, counted positive against
the positive load direction: $R_0 = N(0)$ and $R_L = -N(L)$. The right support
takes twice as much as the left, $q_0 L/3$ against $q_0 L/6$, because the load
is heavier near it. With $q_0 = 10$ kN/m that is 3.33 kN and 1.67 kN,
together the total load $q_0 L/2 = 5$ kN.

![Bar fixed at both ends with a load rising linearly from left to right; the normal force falls from 1.67 kN of tension at the left end through zero to 3.33 kN of compression at the right end; the displacement is zero at both ends with a peak of 0.000611 mm](images/bar-fixed-fixed-ramp.svg)

**A tapered bar.** If the area shrinks along the bar, $A = A_0(1 - \alpha x/L)$,
then $N = P$ still, but $u' = P/EA(x)$ has a variable denominator and the
integral produces a logarithm:

```math
u(x) = -\frac{PL}{EA_0 \alpha} \ln\left(1 - \frac{\alpha x}{L}\right), \qquad u(L) = \frac{PL}{EA_0} \cdot \frac{-\ln(1 - \alpha)}{\alpha}
```

With $\alpha = 0.5$ the factor is $2\ln 2 = 1.386$: the tip moves 0.0132 mm
instead of 0.00952 mm. The integral, and a trap SymPy sets in it, are in
[MATHS.md, the tapered bar](MATHS.md#bar-4-tapered-bar-tip-force); all four
bar derivations are in [MATHS.md, the bars](MATHS.md#bars).

![Tapered bar, tip force: a bar whose cross-section narrows towards the free end, pulled by P; the normal force is 10 kN throughout; the displacement curves upwards, faster near the thin end, to 0.0132 mm](images/bar-taper-tip-force.svg)

### Step 2: the Euler-Bernoulli beam

**The idea.** A beam carries load across its axis and resists by bending. Now
the slice (the second figure above) has a shear force $V$ and a bending
moment $M$ on each face.

**Equilibrium.** Forces along $z$: $V$ acts up on the left face,
$V + \mathrm{d}V$ down on the right face, the load $q\mathrm{d}x$ down, so
$-V + (V + \mathrm{d}V) + q\mathrm{d}x = 0$. Moments about the centre of the
right face, counting positive the turning sense of $M + \mathrm{d}M$ as drawn:
the two moments give $(M + \mathrm{d}M) - M$, the shear force on
the left face acts with the lever arm $\mathrm{d}x$ and gives
$-V\mathrm{d}x$, and the load gives $q\mathrm{d}x \cdot \mathrm{d}x/2$,
which vanishes faster than $\mathrm{d}x$. Dividing by $\mathrm{d}x$:

```math
V' = -q \qquad (5) \qquad\qquad M' = V \qquad (6)
```

**Kinematics.** Euler-Bernoulli theory assumes that a cross-section stays
plane and perpendicular to the deflected axis (left half of the third figure
above). The section then turns by the slope of the axis, $\varphi = w'$, and
a fibre at depth $z$ moves by $u_x = -zw'$ along the axis. Its strain is the
derivative of that:

```math
\varepsilon = -zw'' \qquad (7)
```

A beam sagging under its load has $w'' \lt 0$, so the bottom fibres ($z \gt 0$)
are stretched, as they should be.

**Material law and section force.** The depth $z$ is measured from the
centroid of the section, so $\int_A z \mathrm{d}A = 0$ and bending alone
produces no normal force. With Hooke's law, $\sigma = E\varepsilon$, the
moment of the stresses about the axis is

```math
M = \int_A z\sigma \mathrm{d}A = -E w'' \int_A z^2 \mathrm{d}A = -EIw'' \qquad (8)
```

**The governing equation.** (6) turns (5) into $M'' = -q$, and (8) turns that
into $-(EIw'')'' = -q$:

```math
(EIw'')'' = q \qquad (9)
```

Four derivatives, so four constants and four boundary conditions, two at each
end. Kinematic: a clamped end has $w = 0$ and $\varphi = 0$; a pinned end
or a roller has $w = 0$. Static: a pinned end or a roller has $M = 0$; a free
end has $M = 0$ and $V$ equal to the force on it.

**The cantilever with a tip force.** The lab integrates (5), (6) and (8) one
step at a time, which is how you would do it by hand, and fixes the constants
at the end:

```bash
make derive CASE=beam-cantilever-tip-force
```

```text
docker compose --profile steps run --rm lab app derive beam-cantilever-tip-force  
Cantilever, tip force (euler-bernoulli)

Write the equilibrium with the load
  d           
  ──(V(x)) = 0
  dx          

Integrate the load to the shear force
  V(x) = C₁

Integrate the shear force to the bending moment
  M(x) = C₁⋅x + C₂

Integrate the bending moment to the rotation
               2            
           C₁⋅x    C₂⋅x     
  φ(x) = - ───── - ──── + C₃
           2⋅EI     EI      

Integrate the rotation to the deflection
               3       2            
           C₁⋅x    C₂⋅x             
  w(x) = - ───── - ───── + C₃⋅x + C₄
           6⋅EI    2⋅EI             

Write one equation per boundary condition
  C₄ = 0
  C₃ = 0
  C₁⋅L + C₂ = 0
  C₁ = P

Solve the boundary equations for the constants
  C₁ = P
  C₂ = -L⋅P
  C₃ = 0
  C₄ = 0

Put the constants into the fields
            2          
         P⋅x ⋅(3⋅L - x)
  w(x) = ──────────────
              6⋅EI     
...

Reactions
  R(0) = P
  M(0) = -L⋅P
```

The fields $\varphi$, $M$ and $V$ are cut above; they are $Px(2L - x)/2EI$,
$-P(L - x)$ and $P$. The rotation step uses (8) as $\varphi' = w'' = -M/EI$.
The four boundary equations are, in order, $w(0) = 0$ and $\varphi(0) = 0$ at
the clamp, $M(L) = 0$ and $V(L) = P$ at the free end. At $x = L$:

```math
w(L) = \frac{PL^3}{3EI} = \frac{10^4 \cdot 1^3}{3 \cdot 8.75 \cdot 10^5}\ \text{m} = 3.81\ \text{mm}
```

The clamp holds the beam with the force $R_0 = V(0) = P$ and the moment
$M_0 = M(0) = -PL$; the minus sign means hogging, with the top fibres in
tension.

![Cantilever, tip force: a beam clamped at the left wall with a downward force P at its free right end; the shear force V is 10 kN along the whole beam; the bending moment is -10 kNm at the clamp, drawn above the axis, and falls linearly to zero at the tip; the deflected shape, magnified 20 times, reaches 3.81 mm in Euler-Bernoulli theory and 3.84 mm in Timoshenko theory](images/beam-cantilever-tip-force.svg)

**Reading the diagrams.** The shear-force panel says "positive values drawn
up", and that is a drawing rule, not a direction of force. By the convention
above, a positive $V$ pushes *down* on a right-hand face; here $V = P \gt 0$
everywhere, and the diagram draws it above the axis line. The moment panel
does the opposite on purpose: positive (sagging) moments are drawn below the
axis, on the side whose fibres are in tension, the usual engineering habit,
so the hogging moment at the clamp sits above the line. The deflection panel
draws $w$ downwards, as the beam really moves, magnified so that it can be
seen. Both theories are drawn; step 4 explains the second.

**The other beam cases.** The same four integrations solve every beam; only
the load and the four boundary conditions change. Each figure states its own
numbers, and the full derivations are in [MATHS.md, the beams](MATHS.md#beams).

A cantilever under a uniform load gives $w(L) = qL^4/8EI$, 1.43 mm here:

![Cantilever, uniform load: a clamped beam under a uniform downward load; the shear force falls linearly from 10 kN at the clamp to zero at the tip; the moment is -5 kNm at the clamp and zero at the tip; the deflected shape, magnified 50 times, reaches 1.43 mm in Euler-Bernoulli theory and 1.44 mm in Timoshenko theory](images/beam-cantilever-uniform.svg)

A simply supported beam (a pin on the left, a roller on the right) under a
uniform load gives the most quoted beam formula, $w(L/2) = 5qL^4/384EI$, and
the largest moment $qL^2/8$:

![Simply supported beam, uniform load: a beam on a pin and a roller under a uniform load; the shear force falls linearly from 5 kN to -5 kN; the moment is a parabola with 1.25 kNm at midspan, drawn below the axis; the deflection, magnified 500 times, is 0.149 mm in Euler-Bernoulli theory and 0.153 mm in Timoshenko theory](images/beam-simple-uniform.svg)

A single force at midspan is a load at one point, and the lab writes it with a
Macaulay bracket, $q = P\langle x - L/2\rangle^{-1}$. The bracket
$\langle x - a\rangle^n$ is $(x - a)^n$ to the right of $a$ and zero to its
left, and $n = -1$ stands for a unit force concentrated at $a$. Integrating it
makes $V$ drop by $P$ at midspan, from $P/2$ to $-P/2$, puts a kink in $M$,
and gives $w(L/2) = PL^3/48EI$. The rules are in
[MATHS.md, Macaulay brackets](MATHS.md#macaulay-brackets). `make derive`
prints the bracket the same way, as `<x - L/2>` with its power above it, in
text as in LaTeX; the power is written even when it is 0 or 1, so a step
and a ramp stay apart.

![Simply supported beam, force at midspan: a beam on a pin and a roller with a downward force P in the middle; the shear force is 5 kN on the left half and jumps to -5 kN at the force; the moment is a triangle with 2.5 kNm at midspan; the deflection, magnified 500 times, is 0.238 mm in Euler-Bernoulli theory and 0.246 mm in Timoshenko theory](images/beam-simple-midspan-force.svg)

A beam clamped at both ends is statically indeterminate: four reactions, only
two equilibrium equations. The clamping conditions settle it and give
$M_0 = -qL^2/12$ at each end and $w(L/2) = qL^4/384EI$, a fifth of the simply
supported beam's deflection:

![Beam clamped at both ends, uniform load: the shear force falls from 5 kN to -5 kN; the moment is -0.833 kNm at both clamps and 0.417 kNm at midspan; the deflection, magnified 2000 times, is 0.0298 mm in Euler-Bernoulli theory and 0.0335 mm in Timoshenko theory](images/beam-fixed-fixed-uniform.svg)

The sixth beam, the propped cantilever, has a surprise of its own in step 5.

### Step 3: letting SymPy integrate

The derivations above are SymPy's work, but the route is the one you take by
hand, written out in `src/app/solve/`:

```math
N = -\int q \mathrm{d}x + C_1, \qquad u = \int \frac{N}{EA} \mathrm{d}x + C_2
```

```math
V = -\int q \mathrm{d}x + C_1, \qquad M = \int V \mathrm{d}x + C_2, \qquad \varphi = -\int \frac{M}{EI} \mathrm{d}x + C_3, \qquad w = \int (\varphi + \gamma) \mathrm{d}x + C_4
```

The bar line is (1) and (4) integrated; the beam line is (5), (6) and (8),
with the shear strain $\gamma$ in its last step: zero in Euler-Bernoulli
theory, $V/\kappa GA$ in Timoshenko theory (step 4). One routine serves both
beam theories. Each boundary condition then becomes one linear equation in
the constants, SymPy solves them, and the constants go back into the fields.
Every step is recorded as data, and two renderers print it: the text you have
seen, and LaTeX, for pasting a derivation into your own notes. For the same
cantilever (everything but the deflection cut):

```bash
make derive CASE=beam-cantilever-tip-force FORMAT=latex
```

```text
docker compose --profile steps run --rm lab app derive beam-cantilever-tip-force  --format latex
Cantilever, tip force (euler-bernoulli)

...
$$ w{\left(x \right)} = \frac{P x^{2} \left(3 L - x\right)}{6 EI} $$
...
```

Three details (assumptions on the symbols, a real logarithm for the tapered
bar, a tidy display form) make SymPy behave like a careful person with a
pencil; they are in
[MATHS.md, letting SymPy integrate](MATHS.md#letting-sympy-integrate).

### Step 4: the Timoshenko beam

**The idea.** Euler-Bernoulli theory keeps every cross-section perpendicular
to the bent axis, so the beam cannot deform in shear. That is a good
assumption for a long, thin beam and a poor one for a short, deep one.
Timoshenko theory lets the section rotate by its own angle $\varphi$ (right
half of the third figure above), and the difference between the slope and
the rotation is the shear strain $\gamma = w' - \varphi$.

**Section forces.** The equilibrium of the slice, (5) and (6), does not care
how the section moves, so it stays. A fibre at depth $z$ now moves by
$u_x = -z\varphi$, so the normal strain is $-z\varphi'$ and the moment is (8)
with $\varphi$ in place of $w'$. The shear stress $\tau = G\gamma$ summed
over the section gives the shear force; it is not really uniform over the
height, and the factor $\kappa$ ($5/6$ for a rectangle, taken from the
literature, not derived here) corrects for that:

```math
M = -EI\varphi' \qquad (10) \qquad\qquad V = \kappa GA(w' - \varphi) \qquad (11)
```

**The governing equations.** Put (11) into (5), and (10) and (11) into (6):

```math
\bigl(\kappa GA(w' - \varphi)\bigr)' + q = 0 \qquad (12) \qquad\qquad (EI\varphi')' + \kappa GA(w' - \varphi) = 0 \qquad (13)
```

Two coupled equations of second order, so four constants as before. One
boundary condition changes meaning: a clamp now holds the *section* still,
$\varphi = 0$, while the axis may leave the clamp at a slope $w' = \gamma$.

**Solving it.** On the hand route only the last integration changes: (10)
gives $\varphi' = -M/EI$ as before, and (11) gives $w' = \varphi + V/\kappa GA$.

```bash
make derive CASE=beam-cantilever-tip-force THEORY=timoshenko
```

What you should see (the first three integrations, the constants, the
reactions and the fields $\varphi$, $M$ and $V$, all the same as in
Euler-Bernoulli theory, cut):

```text
docker compose --profile steps run --rm lab app derive beam-cantilever-tip-force --theory timoshenko 
Cantilever, tip force (timoshenko)

...

Write the shear strain
      V(x)
  γ = ────
      κGA 

Integrate the rotation to the deflection
               3       2                       
           C₁⋅x    C₂⋅x         x⋅(C₁ + C₃⋅κGA)
  w(x) = - ───── - ───── + C₄ + ───────────────
           6⋅EI    2⋅EI               κGA      

...

Put the constants into the fields
            2                
         P⋅x ⋅(3⋅L - x)   P⋅x
  w(x) = ────────────── + ───
              6⋅EI        κGA
...
```

The deflection is the Euler-Bernoulli one plus a shear term $Px/\kappa GA$.
At the tip:

```math
w(L) = \frac{PL^3}{3EI} + \frac{PL}{\kappa GA} = 3.81\ \text{mm} + \frac{10^4 \cdot 1}{3.365 \cdot 10^8}\ \text{m} = 3.81\ \text{mm} + 0.0297\ \text{mm} = 3.84\ \text{mm}
```

Less than one per cent more. Divide one by the other, write $EI/\kappa GA$
with the section's $E$, $G$, $b$ and $h$, and the ratio depends only on the
slenderness:

```math
\frac{w_T(L)}{w_{EB}(L)} = 1 + \frac{3EI}{\kappa GA L^2} = 1 + 3\Omega = 1 + \frac{1+\nu}{2\kappa}\left(\frac{h}{L}\right)^2
```

**When shear matters.** `make compare` evaluates both exact solutions for
lengths from $L = h$ to $L = 100h$ with the height fixed, divides them, and
prints the closed form next to the result. Its first table (the other two
cut here; they come back in step 5):

```text
docker compose --profile steps run --rm lab app compare
Tip deflection ratio w_T(L) / w_EB(L), cantilever with a tip force
------------------------------------------------------------------
    L/h        solved   closed form
      1        1.7800        1.7800
      2        1.1950        1.1950
      3        1.0867        1.0867
      5        1.0312        1.0312
     10        1.0078        1.0078
     20        1.0019        1.0019
     50        1.0003        1.0003
    100        1.0001        1.0001
...
```

At $L/h = 10$ shear adds 0.78 per cent: Euler-Bernoulli theory is fine for the
reference beam. At $L/h = 2$, a block twice as long as it is deep, it adds
19.5 per cent ($\Omega = 0.065$), and at $L/h = 1$ the beam deflects 1.78
times as much as the slender theory says. The first figure below shows the
whole deflected shape at $L/h = 2$ and $L/h = 10$; the second plots the
table's ratio against the closed form.

![Two panels of the cantilever's deflected shape divided by the Euler-Bernoulli tip deflection, against x/L. At L/h = 2 the Timoshenko curve runs clearly below the Euler-Bernoulli one and ends at 1.195 at the tip; at L/h = 10 the two curves lie on top of each other, with a tip ratio of 1.008](images/theories-short-slender.svg)

![The tip deflection ratio of the cantilever, Timoshenko over Euler-Bernoulli, against the slenderness L/h on a logarithmic axis from 1 to 100; the exact solutions sit on the closed-form curve, which falls from 1.78 at L/h = 1 through 1.195 at L/h = 2 and 1.008 at L/h = 10 towards 1](images/deflection-ratio.svg)

How much shear adds also depends on the supports; the factor for every beam
is in [MATHS.md, worked numbers](MATHS.md#worked-numbers). As
$\kappa GA \to \infty$ the shear term disappears and every Timoshenko result
turns into the Euler-Bernoulli one; `make check` tests that limit (step 6).

### Step 5: the indeterminate surprise

In every beam so far, $V$ and $M$ are the same in both theories; only $w$
changes. That is no accident. In a statically determinate beam (the two
cantilevers, the two simply supported beams) the reactions follow from the
equilibrium of the whole beam, and $V$ and $M$ at any point from the
equilibrium of the piece on one side of a cut. No material law and no
kinematics enter, so the theory cannot change them. The short proof is in
[MATHS.md, the proof](MATHS.md#why-v-and-m-do-not-depend-on-the-theory).

The converse does not hold. The beam clamped at both ends is statically
indeterminate, yet by symmetry its $V$ and $M$ also agree in both theories
(the shear term in its boundary equations is $(M(L) - M(0))/\kappa GA$, which
symmetry makes zero). Indeterminacy is necessary for a difference, not
sufficient.

The propped cantilever (clamped at $x = 0$, a roller at $x = L$, uniform load)
is indeterminate and not symmetric. The prop's reaction is the force that
brings the tip of a cantilever back to $w(L) = 0$, and that depends on how
the cantilever deflects. In Euler-Bernoulli theory it is the textbook
$R_L = 3qL/8$. In Timoshenko theory:

```bash
make derive CASE=beam-propped-uniform THEORY=timoshenko
```

What you should see (everything before the fields, the fields $w$, $\varphi$
and $M$, and the other two reactions cut):

```text
docker compose --profile steps run --rm lab app derive beam-propped-uniform --theory timoshenko 
Propped cantilever, uniform load (timoshenko)

...

Put the constants into the fields
  Ω = EI/(κGA L²)
...
         q⋅(12⋅L⋅Ω + 5⋅L - 24⋅Ω⋅x - 8⋅x)
  V(x) = ───────────────────────────────
                   8⋅(3⋅Ω + 1)          

Reactions
...
         3⋅L⋅q⋅(4⋅Ω + 1)
  R(L) = ───────────────
           8⋅(3⋅Ω + 1)  
...
```

So, with $\Omega = EI/(\kappa GA L^2)$:

```math
R_L = \frac{3qL}{8} \cdot \frac{1 + 4\Omega}{1 + 3\Omega}
```

The two cantilever results confirm it by superposition
([MATHS.md](MATHS.md#why-v-and-m-do-not-depend-on-the-theory)): shear raises
the tip deflection under the load by the factor $1 + 4\Omega$, but the tip's
give under the prop only by $1 + 3\Omega$, so the prop has to push harder. As
$\Omega \to 0$ the factor goes to 1 and $3qL/8$ comes back. The rest of
`make compare` prints the reaction over the slenderness, and which beams have
the same $V$ and $M$ in both theories (the first table, shown in step 4, cut):

```text
...
Propped beam reaction R_L / (q L), Timoshenko
---------------------------------------------
    L/h        solved    by formula
      1        0.4298        0.4298
      2        0.3954        0.3954
      3        0.3850        0.3850
      5        0.3788        0.3788
     10        0.3760        0.3760
     20        0.3752        0.3752
     50        0.3750        0.3750
    100        0.3750        0.3750

Shear force V and bending moment M in the two theories
------------------------------------------------------
beam-cantilever-tip-force: V and M agree in both theories
beam-cantilever-uniform: V and M agree in both theories
beam-simple-uniform: V and M agree in both theories
beam-simple-midspan-force: V and M agree in both theories
beam-fixed-fixed-uniform: V and M agree in both theories
beam-propped-uniform: V and M differ in the two theories
```

For the reference beam, $L/h = 10$, the prop takes $0.3760qL$, 3.76 kN,
instead of 3.75 kN, and the clamping moment shrinks from 1.25 kNm to
1.24 kNm in size. A small change, but now the theories disagree about the
internal forces themselves, not only about the deflection. At $L/h = 1$ the
prop takes $0.4298qL$ against $0.375qL$.

![Propped cantilever, uniform load: a beam clamped on the left and on a roller on the right under a uniform load; the shear force starts at 6.25 kN in Euler-Bernoulli theory and 6.24 kN in Timoshenko theory and ends at -3.75 kN and -3.76 kN; the moments are -1.25 kNm and -1.24 kNm at the clamp and 0.703 kNm and 0.707 kNm in the span; the largest deflections, magnified 1000 times, are 0.0619 mm and 0.0662 mm](images/beam-propped-uniform.svg)

### Step 6: the checks

A derivation printed by a program is only as good as the program, so every one
of the 16 solutions is tested in several independent ways, and each test
prints what it computed rather than a verdict. `make check` runs them all;
here are its lines for one solution and its last line (the other 15 solutions,
and the `solve_bvp` lines for $\varphi$, $M$ and $V$, cut):

```text
docker compose --profile steps run --rm lab app check
...
Cantilever, tip force (timoshenko)
----------------------------------
  residual    (κGA (w' - φ))' + q: 0
  residual    (EI φ')' + κGA (w' - φ): 0
  residual    V' + q (5): 0
  residual    M' - V (6): 0
  residual    M + EI φ' (10): 0
  residual    V - κGA (w' - φ) (11): 0
  residual    w(0): 0
  residual    phi(0): 0
  residual    M(L): 0
  residual    V(L) - P: 0
  textbook    w(x) - handbook: 0
  textbook    w(L) - handbook: 0
  statics     V(L) - V(0) + ∫q dx (global balance): 0
  statics     M(L) - M(0) - L V(L) - ∫x q dx (global balance): 0
  limit       lim κGA→∞ w - w_EB: 0
  limit       lim κGA→∞ φ - φ_EB: 0
  limit       lim κGA→∞ M - M_EB: 0
  limit       lim κGA→∞ V - V_EB: 0
  solve_bvp   w, largest relative difference over 201 points per span: 7.9e-16 (limit 1e-06)
...
286 of 286 checks passed
```

What each kind of line tests, and what it does not:

- **residual.** The solution is put back into the governing equations, which
  the theory modules in `src/app/theory/` build and the solver never touches
  ((12) and (13) here, (9) for Euler-Bernoulli, $(EAu')' + q = 0$ for a bar),
  into each relation that ties the fields together ((1) and (4); (5), (6),
  (8) and $\varphi = w'$; or (5), (6), (10) and (11)), and into every
  boundary condition. Each difference must simplify to exactly 0, for all $x$
  and all values of the symbols. For the midspan force the derivative of the
  bracket carries the point load, so that residual is exactly 0 too.
- **textbook.** `src/app/checks/handbook.py` holds the handbook formulas,
  typed in by hand; it imports nothing from the solver or the case list. The
  difference must simplify to exactly 0. Bars and Euler-Bernoulli beams are
  compared as whole curves (the midspan force on each half), Timoshenko beams
  as the Euler-Bernoulli curve plus the shear term, and the propped beam by
  its reaction formula and midspan deflection.
- **statics.** Integrating (5) and (6) over the whole member gives two
  balances between the end values of $V$ and $M$, the total load and its
  moment about $x = 0$ (one balance of $N$ for a bar). This is the global
  balance of the end forces against the load, and since it follows from (5)
  and (6) alone it holds whatever the integration constants are: it cannot
  detect a wrong split of the reactions in a statically indeterminate member
  (a propped beam with a wrong $R_L$ would pass it), and it says nothing
  about the fields in between. The boundary residuals and the textbook
  reaction lines check the split.
- **limit.** The symbolic limit of each Timoshenko field as
  $\kappa GA \to \infty$, minus the Euler-Bernoulli field, must be exactly 0.
- **solve_bvp.** SciPy's `solve_bvp` solves the first-order system ($u$ and
  $N$, or $w$, $\varphi$, $M$ and $V$) numerically with the reference
  numbers, knowing nothing of the exact solution, at its own tolerance of
  $10^{-10}$; the midspan force as two half-spans on a common unit interval,
  joined by continuity and the jump $V^+ = V^- - P$. The line reports the
  largest difference on 201 points per span (so on 201 points of each
  half-span for the midspan force), divided by the largest exact value of
  the field, against a limit of $10^{-6}$. The largest value printed over
  all 16 solutions is 6.7e-09, for $u$ of the tapered bar. One set of numbers confirms the formulas at that
  point only, not for every value of the symbols.
- **sympy Beam.** For the six Euler-Bernoulli beams, SymPy's own `Beam` class
  is built from the supports and loads alone, and its deflection is compared
  exactly at $x = kL/16$, 17 points. `Beam` counts loads and deflections
  positive upwards, the opposite of this lab, so the load enters as $-q$ (a
  point force as $-P$) and its deflection is compared with $-w$. It comes
  from the same library as the solver, so it is less independent than SciPy.

`make check` exits non-zero if any line fails; the tour prints the same lines
as counts.

### Step 7: the answer key

`make key` prints:

```text
docker compose --profile steps run --rm lab app key
Wrote 17 files to /app/output/answer_key
  __init__.py
  bar_fixed_fixed_ramp.py
...
```

(The other 15 module names cut.) It writes the 16 solutions as plain Python
functions to `output/answer_key/`, one module per solution plus a registry,
using nothing but the standard library. The same package is committed as
[src/answer_key/](src/answer_key/__init__.py), and `make e2e` checks that the
two are identical. Each module has one function per field ($u$ and $N$, or
$w$, $\varphi$, $M$ and $V$) with the parameters as keyword-only floats, and
states the sign conventions in its docstring. For example, the Timoshenko
cantilever at the reference numbers, saved as `example.py` in the lab folder:

```python
import answer_key
s = answer_key.SOLUTIONS["beam-cantilever-tip-force", "timoshenko"]
print(s.parameters)
values = {"EI": 875000.0, "kGA": 336538461.5384616, "L": 1.0, "P": 10000.0}
print(s.fields["w"](1.0, **values))
```

Run it in the lab's image with
`docker compose --profile steps run --rm -T lab python - < example.py`:

```text
('EI', 'kGA', 'L', 'P')
0.0038392380952380948
```

That is the 3.84 mm of step 4, in metres. At a point load $V$ jumps, and the
key returns the value just to the right of the load for every $x$ at or
beyond the load point, so evaluate $V$ a little away from it: a
floating-point $x$ meant to be $L/2$ may land on either side.

The key is what this lab hands on. The later parts of the series solve the
same cases numerically, starting with finite elements, and measure their
error against these functions rather than against a handbook.

### The figures

`make figures` draws all 15 figures of this README into `output/` and prints
one line per file. Every curve is evaluated through the answer key, and the
files come out the same, byte for byte, on every run.

### Everything at once: make e2e

`make e2e` is the whole lecture, unattended: the quality gate (`make test`:
Ruff, mypy in strict mode, deptry and pytest), the tour, every check, the
comparison, all 16 solutions derived in text and in LaTeX, the figures
compared byte for byte with `images/`, the key compared with
`src/answer_key/` and imported with SymPy blocked. It ends with (everything
before it cut):

```text
...
The 15 figures equal the committed copies in images/.
docker compose --profile steps run --rm lab app key
Wrote 17 files to /app/output/answer_key
...
The generated answer key equals src/answer_key (16 solution modules).
16 solutions evaluated at x = L/2
The answer key imports with SymPy blocked.

e2e summary: 32 derivations, 15 figures, 16 key modules, 100s
```

A successful run then runs `make clean`. To keep the images and `output/`
afterwards, run it as `E2E_KEEP=1 make e2e`. A failed run leaves everything
in place; `make clean` tidies up after either.

### When a step fails, and the logs

A step that cannot run prints one line saying what to do. For example,
`make derive` without a case:

```text
Name a case: make derive CASE=beam-cantilever-tip-force (see make cases)
make: *** [derive] Error 1
```

The steps log at `critical`, so a failure is one plain line. To see a step's
structured JSON log, raise the level for one command (`.env.example` lists
the setting; a level that does not exist is refused in one line that names
the valid ones):

```bash
LOG_LEVEL=info make cases
```

The JSON lines are written to standard output, between the step's own lines,
and carry a timestamp; leave `LOG_LEVEL` unset to get the plain text back.

## How the code is laid out

```text
src/app/
├── theory/      the three theories: equations (1) to (13) as SymPy objects
├── solve/       the hand route: integrate, one equation per boundary condition, solve
├── cases/       the ten load cases, their supports and loads, the reactions
├── render/      the text and LaTeX printers and the tidy display step
├── reference/   the steel section and the loads in SI units
├── checks/      residual, handbook, statics, limit, solve_bvp, SymPy Beam
├── compare/     the two beam theories over the slenderness
├── figures/     the README's figures, drawn from the answer key
├── key/         the generator of the answer key
├── lib/         the one small utility both key/ and figures/ need
├── commands/    one module per `app` command, which the Make targets run
├── symbols.py   every symbol of the notation table, with its assumptions
└── __main__.py  the `app` entrypoint, beside settings, errors and logging
src/answer_key/  the generated answer key, standard library only
```

The modules of the lecture open with the step they implement, and every line
that implements a formula quotes it in the notation above. Start with
`theory/` (short, and the equations of steps 1, 2 and 4 in code), then
`solve/`. Each `*_test.py` sits next to the module it tests.

## Clean up

```bash
make clean
```

This stops the lab, removes its containers, empties `output/`, and removes
both images the lab built: the one `make up` builds and the one `make test`
and `make e2e` build for the quality gate. The next `make up` builds the image
again.

The container runs as root, so on a Linux machine running Docker natively
the figures and the answer key in `output/` belong to root, and your own user
cannot delete them. `make clean` therefore empties `output/` from inside the
container first, while the image still exists, and only then removes the
images. If files are left that it cannot remove (for example after the
images were deleted by hand), it says so in one line with the `sudo` command
that removes them; run `make clean` again afterwards. Docker Desktop on macOS writes the files as your own
user, so there this never comes up.
