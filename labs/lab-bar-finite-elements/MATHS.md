# The mathematics of part 2

This is the formal side of the lab: the notation, the sign conventions, the
numbered equations in one table, every element matrix and load vector, the
quadrature table, and the worked numbers that the [README](README.md) refers
to. The proofs (minimum potential energy, the positive definite stiffness
matrix, the best approximation and the energy bound, the exact nodes) are in
the README, in the steps they belong to. Every matrix below except the
quadratic taper's is one that `make derive` prints, sometimes written
differently (the quadratic taper's is checked by a test instead); every
number with a unit agrees with what `make solve`, `make converge` or
`make check` prints.

## Notation

The notation table is shared across the series. Part 1's rows are copied
unchanged; the rows from $v$ onwards are new in part 2.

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
| $v$ | test function (virtual displacement) |
| $\mathcal{U}$, $`\mathcal{U}_h`$ | admissible functions (zero where $u$ is prescribed), finite element subspace |
| $a(\cdot,\cdot)$, $F(\cdot)$ | bilinear form (internal virtual work), linear form (external virtual work) |
| $\Pi$ | total potential energy |
| $\eta$ | admissible perturbation in the energy proof |
| $u_h$ | finite element displacement |
| $n_e$, $e$, $p$ | number of elements, element index, element degree (1 linear, 2 quadratic) |
| $\ell_e$, $x_a$ | element length, coordinate of local node $a$ |
| $\xi$ | reference coordinate, $-1 \le \xi \le 1$ |
| $\psi_a$, $\psi_i$ | local shape function, global (hat) function |
| $`\mathbf{k}_e`$, $`\mathbf{f}_e`$ | element stiffness matrix, element load vector |
| $`\mathbf{Z}_e`$ | gather matrix of element $e$ (the connectivity table in matrix form) |
| $\mathbf{K}$, $\mathbf{f}$, $\mathbf{d}$ | global stiffness matrix, load vector, nodal displacements |
| $\xi_k$, $\omega_k$, $n$ | Gauss points, Gauss weights, number of points |
| $\mathbf{C}$, $\mathbf{y}$ | Cholesky factor ($\mathbf{K} = \mathbf{C}\mathbf{C}^{\mathsf{T}}$), forward-substitution result |
| $\Gamma_i$ | response to a unit force at node $i$ (displacement field) |
| $\lVert\cdot\rVert_a$, $\lVert\cdot\rVert_{L^2}$ | energy norm $\sqrt{a(v,v)}$, displacement norm $\sqrt{\int v^2 \mathrm{d}x}$ |
| $U$, $U_h$ | strain energy of $u$, of $u_h$ |

**Names chosen to avoid a clash.** Several of the usual finite element
letters already mean something in part 1, so this part uses others: the
unit-force response is $\Gamma_i$, not $G_i$ ($G$ is the shear modulus); the
perturbation in the energy proof is $\eta$, not $w$ ($w$ is the
deflection); the Gauss weights are $\omega_k$, not $w_k$; the gather matrix
is $`\mathbf{Z}_e`$, not $`\mathbf{A}_e`$ ($A$ is the area); the element length
is $\ell_e$, not $h$ ($h$ is the section height); and the energy norm is
$\lVert\cdot\rVert_a$, not $\lVert\cdot\rVert_E$ ($E$ is Young's modulus).

## Sign conventions

Part 1's, unchanged: $x$ runs from the left end; $u$ and $q$ are positive
along $+x$; $N$ is positive in tension; $N = EAu'$ and $N' = -q$. A reaction
is the force the support puts on the bar, positive against the positive load
direction: $R_0 = N(0)$ and $R_L = -N(L)$. The finite element reactions (25)
are first computed as $\mathbf{r}$, the force on the node along $+x$, and
reported as $R = -r$.

## The equations

Part 1 used (1) to (13). This lab's equations, numbered as in the README and
in the code:

| No. | Equation |
| --- | --- |
| (14) | weak form $a(u,v) = F(v)$ for all $v \in \mathcal{U}$ |
| (15) | $a(u,v) = \int_0^L EA u'v' \mathrm{d}x$, $F(v) = \int_0^L qv \mathrm{d}x + Pv(L)$ |
| (16) | $\Pi(v) = \tfrac12 a(v,v) - F(v)$ |
| (17) | $u_h = \sum_j \psi_j d_j$; $K_{ij} = a(\psi_j,\psi_i)$, $f_i = F(\psi_i)$ |
| (18) | mapping $x(\xi) = \sum_a \psi_a(\xi) x_a$, $\mathrm{d}x/\mathrm{d}\xi = \ell_e/2$ |
| (19) | linear shape functions $\psi_1 = (1-\xi)/2$, $\psi_2 = (1+\xi)/2$ |
| (20) | quadratic shape functions $\psi_1 = \xi(\xi-1)/2$, $\psi_2 = 1-\xi^2$, $\psi_3 = \xi(\xi+1)/2$ |
| (21) | $k_{e,ab} = \int_{-1}^{1} EA \frac{\mathrm{d}\psi_a}{\mathrm{d}\xi}\frac{\mathrm{d}\psi_b}{\mathrm{d}\xi}\frac{2}{\ell_e}\mathrm{d}\xi$ |
| (22) | $f_{e,a} = \int_{-1}^{1} q \psi_a \frac{\ell_e}{2}\mathrm{d}\xi$ |
| (23) | Gauss rule $\int_{-1}^1 g \mathrm{d}\xi \approx \sum_k \omega_k g(\xi_k)$ |
| (24) | assembly $`\mathbf{K} = \sum_e \mathbf{Z}_e^{\mathsf T}\mathbf{k}_e\mathbf{Z}_e`$, the same for $\mathbf{f}$ |
| (25) | reactions $`\mathbf{r} = \mathbf{K}_{\mathrm{r}}\mathbf{d} - \mathbf{f}_{\mathrm{r}}`$ (force on the node along $+x$) |
| (26) | Cholesky $C_{jj} = \sqrt{K_{jj} - \sum_{m \lt j} C_{jm}^2}$, $C_{ij} = (K_{ij} - \sum_{m \lt j} C_{im}C_{jm})/C_{jj}$ |
| (27) | forward $\mathbf{C}\mathbf{y} = \mathbf{f}$, backward $\mathbf{C}^{\mathsf T}\mathbf{d} = \mathbf{y}$ |
| (28) | Galerkin orthogonality $a(u-u_h, v_h) = 0$ |
| (29) | $U_h = \tfrac12\mathbf{d}^{\mathsf T}\mathbf{K}\mathbf{d}$, $U = \tfrac12 F(u)$ |
| (30) | rates $\lVert u-u_h\rVert_a \le c\ell^p$, $\lVert u-u_h\rVert_{L^2} \le c\ell^{p+1}$, equal elements of length $\ell = \ell_e$ |
| (31) | $u(x_i) - u_h(x_i) = a(u-u_h, \Gamma_i) = 0$ |
| (32) | $N_h = EA u_h'$ |

## Element matrices and load vectors

An element runs from $x_1$ to $x_1 + \ell_e$. Its local nodes are numbered
from the left: left and right for the linear element, left, middle and right
for the quadratic one. The slopes on the reference element are
$\mathrm{d}\psi_a/\mathrm{d}\xi = \mp\tfrac12$ (linear) and $\xi - \tfrac12$,
$-2\xi$, $\xi + \tfrac12$ (quadratic). Every stiffness matrix below has rows
that add up to zero (a rigid shift stores no energy), and the entries of
every load vector add up to the element's total load.

### Linear element

With constant $EA$ (`make derive TOPIC=stiffness-linear`):

```math
\mathbf{k}_e = \frac{EA}{\ell_e}\begin{bmatrix} 1 & -1 \\ -1 & 1 \end{bmatrix}
```

A constant load $q$, and the ramp $q = q_0 x/L$
(`make derive TOPIC=load-linear`):

```math
\mathbf{f}_e = \frac{q\ell_e}{2}\begin{bmatrix} 1 \\ 1 \end{bmatrix}, \qquad \mathbf{f}_e = \frac{q_0\ell_e}{6L}\begin{bmatrix} 3x_1 + \ell_e \\ 3x_1 + 2\ell_e \end{bmatrix}
```

The ramp's right entry is larger: the load is heavier there.

**Tapered bar.** With $EA(x) = EA_0(1 - \alpha x/L)$, linear along the
element, the slopes are constants and only $EA$ is integrated; the mean of a
linear function is its midpoint value (`make derive TOPIC=stiffness-taper`):

```math
\mathbf{k}_e = \frac{\overline{EA}_e}{\ell_e}\begin{bmatrix} 1 & -1 \\ -1 & 1 \end{bmatrix}, \qquad \overline{EA}_e = EA_0\left(1 - \frac{\alpha(x_1 + \ell_e/2)}{L}\right)
```

### Quadratic element

With constant $EA$ (`make derive TOPIC=stiffness-quadratic`):

```math
\mathbf{k}_e = \frac{EA}{3\ell_e}\begin{bmatrix} 7 & -8 & 1 \\ -8 & 16 & -8 \\ 1 & -8 & 7 \end{bmatrix}
```

A constant load $q$, and the ramp (`make derive TOPIC=load-quadratic`):

```math
\mathbf{f}_e = \frac{q\ell_e}{6}\begin{bmatrix} 1 \\ 4 \\ 1 \end{bmatrix}, \qquad \mathbf{f}_e = \frac{q_0\ell_e}{6L}\begin{bmatrix} x_1 \\ 2(2x_1 + \ell_e) \\ x_1 + \ell_e \end{bmatrix}
```

A constant load does not split equally: the middle node takes two thirds. On
the first element of a bar, $x_1 = 0$, the ramp puts nothing on the left
node: there $q$ is proportional to $1 + \xi$, and
$(1 + \xi)\psi_1 = \xi(\xi^2 - 1)/2$ is odd, so its integral is zero.

**Tapered bar.** Write $EA$ along the element as
$`EA(\xi) = \overline{EA}_e + s\xi`$, with the midpoint value as above and
$s = -EA_0\alpha\ell_e/2L$. The slopes are no longer constant, so the slope
$s$ adds a part of its own:

```math
\mathbf{k}_e = \frac{\overline{EA}_e}{3\ell_e}\begin{bmatrix} 7 & -8 & 1 \\ -8 & 16 & -8 \\ 1 & -8 & 7 \end{bmatrix} + \frac{4s}{3\ell_e}\begin{bmatrix} -1 & 1 & 0 \\ 1 & 0 & -1 \\ 0 & -1 & 1 \end{bmatrix}
```

The lab has no derivation topic for this matrix; the numerical side computes
it by the 2-point rule, which is exact for its cubic integrand, and a test
compares it with SymPy's integral of (21) on an offset element.

## Gauss rules

From the exactness conditions (`make derive TOPIC=gauss-1`, `gauss-2`,
`gauss-3`); each rule is exact up to degree $2n - 1$, and the first monomial
it misses is $\xi^{2n}$:

| $n$ | Points $\xi_k$ | Weights $\omega_k$ | Exact to degree | First miss: integral, rule |
| --- | --- | --- | --- | --- |
| 1 | $0$ | $2$ | 1 | $\xi^2$: $2/3$, $0$ |
| 2 | $\pm 1/\sqrt3 = \pm 0.577$ | $1, 1$ | 3 | $\xi^4$: $2/5$, $2/9$ |
| 3 | $-\sqrt{3/5}, 0, \sqrt{3/5}$ ($\pm 0.775$) | $5/9, 8/9, 5/9$ | 5 | $\xi^6$: $2/7$, $6/25$ |

The weights of every rule add up to 2, the length of $[-1, 1]$: the rule
integrates the constant 1 exactly.

**The quadrature table.** The element routine (`rule_for` in
`src/app/numeric/quadrature.py`) takes the stiffness degree
$\deg EA + 2(p - 1)$, the load degree $\deg q + p$, and the smallest $n$ with
$2n - 1$ at least the larger of the two:

| Case | $\deg EA$ | $\deg q$ | $p$ | Stiffness degree | Load degree | $n$ |
| --- | --- | --- | --- | --- | --- | --- |
| `bar-tip-force` | 0 | 0 | 1 | 0 | 1 | 1 |
| | | | 2 | 2 | 2 | 2 |
| `bar-own-weight` | 0 | 0 | 1 | 0 | 1 | 1 |
| | | | 2 | 2 | 2 | 2 |
| `bar-fixed-fixed-ramp` | 0 | 1 | 1 | 0 | 2 | 2 |
| | | | 2 | 2 | 3 | 2 |
| `bar-taper-tip-force` | 1 | 0 | 1 | 1 | 1 | 1 |
| | | | 2 | 3 | 2 | 2 |

A zero load counts as degree 0. The rule line of `make solve` prints $n$.

## Exact middle nodes

The proof in the README covers the nodes at element ends. The middle node of
a quadratic element is different: a unit force there puts the kink of
$\Gamma_i$ inside the element, and a quadratic polynomial has no kink, so
$\Gamma_i$ is not in $`\mathcal{U}_h`$. Yet `make check` finds the middle
nodes of all three bars with constant $EA$ exact. Two reasons:

- For `bar-tip-force` and `bar-own-weight` the exact $u$ is at most
  quadratic, so $`u \in \mathcal{U}_h`$, and the best approximation is $u$
  itself.
- For `bar-fixed-fixed-ramp` $u$ is a cubic. On one element let $\psi_2$ be
  the middle shape function, which is zero at both element ends. Galerkin
  orthogonality (28) with $v_h = \psi_2$ and constant $EA$ gives
  $\int e'\psi_2' \mathrm{d}x = 0$ for the error $e = u - u_h$; integrating
  by parts, with $e = 0$ at both element ends (the end nodes are exact) and
  $\psi_2''$ a constant, gives $\int e \mathrm{d}x = 0$ over the element. A
  cubic $e$ that vanishes at $\xi = \pm1$ is $(\xi^2 - 1)(c_1\xi + c_0)$,
  and its integral is $-\tfrac43 c_0$, so $c_0 = 0$ and
  $e = c_1\xi(\xi^2 - 1)$, which is zero at $\xi = 0$ too.

The argument uses only a constant $EA$ and a $u$ that is a cubic on each
element, so it holds for any load that is at most linear along each element,
not only for this ramp. More generally, $\int e \mathrm{d}x = 0$ on every
element for any load, so $u_h$ there is the quadratic through $u$ at the
element ends with the same integral as $u$; its middle value is exact
exactly when Simpson's rule integrates $u$ exactly over the element (Simpson's
rule is exact for the quadratic $u_h$, so $\int u = \int u_h$ forces the two
middle values to agree precisely when it is exact for $u$ too). That holds
for cubics and fails in general for a $u$ of degree 4 or more.
The taper's nodes, end and middle, are not exact at all (its $\Gamma_i$ is a
logarithm), and its smallest nodal error, $3.3 \cdot 10^{-10}$ on 64
quadratic elements, is what the check's floor of $10^{-10}$ is set against.

