# Computational mechanics from zero, part 2: finite elements on a bar

In this lab I solve four bars with the finite element method, and build the
method once, completely, from nothing: the weak form, the energy behind it,
Galerkin's idea, linear and quadratic elements, Gauss quadrature, assembly,
supports and reactions, and a hand-written Cholesky solver. SymPy does
every derivation and prints it step by step; the numerical code is written
separately, by hand, as plain loops, and tests tie the two sides together.
Every answer is then measured against exact solutions, so the convergence
rates, the exact nodal values and the energy bound that the theory
predicts are measured here, not quoted.

This is part 2 of the series "Computational mechanics from zero". Part 1,
"bars and beams solved exactly"
([lab-bar-beam-exact-solutions](../lab-bar-beam-exact-solutions/README.md)),
solved the same bars exactly; its answer key is what this lab measures
against. If you remember what a derivative, an integral and a matrix are,
you can follow every line.

> Companion post: [Computational mechanics from zero, part 2: finite elements on a bar](https://techwithugur.dev/posts/bar-finite-elements/)

## Prerequisites

- Docker with Compose v2 (tested with Docker 28.3.2 and Compose v2.39.1).
- GNU Make (tested with 3.81, the version macOS ships).
- A few minutes for the first build, which downloads the Python image and
  the libraries.

Nothing else: Python, SymPy, NumPy, matplotlib and the quality tools all
live in the container image. The lab needs no network at run time, no
accounts and no secrets.

## Run it

The short path builds the image, takes the tour of every case, and then
runs every step and verifies it:

```bash
make up
make e2e
make clean
```

The rest of this README is the long path: the same steps one at a time, with
the mathematics next to each. These are the steps, in the order `make help`
lists them:

| Command | What it does |
| --- | --- |
| `make up` | Build the lab image and take the tour |
| `make derive` | Print one derivation: `make derive [TOPIC=<name>] [FORMAT=latex]` |
| `make solve` | Solve one case: `make solve CASE=<name> [ELEMENTS=<n>] [ORDER=<1\|2>]` |
| `make converge` | Measure how the error falls as the mesh is refined |
| `make check` | Run every check |
| `make figures` | Draw the lecture's figures |
| `make e2e` | Run every step from a clean build and verify it (several minutes) |
| `make test` | Run the quality gate |
| `make clean` | Stop the lab; delete its output and both lab images |

Without a name, `make derive` lists the 14 topics and `make solve` the four
cases. `make solve` defaults to 4 linear elements; `ELEMENTS` takes 1 to
1024, `ORDER` 1 (linear) or 2 (quadratic).

## The lecture

Every step is a Make target that runs in a container. Make prints the
`docker compose` command before it runs it. Every output below is pasted from
one session on my machine, run in the order of this README after a
`make clean`; long outputs are shortened, and every cut is marked with `...`
and said in the text. The lab uses no clock and no randomness, so you will
see the same text.

The symbols follow the series' notation table, extended here without
changing a row, at the top of [MATHS.md](MATHS.md#notation), with every
element matrix and more worked numbers. Part 1 numbered its equations (1)
to (13); this lab's are (14) to (32), and the code quotes them.

### Before step 1: build the lab and take the tour

```bash
make up
```

`make up` builds the one image every step runs in and solves every case on 4
linear and on 2 quadratic elements (5 nodes each), with the nodal values
against part 1's exact ones, the reactions, and the check lines of step 15.
What you should see for the hanging bar with linear elements (Docker's build
output, the other three cases, the quadratic run and all but one check line
cut):

```text
docker compose --profile steps run --rm lab app tour
...
Bar, own weight
---------------
4 linear elements:
displacements u_h at the nodes, against the key [mm]:
  node  x [m]        u_h        key  u_h - key
     1      0          0          0          0
     2   0.25  80.22e-06  80.22e-06  108.4e-21
     3    0.5  137.5e-06  137.5e-06  189.7e-21
     4   0.75  171.9e-06  171.9e-06  216.8e-21
     5      1  183.4e-06  183.4e-06  243.9e-21

reactions, against the key [kN]:
        found      key
  R0  385e-03  385e-03

checks:
...
  energy: bar-own-weight, p=1, 4 elements: largest (U_h - U) / U = -1.6e-02 (limit 1e-11)
...
```

The nodal values agree with the exact ones, the differences are rounding,
$10^{-21}$ mm; yet the energy line says the finite element solution stores
1.6 per cent less strain energy than the exact one. Exact at the nodes and
wrong in between: steps 12 and 13 explain both halves.

### Step 1: where part 1 stopped

Part 1 derived the bar from three facts about a slice of length
$\mathrm{d}x$: equilibrium $N' + q = 0$ (1), the strain $\varepsilon = u'$
(2), Hooke's law $\sigma = E\varepsilon$ (3), and with them the normal
force $N = EAu'$ (4). Together:

```math
(EAu')' + q = 0 \quad \text{for } 0 \lt x \lt L, \qquad u(0) = 0, \qquad N(L) = P
```

This is the *strong form*: the equation must hold at every point of the bar.
The sign conventions are part 1's ($x$ from the left end, $u$ and $q$
positive along $+x$, $N$ positive in tension).

The lab solves part 1's four bars, with part 1's steel rectangle: $E = 210$
GPa, $b = 0.05$ m, $h = 0.1$ m, $L = 1$ m, so $EA = 1.05 \cdot 10^9$ N;
$P = 10$ kN, $q_0 = 10$ kN/m, the own weight $q = \rho g A = 385.04$ N/m,
and the taper $\alpha = 0.5$ with $EA_0 = EA$:

| Case | Supports | $EA(x)$ | $q(x)$ | End force |
| --- | --- | --- | --- | --- |
| `bar-tip-force` | fixed, free | $EA$ | 0 | $P$ |
| `bar-own-weight` | fixed, free | $EA$ | $q$ | 0 |
| `bar-fixed-fixed-ramp` | fixed, fixed | $EA$ | $q_0 x/L$ | none |
| `bar-taper-tip-force` | fixed, free | $EA_0(1 - \alpha x/L)$ | 0 | $P$ |

A case gives $EA(x)$ and $q(x)$ as lists of polynomial coefficients
(`src/app/cases.py`). Part 1 found $u$ by integrating twice. That works for
a bar and for very little else: a plate with a hole or a bracket in three
dimensions has no formula to integrate. The finite element method looks for
the best function among simple ones instead, and "best" needs a weaker
question than the strong form asks.

### Step 2: the weak form

**The idea.** Multiply the equation by a *test function* $v$, a virtual
displacement, integrate over the bar, and ask only that the result vanish
for every $v$. Nothing is lost (a residual that is not zero somewhere would
be caught by a $v$ concentrated there), but the question can now be asked
of functions that have no second derivative. The test functions are the
*admissible* ones, $\mathcal{U}$: zero where $u$ is prescribed, so
$v(0) = 0$, and also $v(L) = 0$ for the bar fixed at both ends.
`make derive TOPIC=weak-form` multiplies, integrates, and lets SymPy
integrate by parts and evaluate the boundary term (steps 1 to 4, from the
strong form to the integration by parts, and step 6, which collects the
terms, cut):

```bash
make derive TOPIC=weak-form
```

```text
docker compose --profile steps run --rm lab app derive weak-form 
From the strong form to the weak form
=====================================
...

5. The boundary term
  u(0) = 0 is essential: it is imposed on u, so the admissible v have v(0) = 0 and the term at x = 0 vanishes. N(L) = P is natural: it is never imposed on u, it enters through the boundary term as P v(L).
  -N(0)⋅v(0) + N(L)⋅v(L) = P⋅v(L)

...

7. The weak form
  With N = EA u' this is a(u, v) = F(v) for all v with v(0) = 0.
  L                                                     
  ⌠                                       L             
  ⎮       d        d                      ⌠             
  ⎮ EA(x)⋅──(u(x))⋅──(v(x)) dx = P⋅v(L) + ⎮ q(x)⋅v(x) dx
  ⎮       dx       dx                     ⌡             
  ⌡                                       0             
  0                                                     
```

The boundary term separates part 1's two kinds of boundary condition.
$u(0) = 0$ is *essential*: it is imposed on the functions themselves, so
$v(0) = 0$ and the term at $x = 0$ disappears. $N(L) = P$ is *natural*: it
is never imposed, it enters as the work $Pv(L)$ and the solution satisfies
it on its own. The last line is the weak form, in two abbreviations:

```math
a(u, v) = F(v) \quad \text{for every } v \in \mathcal{U} \qquad (14)
```

```math
a(u, v) = \int_0^L EA u'v' \mathrm{d}x, \qquad F(v) = \int_0^L qv \mathrm{d}x + Pv(L) \qquad (15)
```

$a(\cdot,\cdot)$ is the internal and $F(\cdot)$ the external virtual
work. $a$ is *bilinear* (linear in each argument) and *symmetric*; $F$ is
linear. Only first derivatives appear, which is what lets the method use
functions made of straight pieces. The figure shows a trial function that
is not the solution (with $EA = q = 1$): its residual
$r = (EAu_h')' + q$ is not zero, and neither is the integral of $rv$ for
the $v$ shown.

![Three panels joined by a times sign and an equals sign. Left: the residual r = (EA u_h')' + q of a trial function, a straight line falling from positive to negative along the bar. Middle: a test function v, zero at x = 0 and rising to its largest value at x = L. Right: their product r v, a small positive area near x = 0 and a large negative area, shaded, towards x = L; the integral of r v over the bar is -0.300, not zero for this u_h, while the weak form asks for zero for every v](images/weak-form.svg)

### Step 3: three views of one equation

**Virtual work.** Read as mechanics, (14) says: for every virtual
displacement the supports allow, the internal virtual work equals the
external. That is the principle of virtual work, for a bar.

**Minimum potential energy.** The total potential energy of a displacement
field $v$ is the strain energy minus the work of the loads:

```math
\Pi(v) = \tfrac12 a(v, v) - F(v) \qquad (16)
```

**Claim.** The $u$ that solves (14) gives $\Pi$ its smallest value over
$\mathcal{U}$, and no other function does. **Proof.** Take any admissible
$u + \eta$. Because $a$ is bilinear and symmetric, the cross term appears
twice and the $\tfrac12$ cancels it:

```math
\Pi(u + \eta) = \Pi(u) + \bigl[a(u, \eta) - F(\eta)\bigr] + \tfrac12 a(\eta, \eta)
```

The bracket is zero by (14) with $v = \eta$. What is left,
$\tfrac12 a(\eta, \eta) = \tfrac12\int_0^L EA\eta'^2 \mathrm{d}x$, is
positive unless $\eta' = 0$ everywhere; then $\eta$ is constant, and
$\eta(0) = 0$ makes it zero. So $\Pi(u + \eta) \gt \Pi(u)$ for every
$\eta \ne 0$. $\square$

`make derive TOPIC=potential-energy` does the expansion in SymPy. **The
third view** is the strong form of step 1. For a smooth solution all three
agree; the weak form and the energy are the ones that survive when $u$ is
built from pieces.

### Step 4: Galerkin's idea

**The idea.** $\mathcal{U}$ holds infinitely many functions. Choose a finite
set of simple ones, the *shape functions* $\psi_j$, and look for the best
combination of them. The finite element subspace $`\mathcal{U}_h`$ is
everything they can make; ask the weak form to hold for every $v$ in it,
which means for each $\psi_i$:

```math
u_h = \sum_j \psi_j d_j, \qquad \sum_j a(\psi_j, \psi_i) d_j = F(\psi_i) \quad\Rightarrow\quad \mathbf{K}\mathbf{d} = \mathbf{f}, \qquad K_{ij} = a(\psi_j, \psi_i), \qquad f_i = F(\psi_i) \qquad (17)
```

The same functions serve as trial functions and as test functions, and the
differential equation has become a system of linear equations for the
numbers $d_j$, which with hat functions (next step) are the nodal
displacements. $\mathbf{K}$ is the global stiffness matrix, $\mathbf{f}$
the load vector.

### Step 5: the reference element and shape functions

**The mesh.** The bar is cut into $n_e$ elements of length $\ell_e$, with
nodes at their ends (and, for quadratic elements, in their middles). The
lab's meshes are uniform, but the code accepts any increasing list of
nodes, and one test solves a non-uniform mesh. The global function
$\psi_i$ is 1 at node $i$, 0 at every other node and straight in between:
a hat, non-zero only on the elements that touch node $i$, which is why most
entries of $\mathbf{K}$ are zero.

![Left: the five hat functions psi_1 to psi_5 on a bar of 4 elements, each a triangle of height 1 over its own node, falling to zero at the neighbouring nodes; psi_1 and psi_5 are half triangles at the ends. Right: the three quadratic shape functions on the reference element from xi = -1 to 1: psi_1 is 1 at -1 and dips slightly below zero, psi_2 is a parabola with 1 at xi = 0, psi_3 is 1 at xi = 1](images/shape-functions.svg)

**The reference element.** Every element is computed on $-1 \le \xi \le 1$
and mapped onto its place in the bar with the same shape functions as the
displacement (an *isoparametric* element); the Jacobian is a constant:

```math
x(\xi) = \sum_a \psi_a(\xi) x_a, \qquad \frac{\mathrm{d}x}{\mathrm{d}\xi} = \frac{\ell_e}{2} \qquad (18)
```

![The reference element, a segment from local node 1 to local node 2 with xi = 0 marked in its middle, above an element of the bar from x_1 = 0.3 (global node 2) to x_2 = 1.0 (global node 3); dashed lines join the ends and the middle of the two segments; the map is x(xi) = sum of psi_a(xi) x_a with dx/dxi = l_e / 2, and the element length l_e is dimensioned below](images/reference-element.svg)

The element $x_1 = 0.3$, $\ell_e = 0.7$ is the one the tests use: a routine
that silently assumes $x_1 = 0$ fails on it. **The shape functions.**
Local shape function $\psi_a$ is 1 at its own node and 0 at the others,
$\psi_a(\xi_b) = \delta_{ab}$, with nodes at $\xi = -1, 1$ (linear) or
$\xi = -1, 0, 1$ (quadratic: left, middle, right):

```math
\psi_1 = \frac{1 - \xi}{2}, \qquad \psi_2 = \frac{1 + \xi}{2} \qquad (19)
```

```math
\psi_1 = \frac{\xi(\xi - 1)}{2}, \qquad \psi_2 = 1 - \xi^2, \qquad \psi_3 = \frac{\xi(\xi + 1)}{2} \qquad (20)
```

`make derive TOPIC=shape-quadratic` finds (20) from the nine interpolation
conditions. The functions add up to 1 at every $\xi$ (a *partition of
unity*), so a rigid shift is reproduced exactly; step 10 needs that.

### Step 6: element matrices

**The idea.** $\psi_i$ and $\psi_j$ are both non-zero only on the elements
they share, so compute each element's share of (17), the *element stiffness
matrix* $`\mathbf{k}_e`$ and *load vector* $`\mathbf{f}_e`$, on the reference
element, and add the shares up later (step 8). With
$\mathrm{d}\psi/\mathrm{d}x = (2/\ell_e)\mathrm{d}\psi/\mathrm{d}\xi$ and
$\mathrm{d}x = (\ell_e/2)\mathrm{d}\xi$:

```math
k_{e,ab} = \int_{-1}^{1} EA \frac{\mathrm{d}\psi_a}{\mathrm{d}\xi}\frac{\mathrm{d}\psi_b}{\mathrm{d}\xi}\frac{2}{\ell_e}\mathrm{d}\xi \qquad (21)
```

```math
f_{e,a} = \int_{-1}^{1} q \psi_a \frac{\ell_e}{2}\mathrm{d}\xi \qquad (22)
```

For the linear element with constant $EA$, both slopes are $\pm\tfrac12$ and
(21) gives the familiar spring matrix, $EA/\ell_e$ times $[1, -1; -1, 1]$; a
constant load splits half and half,
$`\mathbf{f}_e = \tfrac12 q\ell_e[1, 1]`$. The quadratic element, as SymPy
derives it (the slopes and the integrand matrix, steps 1 and 2, cut):

```bash
make derive TOPIC=stiffness-quadratic
```

```text
docker compose --profile steps run --rm lab app derive stiffness-quadratic 
Stiffness matrix of the quadratic element, constant EA
======================================================
...

3. Integrate over -1 ≤ ξ ≤ 1: kₑ
  EA is constant, so it leaves the integral.
  ⎡ 7⋅EA   -8⋅EA     EA  ⎤
  ⎢ ────   ──────   ──── ⎥
  ⎢ 3⋅ℓₑ    3⋅ℓₑ    3⋅ℓₑ ⎥
  ⎢                      ⎥
  ⎢-8⋅EA   16⋅EA   -8⋅EA ⎥
  ⎢──────  ─────   ──────⎥
  ⎢ 3⋅ℓₑ   3⋅ℓₑ     3⋅ℓₑ ⎥
  ⎢                      ⎥
  ⎢  EA    -8⋅EA    7⋅EA ⎥
  ⎢ ────   ──────   ──── ⎥
  ⎣ 3⋅ℓₑ    3⋅ℓₑ    3⋅ℓₑ ⎦
```

Every row adds up to zero: a rigid shift stores no energy. For **the
tapered bar** the linear element's slopes are constants, so only $EA$ is
integrated, and $`\mathbf{k}_e`$ is the matrix for constant $EA$ with $EA$
replaced by its element mean, its midpoint value
(`make derive TOPIC=stiffness-taper`). Every element matrix and load vector
is in [MATHS.md](MATHS.md#element-matrices-and-load-vectors). The numerical
side does not use these formulas: `src/app/numeric/element.py` evaluates
(21) and (22) by Gauss quadrature, and the tests compare its matrices with
the derived ones to $10^{-12}$ relative.

### Step 7: Gauss quadrature

**The idea.** An integral over $[-1, 1]$ is replaced by a weighted sum of
the integrand at $n$ chosen points $\xi_k$ with weights $\omega_k$:

```math
\int_{-1}^{1} g \mathrm{d}\xi \approx \sum_{k=1}^{n} \omega_k g(\xi_k) \qquad (23)
```

$n$ points and $n$ weights are $2n$ unknowns, enough to make the sum exact
for $1, \xi, \dots, \xi^{2n-1}$: an $n$-point Gauss rule integrates every
polynomial up to degree $2n - 1$ exactly. `make derive TOPIC=gauss-2`
finds the 2-point rule (the four exactness equations, the symmetric ansatz
$\xi_1 = -s$,
$\xi_2 = s$, $\omega_2 = \omega_1$, the two equations that remain, and the
last step, the first monomial missed, cut):

```bash
make derive TOPIC=gauss-2
```

```text
docker compose --profile steps run --rm lab app derive gauss-2 
The 2-point Gauss rule
======================
...

4. Points and weights
       -√3 
  ξ₁ = ────
        3  
       √3
  ξ₂ = ──
       3 
  ω₁ = 1
  ω₂ = 1
```

The cut last step shows the rule's limit: for $\xi^4$ it gives $2/9$ where
the integral is $2/5$.

![Three bar charts of the Gauss rules on -1 to 1, the bar position the point and its height the weight. n = 1, exact to degree 1: one bar of height 2 at 0. n = 2, exact to degree 3: two bars of height 1 at -0.577 and 0.577. n = 3, exact to degree 5: bars of height 0.556 at -0.775 and 0.775 and of height 0.889 at 0](images/gauss-rules.svg)

**Which rule.** The element routine picks the smallest rule exact for both
integrands: (21) has degree $\deg EA + 2(p - 1)$, (22) has $\deg q + p$,
and $n = \lceil(\deg + 1)/2\rceil$, at least 1 and at most 3 (more is
refused):

| Case | $p$ | Stiffness degree | Load degree | Gauss points |
| --- | --- | --- | --- | --- |
| `bar-tip-force` | 1 | 0 | 1 | 1 |
| | 2 | 2 | 2 | 2 |
| `bar-own-weight` | 1 | 0 | 1 | 1 |
| | 2 | 2 | 2 | 2 |
| `bar-fixed-fixed-ramp` | 1 | 0 | 2 | 2 |
| | 2 | 2 | 3 | 2 |
| `bar-taper-tip-force` | 1 | 1 | 1 | 1 |
| | 2 | 3 | 2 | 2 |

(A zero load counts as degree 0.) Every element integral is therefore
exact, and the errors of step 14 are the method's own, not the
quadrature's.

### Step 8: assembly

**The idea.** The mesh's connectivity table says which global nodes an
element's local nodes are. As a matrix, the *gather matrix* $`\mathbf{Z}_e`$
picks the element's nodal values out of the global vector, and adding every
element's share is

```math
\mathbf{K} = \sum_e \mathbf{Z}_e^{\mathsf T}\mathbf{k}_e\mathbf{Z}_e, \qquad \mathbf{f} = \sum_e \mathbf{Z}_e^{\mathsf T}\mathbf{f}_e \qquad (24)
```

No program multiplies by $`\mathbf{Z}_e`$, all zeros and ones: the loop in
`src/app/numeric/assembly.py` adds $k_{e,ab}$ to the entry of the two global
node numbers. The end force $P$ is added to the last node's entry.

![Two element stiffness matrices with entries 1, -1, -1, 1: k_1 for nodes 1 and 2, shaded blue, and k_2 for nodes 2 and 3, shaded orange, each with an arrow into a 3 by 3 global matrix K = sum of Z_e^T k_e Z_e. The blue block fills rows and columns 1 and 2, the orange block rows and columns 2 and 3, and the shared diagonal entry (2, 2), shaded purple, is 1 + 1 = 2; the corners (1, 3) and (3, 1) are 0](images/assembly.svg)

**Worked example: the hanging bar on two elements.** $\ell_e = 0.5$ m, so
$EA/\ell_e = 1.05 \cdot 10^9/0.5$ N/m $= 2100$ kN/mm times the figure's
pattern, and the blocks overlap at node 2: $2100 + 2100 = 4200$. Each
element puts $\tfrac12 q\ell_e = \tfrac12 \cdot 385.04 \cdot 0.5$ N
$= 96.26$ N on each of its nodes, so $\mathbf{f} = [96.26, 192.52, 96.26]$
N. `make solve` prints the same matrices (the second $`\mathbf{k}_e`$, equal
to the first, cut):

```bash
make solve CASE=bar-own-weight ELEMENTS=2
```

```text
docker compose --profile steps run --rm lab app solve bar-own-weight --elements 2 
bar-own-weight: Bar, own weight
-------------------------------
  mesh      2 linear elements, 3 nodes
  rule      1-point Gauss rule per element
  unknowns  2

k_e of element 1 [kN/mm]:
     2.1e+03    -2.1e+03
    -2.1e+03     2.1e+03
...
K [kN/mm]:
     2.1e+03    -2.1e+03           0
    -2.1e+03     4.2e+03    -2.1e+03
           0    -2.1e+03     2.1e+03
C [sqrt(kN/mm)]:
   64.81e+00           0
   -32.4e+00    32.4e+00

displacements u_h at the nodes, against the key [mm]:
  node  x [m]        u_h        key   u_h - key
     1      0          0          0           0
     2    0.5  137.5e-06  137.5e-06  -27.11e-21
     3      1  183.4e-06  183.4e-06  -27.11e-21

normal force N_h at each element midpoint, against the key [kN]:
  element  x [m]        N_h        key   N_h - key
        1   0.25  288.8e-03  288.8e-03  -55.51e-18
        2   0.75  96.26e-03  96.26e-03  -13.88e-18

reactions, against the key [kN]:
        found      key
  R0  385e-03  385e-03
```

The next three steps explain the rest; [MATHS.md](MATHS.md#worked-numbers)
works the solve through by hand.

### Step 9: supports and reactions

**The idea.** At a support the displacement is known ($d = 0$) and the
force is not. So the nodes are split into *free* and *fixed* ones; the free
rows and columns form a smaller system for the free displacements (the
fixed columns drop out, multiplied by zero). The fixed rows are kept: once
$\mathbf{d}$ is known, each says what force the support puts on its node,

```math
\mathbf{r} = \mathbf{K}_{\mathrm{r}}\mathbf{d} - \mathbf{f}_{\mathrm{r}} \qquad (25)
```

with $`\mathbf{K}_{\mathrm{r}}`$, $`\mathbf{f}_{\mathrm{r}}`$ the fixed rows and
$\mathbf{r}$ the force on the node along $+x$. Part 1 counts a reaction
positive against the positive load direction, so the lab reports
$R = -r$: $R_0 = N(0)$ and $R_L = -N(L)$. In the hanging bar, fixed row 1
is $[2100, -2100, 0]$, so with the printed $d_2 = 137.5 \cdot 10^{-6}$ mm,
$R_0 = 0.09626 + 2100 \cdot 137.5 \cdot 10^{-6}$ kN $= 0.385$ kN, the whole
weight. **No unknowns.** The ramp on one linear element has both nodes
fixed: $u_h = 0$, and the reactions come from the loads alone, still
$q_0 L/6$ and $q_0 L/3$, because that is what the ramp's element load
vector puts on the two nodes. Every step of the lab accepts the empty
system.

### Step 10: why K is symmetric positive definite

**Claim.** With the supports applied, $\mathbf{K}$ is symmetric and positive
definite: $\mathbf{v}^{\mathsf T}\mathbf{K}\mathbf{v} \gt 0$ for every
$\mathbf{v} \ne \mathbf{0}$. Without supports it is singular. **Proof.**
Symmetry: $K_{ij} = a(\psi_j, \psi_i) = a(\psi_i, \psi_j) = K_{ji}$. For any
vector $\mathbf{v}$, let $v_h = \sum_j \psi_j v_j$ be the function it
describes. By bilinearity,

```math
\mathbf{v}^{\mathsf T}\mathbf{K}\mathbf{v} = \sum_{i,j} v_i a(\psi_j, \psi_i) v_j = a(v_h, v_h) = \int_0^L EA v_h'^2 \mathrm{d}x \ge 0
```

and the integral is zero only if $v_h' = 0$, so only if $v_h$ is a constant.
With the supports applied, $\mathbf{v}$ holds the free entries only; put 0
at the fixed nodes. Then $v_h = 0$ at a support, so the constant is zero,
and since the nodal values of $v_h$ are the entries of $\mathbf{v}$,
$\mathbf{v} = \mathbf{0}$. Without a support, $\mathbf{v} = \mathbf{1}$
(every entry 1) describes $v_h = 1$ by the partition of unity, a rigid
shift; then $\mathbf{K}\mathbf{1} = \mathbf{0}$ and $\mathbf{K}$ is
singular. $\square$

A bar that nothing holds can float away, and the matrix knows it.
`make check` tests both halves (step 15).

### Step 11: Cholesky

**The idea.** A symmetric positive definite matrix can be written as
$\mathbf{K} = \mathbf{C}\mathbf{C}^{\mathsf T}$ with $\mathbf{C}$ lower
triangular. Compare the entries of both sides column by column,
$j = 1, \dots, n$, and each entry of $\mathbf{C}$ follows from the ones
before it:

```math
C_{jj} = \sqrt{K_{jj} - \sum_{m \lt j} C_{jm}^2}, \qquad C_{ij} = \frac{K_{ij} - \sum_{m \lt j} C_{im}C_{jm}}{C_{jj}} \quad (i \gt j) \qquad (26)
```

Then $\mathbf{K}\mathbf{d} = \mathbf{f}$ is two triangular systems, each
solved by one sweep:

```math
\mathbf{C}\mathbf{y} = \mathbf{f} \ \text{(forward, top row first)}, \qquad \mathbf{C}^{\mathsf T}\mathbf{d} = \mathbf{y} \ \text{(backward, bottom row first)} \qquad (27)
```

The number under the square root, the *pivot*, is $K_{jj}$ minus what the
earlier columns already account for. For a positive definite matrix it is
always positive: it is the determinant of the upper left $j \times j$
block of $\mathbf{K}$ over that of the $(j-1) \times (j-1)$ block. The
factorisation costs about $n^3/3$ operations, half of Gaussian elimination.
**The pivot floor.** In floating point a singular matrix need not give a
pivot of exactly zero: it can give a rounding-size number of either sign,
which a test for a pivot $\le 0$ would let through. So
`src/app/numeric/cholesky.py` refuses any pivot at or below
$10^{-12} K_{jj}$, a floor relative to the entry it started from, and names
the column.

**Worked example: three unknowns.** The bar fixed at both ends on two
quadratic elements has 5 nodes, 2 of them fixed (both element matrices
cut):

```bash
make solve CASE=bar-fixed-fixed-ramp ELEMENTS=2 ORDER=2
```

```text
docker compose --profile steps run --rm lab app solve bar-fixed-fixed-ramp --elements 2 --order 2
bar-fixed-fixed-ramp: Bar fixed at both ends, ramp load
-------------------------------------------------------
  mesh      2 quadratic elements, 5 nodes
  rule      2-point Gauss rule per element
  unknowns  3

...
K [kN/mm]:
     4.9e+03    -5.6e+03     700e+00           0           0
    -5.6e+03    11.2e+03    -5.6e+03           0           0
     700e+00    -5.6e+03     9.8e+03    -5.6e+03     700e+00
           0           0    -5.6e+03    11.2e+03    -5.6e+03
           0           0     700e+00    -5.6e+03     4.9e+03
C [sqrt(kN/mm)]:
   105.8e+00           0           0
  -52.92e+00   83.67e+00           0
           0  -66.93e+00   81.98e+00

displacements u_h at the nodes, against the key [mm]:
  node  x [m]        u_h        key   u_h - key
     1      0          0          0           0
     2   0.25    372e-06    372e-06  -216.8e-21
     3    0.5  595.2e-06  595.2e-06  -433.7e-21
     4   0.75  520.8e-06  520.8e-06  -433.7e-21
     5      1          0          0           0

normal force N_h at each element midpoint, against the key [kN]:
  element  x [m]        N_h         key   N_h - key
        1   0.25   1.25e+00   1.354e+00  -104.2e-03
        2   0.75  -1.25e+00  -1.146e+00  -104.2e-03

reactions, against the key [kN]:
          found        key
  R0  1.667e+00  1.667e+00
  RL  3.333e+00  3.333e+00
```

The quadratic $`\mathbf{k}_e`$ of step 6 is $2100/3$ times
$[7, -8, 1; \dots]$: $4900$, $-5600$, $700$, $11200$. The free block is rows
and columns 2 to 4, and (26) gives, column by column:

```math
C_{11} = \sqrt{11200} = 105.83, \qquad C_{21} = \frac{-5600}{105.83} = -52.915, \qquad C_{31} = \frac{0}{105.83} = 0
```

```math
C_{22} = \sqrt{9800 - 52.915^2} = \sqrt{9800 - 2800} = \sqrt{7000} = 83.666, \qquad C_{32} = \frac{-5600 - 0}{83.666} = -66.933
```

```math
C_{33} = \sqrt{11200 - 0^2 - 66.933^2} = \sqrt{11200 - 4480} = \sqrt{6720} = 81.976
```

which is the printed $\mathbf{C}$. The pivots over their diagonal entries
are $1$, $7000/9800 = 0.714$ and $6720/11200 = 0.6$; the tour's cut part
prints `smallest pivot / K_jj ... = 6.0e-01` for this mesh. With the ramp's
$\mathbf{f} = [0.8333, 0.8333, 2.5]$ kN at nodes 2 to 4
([MATHS.md](MATHS.md#worked-numbers)), the sweeps of (27) give
$\mathbf{y} = [0.0078743, 0.014940, 0.042696]$ and then

```math
d_3 = \frac{0.042696}{81.976} = 520.8 \cdot 10^{-6}, \qquad d_2 = \frac{0.014940 + 66.933 d_3}{83.666} = 595.2 \cdot 10^{-6}, \qquad d_1 = \frac{0.0078743 + 52.915 d_2}{105.83} = 372.0 \cdot 10^{-6}
```

in mm: the printed displacements at nodes 2, 3 and 4, and the exact ones.

$\mathbf{K}$ of a bar is banded, and a factorisation that used it would skip
almost all of those operations; this lab stores $\mathbf{K}$ in full (at
most 128 unknowns here) and leaves speed to a later part. The checks compare
$\mathbf{d}$ and $\mathbf{C}$ with NumPy's solvers, which only
`src/app/numeric/crosscheck.py` may use; a test enforces that.

### Step 12: the best approximation and the energy bound

Galerkin's $u_h$ is the best function in $`\mathcal{U}_h`$, measured in the
*energy norm* $\lVert v\rVert_a = \sqrt{a(v, v)}$, the square root of
twice the strain energy. **Galerkin orthogonality.** $u$ satisfies (14) for
every $v_h$ in $`\mathcal{U}_h`$, and so does $u_h$. Subtract:

```math
a(u - u_h, v_h) = 0 \quad \text{for every } v_h \in \mathcal{U}_h \qquad (28)
```

**Claim (best approximation).** For every $`w_h \in \mathcal{U}_h`$,
$\lVert u - u_h\rVert_a \le \lVert u - w_h\rVert_a$. **Proof.** Write
$u - w_h = (u - u_h) + (u_h - w_h)$; the second part is in
$`\mathcal{U}_h`$. Expand with bilinearity and use (28) on the cross term:

```math
\lVert u - w_h\rVert_a^2 = \lVert u - u_h\rVert_a^2 + 2a(u - u_h, u_h - w_h) + \lVert u_h - w_h\rVert_a^2 = \lVert u - u_h\rVert_a^2 + \lVert u_h - w_h\rVert_a^2
```

and the last term is not negative. $\square$

**The energy bound.** Take $w_h = 0$: then
$\lVert u\rVert_a^2 = \lVert u - u_h\rVert_a^2 + \lVert u_h\rVert_a^2$, so
$a(u_h, u_h) \le a(u, u)$. The strain energies are half of these. Putting
$v = u$ in (14) gives $a(u, u) = F(u)$ (Clapeyron's theorem), and
$a(u_h, u_h) = \mathbf{d}^{\mathsf T}\mathbf{K}\mathbf{d}$ by the same sum
as in step 10:

```math
U_h = \tfrac12\mathbf{d}^{\mathsf T}\mathbf{K}\mathbf{d} \le U = \tfrac12 F(u), \qquad U - U_h = \tfrac12\lVert u - u_h\rVert_a^2 \qquad (29)
```

The finite element bar is too stiff: it stores less energy than the real
one, short by half the squared energy error. That is the tour's
$-1.6 \cdot 10^{-2}$: the hanging bar's relative energy error on 4 linear
elements is $0.125$ (step 14), and $0.125^2 = 0.0156$. A mesh with each
element halved contains the coarse space, so $U_h$ never falls when the
element count doubles.

**Rates.** Best approximation reduces the error to how well
$`\mathcal{U}_h`$ can approximate $u$ at all, and interpolation theory
answers that (cited here, not proved): for elements of degree $p$ and length
$\ell$ (the same for every element, $\ell = \ell_e$), $u$ smooth,

```math
\lVert u - u_h\rVert_a \le c\ell^p, \qquad \lVert u - u_h\rVert_{L^2} \le c\ell^{p+1} \qquad (30)
```

with $\lVert v\rVert_{L^2} = \sqrt{\int v^2 \mathrm{d}x}$ and each $c$
independent of $\ell$: halving the elements should divide the errors by
$2^p$ and $2^{p+1}$.

### Step 13: exact nodes, and the force

**Claim.** If $EA$ is constant, $u_h(x_i) = u(x_i)$ at every node of a
linear mesh, however coarse, and at the element-end nodes of a quadratic
one. **Proof.** Let $\Gamma_i$ be the displacement of the bar under a unit
force at node $i$ alone. By the weak form, a unit force at $x_i$ does the
work $v(x_i)$, so $a(\Gamma_i, v) = v(x_i)$ for every $v \in \mathcal{U}$. Put
$v = u - u_h$, which is admissible, and use the symmetry of $a$:

```math
u(x_i) - u_h(x_i) = a(\Gamma_i, u - u_h) = a(u - u_h, \Gamma_i) = 0 \qquad (31)
```

The last step is (28), and it needs $\Gamma_i$ to be in $`\mathcal{U}_h`$.
With constant $EA$ it is: a unit force at $x_i$ makes $N$ constant on each
side of $x_i$ (1 to the left and 0 to the right for the bar fixed at one
end; $1 - x_i/L$ and $-x_i/L$ for the bar fixed at both ends), so
$\Gamma_i' = N/EA$ is constant on each side and $\Gamma_i$ is two straight
lines with a kink at $x_i$, zero at every support. A node at an element end
puts the kink where elements meet, and straight pieces are in both the
linear and the quadratic space. $\square$

For the taper $\Gamma_i' = 1/EA(x)$ integrates to a logarithm
(`make derive TOPIC=unit-force-response`) that no polynomial space
contains, and the nodes are not exact: the tour's cut part prints the tip
on 4 linear elements $36.71 \cdot 10^{-6}$ mm short. The middle node of a
quadratic element is not covered by the proof (its kink would fall inside
an element); for the bars with constant $EA$ it is exact anyway, for reasons in
[MATHS.md](MATHS.md#exact-middle-nodes). This is a 1D result: in two and
three dimensions a point force's response is in no finite element space.

**The force.** The normal force comes from the slope of $u_h$:

```math
N_h = EAu_h' \qquad (32)
```

For linear elements and constant $EA$, $u_h'$ is constant on each element
and, by the exact nodes, equal to $(u(x_2) - u(x_1))/\ell_e$, the mean of
$u'$. So $N_h$ is the element mean of the exact $N$, a staircase. When $N$
is linear (the hanging bar) that is its midpoint value: step 8's solve
printed $N_h$ equal to the key at both midpoints to $10^{-17}$ kN. When $N$
is curved (the ramp) the mean is met at one interior point that is not the
midpoint; with quadratic elements, step 11's $N_h$ is straight on each
element and misses the midpoint value by $q_0\ell_e^2/24L = 104.2$ N, the
printed $-104.2 \cdot 10^{-3}$ kN. For the taper $EA$ varies, so
$N_h = EA(x)u_h'$ is a sloped piece on each linear element, constant only
for constant $EA$; each element carries $P$ with its element-mean $EA$, so
the piece crosses $N = P$ at the midpoint. The figures show each case on 4
linear elements against part 1's exact solution:

![Bar, tip force, 4 linear elements: the displacement rises linearly to 0.00952 mm at the tip, and the finite element line with its five nodes lies on the exact one; the normal force is 10 kN along the whole bar, and the exact line lies under the finite element line, identical to it](images/bar-tip-force.svg)

![Bar, own weight, 4 linear elements: the exact displacement is a parabola rising to 0.000183 mm at the tip, and the finite element solution is a polygon through the five nodes, which sit on the parabola; the exact normal force falls linearly from 0.385 kN at the support to zero, and the finite element force is a staircase of four steps, each crossing the exact line at its element's midpoint](images/bar-own-weight.svg)

![Bar fixed at both ends, ramp load, 4 linear elements: the exact displacement is a cubic arch peaking at 0.000611 mm, and the finite element polygon passes through it at all five nodes but cuts below it in between, most visibly in the last element; the exact normal force falls from 1.67 kN of tension to 3.33 kN of compression along a curve, and the finite element force is a staircase of four steps, each crossing the curve once, away from the element midpoint](images/bar-fixed-fixed-ramp.svg)

![Tapered bar, tip force, 4 linear elements: the exact displacement curves upwards to 0.0132 mm at the tip and the finite element polygon lies just below it, its nodes slightly short of the exact curve; the exact normal force is 10 kN throughout, and the finite element force is four sloped pieces, each falling across the 10 kN line and crossing it at its element's midpoint](images/bar-taper-tip-force.svg)

### Step 14: convergence rates, measured

`make converge` solves every case with both element types on 1, 2, 4, 8,
16, 32 and 64 elements and measures three relative errors against the
answer key: the $L^2$ norm of $u - u_h$, the energy norm
$\sqrt{\int (N - N_h)^2/EA \mathrm{d}x}$, and the largest nodal error,
each integral by the lab's 3-point rule on quarters of each element. The
slope is $\log_2(e_{32}/e_{64})$, the measured exponent of $\ell$ in (30).
What you should see for the hanging bar with linear elements and the taper
with quadratic elements (the other six blocks cut):

```bash
make converge
```

```text
docker compose --profile steps run --rm lab app converge
Errors are relative: each is divided by the same norm of u (its L2 norm, its energy norm, or its largest value).
...
bar-own-weight, linear elements (p = 1)
---------------------------------------
  elements         L2     energy      nodal
         1  2.500e-01  5.000e-01  1.444e-16
         2  6.250e-02  2.500e-01  1.444e-16
         4  1.562e-02  1.250e-01  1.299e-15
         8  3.906e-03  6.250e-02  3.320e-15
        16  9.766e-04  3.125e-02  3.176e-15
        32  2.441e-04  1.562e-02  4.187e-15
        64  6.104e-05  7.812e-03  4.591e-14
slope of the L2 error, 32 → 64 elements: 2.000 (theory 2)
slope of the energy error, 32 → 64 elements: 1.000 (theory 1)
...
bar-taper-tip-force, quadratic elements (p = 2)
-----------------------------------------------
  elements         L2     energy      nodal
         1  1.000e-02  3.480e-02  1.211e-03
         2  1.554e-03  1.009e-02  1.443e-04
         4  2.101e-04  2.655e-03  1.378e-05
         8  2.687e-05  6.737e-04  1.083e-06
        16  3.379e-06  1.691e-04  7.619e-08
        32  4.230e-07  4.231e-05  5.057e-09
        64  5.289e-08  1.058e-05  3.261e-10
slope of the L2 error, 32 → 64 elements: 2.999 (theory 3)
slope of the energy error, 32 → 64 elements: 2.000 (theory 2)
```

The slopes sit on the theory, as they do for the cut ramp and linear taper.
The hanging bar's energy error is exactly $1/(2n_e)$
([MATHS.md](MATHS.md#worked-numbers)). The nodal column is rounding for the
bars with constant $EA$, as step 13 proved, and falls steadily for the taper. On
logarithmic axes a power law is a straight line, and the triangles show the
slopes of (30):

![Log-log plot of the relative L2 error against the element length from 1/64 to 1: own weight, ramp and taper with linear elements fall as straight parallel lines, and ramp and taper with quadratic elements, dashed, fall as steeper parallel lines, down to about 5e-8 for the taper at 1/64; slope triangles mark slope 2 for p = 1 and slope 3 for p = 2](images/convergence-l2.svg)

![Log-log plot of the relative energy error against the element length from 1/64 to 1: the three linear-element lines fall in parallel with slope 1, the two quadratic-element lines, dashed, with slope 2, down to about 1e-5 for the taper at 1/64; slope triangles mark slope 1 for p = 1 and slope 2 for p = 2](images/convergence-energy.svg)

The tip force (both element types) and the quadratic hanging bar are not
plotted: their $u$ is in $`\mathcal{U}_h`$, so $u_h = u$ and their errors are
rounding on every mesh.

### Step 15: the checks

`make check` holds every case, with both element types, on all seven meshes
against six checks; each line prints what it computed and its limit. Its
lines for the hanging bar with linear elements, three for the taper with
quadratic elements, and the last line (the rest cut):

```bash
make check
```

```text
docker compose --profile steps run --rm lab app check
...
solver: bar-own-weight, p=1, 1…64 elements: largest |K_ij - K_ji| = 0.0e+00 (limit 0)
solver: bar-own-weight, p=1, 1…64 elements: largest |K 1| / max|K| before supports = 0.0e+00 (limit 1e-11)
solver: bar-own-weight, p=1, 1…64 elements: smallest pivot / K_jj of the free block (C_jj^2 / K_jj) = 1.6e-02 (limit > 1e-12)
solver: bar-own-weight, p=1, 1…64 elements: largest |d - d_numpy| / max|d_numpy| = 1.7e-14 (limit 1e-11)
solver: bar-own-weight, p=1, 1…64 elements: largest |C - C_numpy| / max|C_numpy| = 1.8e-15 (limit 1e-11)
solver: bar-own-weight, p=1, 1…64 elements: largest |K d - f| / max|f| = 9.1e-13 (limit 1e-11)
solver: bar-own-weight, p=1, 2 elements: largest |K 1| / max|K| without supports = 0.0e+00 (limit 1e-11; factor refuses it, at column 3)
answer key: bar-own-weight, p=1, 1…64 elements: largest relative error of u_h at 11 points per element, on 64 elements = 6.1e-05 (limit < 1e-03, falling at every refinement unless <= 1e-11)
answer key: bar-own-weight, p=1, 1…64 elements: largest relative error of N_h at 11 points per element, on 64 elements = 7.8e-03 (limit < 5e-02, falling at every refinement unless <= 1e-11)
rates: bar-own-weight, p=1, 1…64 elements: slope of the L2 error, 32 → 64 elements = 2.000 (limit theory 2, ±0.05)
rates: bar-own-weight, p=1, 1…64 elements: slope of the energy error, 32 → 64 elements = 1.000 (limit theory 1, ±0.05)
exact nodes: bar-own-weight, p=1, 1…64 elements: largest |u - u_h| at the nodes / max|u| = 4.6e-14 (limit 1e-11)
energy: bar-own-weight, p=1, 1…64 elements: largest (U_h - U) / U = -6.1e-05 (limit 1e-11)
energy: bar-own-weight, p=1, 1…64 elements: smallest change of U_h when the element count doubles, over U = 1.8e-04 (limit > -1e-11)
reactions: bar-own-weight, p=1, 1…64 elements: largest |R0 - key| / |key| with key N(0) = 3.4e-14 (limit 1e-11)
...
rates: bar-taper-tip-force, p=2, 1…64 elements: slope of the L2 error, 32 → 64 elements = 2.999 (limit theory 3, ±0.05)
...
exact nodes: bar-taper-tip-force, p=2, 1…64 elements: smallest |u - u_h| at the nodes / max|u|, EA varies = 3.3e-10 (limit > 1e-10)
energy: bar-taper-tip-force, p=2, 1…64 elements: largest (U_h - U) / U = -1.1e-10 (limit 1e-11)
...
118 of 118 checks passed
```

**The limits** are all in `src/app/checks/model.py`. Every value that
should be exact to rounding is held to `1e-11`. In this run the largest such
value is $3.6 \cdot 10^{-12}$, the residual of the quadratic hanging bar,
measured against the tiny $\mathbf{f}$ of the own weight; outside the solver
lines the largest is $5.0 \cdot 10^{-13}$. What each check tests, and what
it does not:

- **solver.** $\mathbf{K}$ symmetric exactly (limit 0),
  $\mathbf{K}\mathbf{1}$ zero before the supports, and $\mathbf{d}$,
  $\mathbf{C}$ and the residual against NumPy and the equations. The pivot
  line records a margin and cannot fail on a run: below the floor of
  $10^{-12}$ the factorisation itself refuses. With linear elements on a
  uniform bar fixed at one end it is $1/n_e$, $1/64 = 0.016$ here
  ([MATHS.md](MATHS.md#the-pivot-margin)). Once per case, the unsupported
  2-element bar must have $\mathbf{K}\mathbf{1} = \mathbf{0}$ and be
  refused; the line names the column.
- **answer key.** The largest error of $u_h$ and $N_h$ at 11 points per
  element must fall at every refinement (or stay at rounding) and end below
  $10^{-3}$ on 64 elements; for $N_h$ of linear elements, a staircase,
  below $5 \cdot 10^{-2}$, about twice the ramp's $2.3 \cdot 10^{-2}$.
- **rates.** The slopes within 0.05 of $p + 1$ and $p$; where $u$ is in
  $`\mathcal{U}_h`$, both errors at rounding on every mesh instead.
- **exact nodes.** Rounding for constant $EA$. The taper must *not* be
  exact: its smallest nodal error must stay above $10^{-10}$ (measured
  $3.3 \cdot 10^{-10}$, 64 quadratic elements), so "small" is not mistaken
  for "exact".
- **energy.** $U_h \le U$, and $U_h$ does not fall when the element count
  doubles. Alone it cannot catch a $U_h$ that is too low, since a solution
  far too stiff passes both lines; the answer key and rates checks catch
  that.
- **reactions.** Against part 1's on every mesh: exact for constant $EA$ by
  the exact nodes, and for the taper because the whole of $P$ goes to the
  one support.

Every check module has a test that feeds it a wrong input (a flipped sign
in an element matrix, a shifted load, a perturbed solution, a wrong
reaction) and asserts that it fails. `make check` exits non-zero if any
line fails.

### The two sides and the answer key

The derivation side, `src/app/derive/`, works in SymPy with exact fractions
and records each step as data, printed as text or, with `FORMAT=latex`, as
`$$` blocks. The numerical side, `src/app/numeric/`, is plain loops over
NumPy arrays used as storage. Neither imports the other (a test enforces
it), so when the tests find them in agreement, it is two independent
computations agreeing.

The answer key in [src/answer_key/](src/answer_key/__init__.py) is part 1's
package copied byte for byte, beams included, because its registry imports
every module. Its headers say "Generated by `make key`" because part 1
generated them; this lab has no `make key`. `make e2e` compares the copy
with part 1's when `../lab-bar-beam-exact-solutions` is present, and prints
"part 1 not present: skipped" otherwise.

### The figures

`make figures` draws the 11 figures into `output/`, the same, byte for byte,
on every run.

### Everything at once: make e2e

`make e2e` is the whole lecture, unattended: the quality gate (`make test`:
Ruff, its format check, mypy in strict mode, deptry and pytest), the tour,
all 14 derivations in text and LaTeX, every case solved with both element
types, every check, the convergence study, the figures compared byte for
byte with `images/`, and the answer key compared with part 1's. A
successful run ends with `make clean` (`E2E_KEEP=1 make e2e` keeps
everything); a failed run names the step and leaves everything in place.
On my machine it takes about 60 to 75 s once the images are built; the
first run adds the build.

### When a step fails, and the logs

A step that cannot run prints one plain line, with no traceback: a name
that does not exist (a case, a topic, a format, an order other than 1 or 2,
an element count outside 1 to 1024) gets the list of valid values, and
every step but `up`, `test`, `e2e` and `clean` says "run `make up` first"
when the image is missing. The steps log at `critical`; to see a step's
JSON log, raise the level for one command (`.env.example` lists the
setting):

```bash
LOG_LEVEL=info make solve CASE=bar-tip-force
```

The JSON lines are written to standard output, between the step's own lines;
leave `LOG_LEVEL` unset to get the plain text back.

### Where the series goes next

The bar was the gentlest possible start: one unknown per node, and a
stiffness that needs only first derivatives. Part 3 takes the same steps to
beams. An Euler-Bernoulli beam has $w''$ in its energy, so straight pieces
no longer do, and the elements need Hermite shape functions that carry the
slope as well as the deflection at each node. The Timoshenko beam goes back
to first derivatives with two fields, $w$ and $\varphi$, and runs into
shear locking: elements that are far too stiff when the beam is thin, which
is where reduced integration comes in. Solvers that use the band structure
of $\mathbf{K}$, and how fast they are, are taken further in the later parts
on performance.

## How the code is laid out

```text
src/app/
├── numeric/     the hand-written side: shape functions, Gauss rules, element
│                matrices, mesh, assembly, supports, Cholesky, recovery,
│                norms, energies; crosscheck.py is the only NumPy-solver user
├── derive/      the SymPy side: the 14 derivation topics as recorded steps
├── render/      the text and LaTeX printers of a derivation
├── study/       the convergence study over 1 to 64 elements
├── checks/      the six checks and the unsupported matrix; every limit in model.py
├── figures/     the README's figures
├── commands/    one module per `app` command, which the Make targets run
├── lib/         the one small file helper the figures need
├── cases.py     the four bars as polynomials, supports and end force
├── reference.py the steel section and the loads in SI units
├── key.py       the exact u and N of a case, from the answer key
├── equations.py the equation numbers (14) to (32), once
└── __main__.py  the `app` entrypoint, beside settings, errors and logging
src/answer_key/  part 1's answer key, unchanged, standard library only
```

The modules of the lecture open with the step they implement, and every line
that implements a numbered equation quotes it (`# (21) ...`). Start with
`numeric/shape.py`, `numeric/element.py` and `numeric/cholesky.py`, then
`numeric/solve.py`, which strings the steps together. Each `*_test.py` sits
next to the module it tests.

## Clean up

```bash
make clean
```

This stops the lab, removes its containers, empties `output/`, and removes
both images the lab built: the one `make up` builds and the one `make test`
and `make e2e` build for the quality gate. The next `make up` builds the
image again.

On a Linux machine running Docker natively, the container writes
`output/` as root, so `make clean` empties it from inside the container
before it removes the images. If files are left that it cannot remove, it
prints the `sudo` command that does; run `make clean` again afterwards.
Docker Desktop on macOS writes them as your own user.