## Worked numbers

The reference numbers are part 1's: $EA = 1.05 \cdot 10^9$ N, $L = 1$ m,
$P = 10$ kN, $q = 385.04$ N/m, $q_0 = 10$ kN/m, $\alpha = 0.5$. `make solve`
prints stiffness in kN/mm, displacements in mm and forces in kN. On a mesh
of two equal elements, $\ell_e = 0.5$ m and $EA/\ell_e = 2.1 \cdot 10^9$
N/m $= 2100$ kN/mm.

### The hanging bar on two linear elements

The README's assembly example, solved by hand. Each element has
$`\mathbf{k}_e = 2100[1, -1; -1, 1]`$ kN/mm and puts
$\tfrac12 q\ell_e = \tfrac12 \cdot 385.04 \cdot 0.5$ N $= 96.26$ N on each of
its nodes, so

```math
\mathbf{K} = 2100\begin{bmatrix} 1 & -1 & 0 \\ -1 & 2 & -1 \\ 0 & -1 & 1 \end{bmatrix}, \qquad \mathbf{f} = \begin{bmatrix} 0.09626 \\ 0.19252 \\ 0.09626 \end{bmatrix} \text{kN}
```

Node 1 is fixed. The free block is rows and columns 2 and 3, and (26)
gives $C_{11} = \sqrt{4200} = 64.807$, $C_{21} = -2100/64.807 = -32.404$
and $C_{22} = \sqrt{2100 - 32.404^2} = \sqrt{1050} = 32.404$, the printed
$\mathbf{C}$. Forward, $y_1 = 0.19252/64.807 = 0.0029707$ and
$y_2 = (0.09626 + 32.404 \cdot 0.0029707)/32.404 = 0.0059413$; backward,

```math
d_3 = \frac{0.0059413}{32.404} = 183.4 \cdot 10^{-6}\ \text{mm}, \qquad d_2 = \frac{0.0029707 + 32.404 \cdot 183.4 \cdot 10^{-6}}{64.807} = 137.5 \cdot 10^{-6}\ \text{mm}
```

both equal to the exact $u(x) = qx(2L - x)/2EA$ at $x = 0.5$ and $x = 1$.
The forces (32) are $N_h = 2100 \cdot 137.5 \cdot 10^{-6} = 0.2888$ kN in
element 1 and, by the last row of $\mathbf{K}\mathbf{d} = \mathbf{f}$,
$2100(d_3 - d_2) = f_3 = 0.09626$ kN in element 2: the exact $q(L - x)$ at
the midpoints $x = 0.25$ and $x = 0.75$. The reaction is
$R_0 = f_1 - (2100 \cdot 0 - 2100 d_2 + 0) = 0.09626 + 0.28875 = 0.385$ kN,
the whole weight.

### The ramp on two quadratic elements

The README's Cholesky example. The load vectors come from the quadratic ramp
formula above with $q_0 = 10^4$ N/m, $\ell_e = 0.5$ m: element 1 ($x_1 = 0$)
gives $[0, 833.33, 416.67]$ N and element 2 ($x_1 = 0.5$) gives
$[416.67, 2500, 833.33]$ N. Assembled on the 5 nodes,

```math
\mathbf{f} = [0, 833.33, 833.33, 2500, 833.33]\ \text{N}
```

adding up to the total load $q_0 L/2 = 5$ kN. The free entries, nodes 2 to 4,
are $[0.8333, 0.8333, 2.5]$ kN. With the $\mathbf{C}$ of the README, the
forward sweep gives

```math
y_1 = \frac{0.8333}{105.83} = 0.0078743, \qquad y_2 = \frac{0.8333 + 52.915 y_1}{83.666} = \frac{1.25}{83.666} = 0.014940, \qquad y_3 = \frac{2.5 + 66.933 y_2}{81.976} = \frac{3.5}{81.976} = 0.042696
```

and the backward sweep the printed displacements. The exact
$u = q_0 x(L - x)(L + x)/6EAL$ at $x = 0.25$ is
$10^4 \cdot 0.25 \cdot 0.75 \cdot 1.25/(6 \cdot 1.05 \cdot 10^9)$ m
$= 372.0 \cdot 10^{-6}$ mm, the printed key value.

**Reactions.** Fixed row 1 of $\mathbf{K}$ is $[4900, -5600, 700, 0, 0]$, so
$R_0 = 0 - (-5600 \cdot 372.0 + 700 \cdot 595.2) \cdot 10^{-6}$ kN
$= 1.667$ kN. Fixed row 5 is $[0, 0, 700, -5600, 4900]$, so
$R_L = 0.8333 - (700 \cdot 595.2 - 5600 \cdot 520.8) \cdot 10^{-6}$ kN
$= 3.333$ kN. These are $q_0 L/6$ and $q_0 L/3$.

**The force at the midpoints.** On each element $u_h$ is the quadratic that
equals the cubic $u$ at the element's three nodes (see
[exact middle nodes](#exact-middle-nodes)), so the error is
$e = (u'''/6)(x - x_1)(x - x_m)(x - x_1 - \ell_e)$ with $x_m$ the middle
node. Its slope at $x_m$ is $(u'''/6) \cdot (-\ell_e^2/4)$, and with
$EAu''' = -q_0/L$:

```math
N(x_m) - N_h(x_m) = EA e'(x_m) = \frac{q_0\ell_e^2}{24L} = \frac{10^4 \cdot 0.5^2}{24}\ \text{N} = 104.2\ \text{N}
```

in both elements, which is the printed
$N_h - \text{key} = -104.2 \cdot 10^{-3}$ kN.

### The ramp on one linear element

No unknowns: both nodes are fixed, $\mathbf{d} = \mathbf{0}$, and (25) leaves
$`R = \mathbf{f}_{\mathrm{r}}`$. The linear ramp formula with $x_1 = 0$,
$\ell_e = L$ gives $`\mathbf{f}_e = q_0 L[1/6, 1/3]`$: the exact reactions,
1.667 kN and 3.333 kN. The error of $u_h = 0$ is $u$ itself, so both
relative errors in `make converge` are exactly 1.

### The energy shortfall

By (29), $U - U_h = \tfrac12\lVert u - u_h\rVert_a^2$ and
$U = \tfrac12\lVert u\rVert_a^2$, so the relative energy shortfall that
`make check` prints is the square of the relative energy error that
`make converge` prints:
$(U_h - U)/U = -(\lVert u - u_h\rVert_a/\lVert u\rVert_a)^2$. From the tour
(one mesh each) against the convergence tables:

| Case, mesh | Energy error | Its square | Tour: $(U_h - U)/U$ |
| --- | --- | --- | --- |
| own weight, 4 linear | 0.1250 | 0.0156 | $-1.6 \cdot 10^{-2}$ |
| ramp, 4 linear | 0.2778 | 0.0772 | $-7.7 \cdot 10^{-2}$ |
| ramp, 2 quadratic | 0.0625 | 0.0039 | $-3.9 \cdot 10^{-3}$ |
| taper, 4 linear | 0.05273 | 0.00278 | $-2.8 \cdot 10^{-3}$ |
| taper, 2 quadratic | 0.01009 | 0.000102 | $-1.0 \cdot 10^{-4}$ |

**The hanging bar's energy error is $1/(2n_e)$.** With exact nodes, $u_h'$
on each element is the mean of $u' = q(L - x)/EA$, a straight line of slope
$-q/EA$. A straight line minus its mean over a length $\ell_e$ has
$\int (u' - u_h')^2 \mathrm{d}x = (q/EA)^2\ell_e^3/12$, so over $n_e$
elements of length $L/n_e$,
$\lVert u - u_h\rVert_a^2 = EA(q/EA)^2 L^3/(12n_e^2)$. The exact
$\lVert u\rVert_a^2 = \int_0^L EA u'^2 \mathrm{d}x = EA(q/EA)^2 L^3/3$, and
the ratio is $1/(4n_e^2)$: the relative energy error is $1/(2n_e)$, the
$0.5, 0.25, 0.125, \dots, 0.0078125$ of the convergence table, slope
exactly 1.

### The pivot margin

For the uniform bar fixed at one end with $n_e$ linear elements, the free
block is $(EA/\ell_e)$ times a tridiagonal matrix with 2 on the diagonal,
except 1 in the last row, and $-1$ beside it. Its pivots, divided by the
diagonal, are $(j + 1)/2j$ for the first $n_e - 1$ columns and $1/n_e$ for
the last. The smallest is $1/n_e$: $0.25$ on 4 elements in the tour, and
$1/64 = 0.016$ over the meshes up to 64 elements in `make check`.

### The tapered bar

The tip force, with no distributed load, gives every element the same force:
the last row of $\mathbf{K}\mathbf{d} = \mathbf{f}$ says that the last
element's force
$`(\overline{EA}_e/\ell_e)(d_{\mathrm{right}} - d_{\mathrm{left}})`$ is $P$,
and each row before it passes $P$ on. So
$`u_h' = P/\overline{EA}_e`$ on each linear element, and
$`N_h = EA(x)u_h' = P \cdot EA(x)/\overline{EA}_e`$: a sloped piece, equal to
$P$ at the element midpoint, above $P$ on the thicker left half and below it
on the right. The element is too stiff in the sense of step 12: replacing
the true $1/EA$ by $`1/\overline{EA}_e`$ makes every element stretch less,
since the mean of $1/EA$ over an element is larger than
$`1/\overline{EA}_e`$, and the tip falls short. On 4 linear elements the
tour prints $u_h(L) = 13.17 \cdot 10^{-3}$ mm against the key's
$13.2 \cdot 10^{-3}$ mm, a difference of $-36.71 \cdot 10^{-6}$ mm.
