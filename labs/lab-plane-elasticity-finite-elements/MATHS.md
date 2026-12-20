# The mathematics of part 3

This is the formal side of the lab: the notation, the sign conventions, the
translation between the three notations, the numbered equations in one
table, the derivations the [README](README.md) shortens, and the worked
numbers it refers to. The proofs the lecture is built on (rigid motions have
no strain, the stress is symmetric, the weak form, the null space of
$\mathbf{K}$, the locking ratio) are in the README, in the steps they belong
to; part 2's proofs (minimum potential energy, best approximation, the
energy bound) are in
[part 2's README](../lab-bar-finite-elements/README.md) and hold here word
for word. Every number with a unit agrees with what `make derive`,
`make solve`, `make locking` or `make check` prints.

## Notation

The notation table is shared across the series. Parts 1 and 2's rows are
copied unchanged; the rows from $x_i$ onwards are new in part 3.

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
| $x_i$, $u_i$ | coordinates $x_1 = x$, $x_2 = z$; displacements $u_1 = u$, $u_2 = w$ |
| $i, j, k, l$ | tensor indices, values 1 and 2, summed when repeated |
| $\delta_{ij}$ | Kronecker delta |
| $u_{i,j}$ | $\partial u_i/\partial x_j$ |
| $\varepsilon_{ij}$, $\boldsymbol{\varepsilon}$, $`\boldsymbol{\varepsilon}_V`$ | strain tensor (components, tensor, Voigt column $`[\varepsilon_{xx}, \varepsilon_{zz}, \gamma_{xz}]^{\mathsf T}`$) |
| $\sigma_{ij}$, $\boldsymbol{\sigma}$, $`\boldsymbol{\sigma}_V`$ | stress tensor, likewise $`[\sigma_{xx}, \sigma_{zz}, \sigma_{xz}]^{\mathsf T}`$ |
| $\gamma_{xz}$ | engineering shear strain $2\varepsilon_{xz}$ (part 1's $\gamma$) |
| $D_{ijkl}$, $\mathbb{D}$, $\mathbf{D}$ | elasticity tensor, as a tensor, its $3 \times 3$ Voigt matrix |
| $\lambda$, $\mu$ | Lamé constants ($\mu = G$) |
| $\bar\lambda$ | plane-stress $\lambda$, $2\lambda\mu/(\lambda + 2\mu)$ |
| $\mathbf{S}$ | strain operator matrix, $`\boldsymbol{\varepsilon}_V = \mathbf{S}\mathbf{u}`$ |
| $\boldsymbol{\beta}$, $\beta_i$ | body force per volume |
| $\mathcal{B}$, $\partial\mathcal{B}$ | the body and its boundary |
| $\mathbf{m}$, $m_j$ | outward unit normal |
| $t_i$, $\bar t_i$, $\bar{\mathbf{t}}$ | traction $\sigma_{ij}m_j$, prescribed traction |
| $\mathbf{v}$, $v_i$ | test field (part 2's $v$, now a vector) |
| $\mathbf{u}^h$, $u_i^h$ | finite element displacement (part 2's $u_h$, now a vector) |
| $\xi_1$, $\xi_2$, $\boldsymbol{\xi}$ | reference coordinates (part 2's $\xi$ in each direction) |
| $\xi_i^a$ | reference coordinates of node $a$ |
| $x_i^a$ | physical coordinates of node $a$ (upper index: a node number, in the element formulas) |
| $J_{ij}$, $\mathbf{J}$ | Jacobian $\partial x_i/\partial\xi_j$ |
| $j_0$, $j_1$, $j_2$ | coefficients of $\det\mathbf{J} = j_0 + j_1\xi_1 + j_2\xi_2$ on a Q4 |
| $\psi_{a,i}$ | physical gradient of a shape function |
| $\boldsymbol{\Psi}$ | $2 \times 2n_a$ shape-function matrix, $`\mathbf{u}^h = \boldsymbol{\Psi}\mathbf{d}_e`$ ($n_a$ nodes per element) |
| $\mathbf{B}$ | strain-displacement matrix, $`\boldsymbol{\varepsilon}_V = \mathbf{B}\mathbf{d}_e`$ |
| $d_{ai}$, $`\mathbf{d}_e`$ | nodal displacement component $i$ of node $a$, element vector |
| $k_{aibk}$ | element stiffness entry: force along $x_i$ at node $a$ per unit displacement along $x_k$ at node $b$ |
| $A_e$ | element area (an area, as part 1's $A$) |
| $\boldsymbol{\xi}^{(c)}$, $\omega^{(c)}$ | 2D quadrature points and weights; $n$ points, as in part 2 |
| $p_1$, $p_2$ | exponents of a monomial $\xi_1^{p_1}\xi_2^{p_2}$ |
| $\ell$ | length of an element edge (part 2's $\ell_e$ along the edge) |
| $\ell_x$, $\ell_z$, $\ell_{\max}$ | element side lengths, largest element diameter |
| $f$, $p$ (subscripts) | free and prescribed degrees of freedom: $`\mathbf{K}_{ff}`$, $`\mathbf{K}_{fp}`$, $`\mathbf{d}_f`$, $`\mathbf{d}_p`$, $`\mathbf{f}_f`$ |
| $\chi$ | curvature of pure bending, $M/EI$ |
| $\theta$, $\tau_1$, $\tau_2$ | rigid-body rotation and translations |
| $`\mathbf{u}_{\text{fit}}`$ | rigid motion closest to the error in the $L^2$ norm |
| $c$ | root constant of the end-shear field (a rigid rotation), in (59) |
| $\zeta$ | locking ratio, element tip deflection over exact |
| $r$ | aspect ratio $\ell_x/\ell_z$ (scalar; part 2's reaction vector is bold $\mathbf{r}$) |

Part 1's $\sigma$, $\varepsilon$ and $\gamma$ are now the components
$\sigma_{xx}$, $\varepsilon_{xx}$ and $\gamma_{xz}$: the same quantities,
one entry of a tensor each.

**Names chosen to avoid a clash.** Several of the usual letters already
mean something in parts 1 and 2, so this part uses others: the curvature is
$\chi$, not $\kappa$ ($\kappa$ is the shear correction factor); the outward
normal is $\mathbf{m}$, not $\mathbf{n}$ ($n$ counts Gauss points); the
points of a 2D rule are numbered $(c)$, not $g$ or $k$ ($g$ is gravity, $k$
a tensor index), and written as an upper index in brackets so that they
cannot be read as a node or a power; a monomial's exponents are $p_1$,
$p_2$ ($p$ alone is part 2's element degree); the locking ratio is $\zeta$,
not $\rho$ ($\rho$ is the density); the body force is $\boldsymbol{\beta}$,
not $\mathbf{b}$ ($b$ is the width); element sizes are $\ell_x$, $\ell_z$,
$\ell_{\max}$, not $h$ ($h$ is the section height); and the body and its
boundary are $\mathcal{B}$ and $\partial\mathcal{B}$ ($\Omega$ and
$\Gamma$ are taken). A node number is written above: $x^a$ is the $x$ of
node $a$. A numeral above a coordinate is a node number only in the element
formulas (the T3 matrices, the derivations of `shape-q4` and `mapping-q4`,
which say so); in the exact fields and energies, $x^2$ and $z^3$ are
powers. One letter is used
twice: $c$ in (57) is part 2's unnamed constant of (30), $c$ in (59) the
root constant; the two never meet in one formula.

## Sign conventions

$x$ runs from the root of the cantilever, $z$ points down from the
centroid, so $-h/2 \le z \le h/2$ with $z = -h/2$ the top face; $u$ is the
displacement along $x$ and $w$ along $z$, as in part 1. Stresses are
positive in tension, and the shear on a face whose outward normal is
$+x$, $\sigma_{zx}$ (equal to $\sigma_{xz}$), is positive along $+z$. With these, part 1's resultants are
$V = \int \sigma_{xz} b \mathrm{d}z$ and $M = \int \sigma_{xx}z b \mathrm{d}z$,
and a sagging $M$ is positive: it puts the top in compression. A positive
rotation $\theta$ in (34) turns $+x$ towards $+z$, which looks clockwise
with $z$ drawn downwards. Element nodes are numbered so that
$\det\mathbf{J} \gt 0$ in $(x, z)$: counter-clockwise in those coordinates,
clockwise on every figure. A reaction is printed as $\mathbf{r}$, the force
the support puts on the node along $+x$ or $+z$, part 2's (25) without the
conversion to $R$.

## Three notations, one table

Index notation sums over a repeated index; tensor notation writes the same
objects without indices; Voigt notation stores the symmetric tensors as
columns of three in the order $xx$, $zz$, $xz$, so that the pairs of
indices map $11 \to 1$, $22 \to 2$ and both $12$ and $21 \to 3$.

| Quantity | Index | Tensor | Voigt |
| --- | --- | --- | --- |
| displacement | $u_i$ | $\mathbf{u}$ | $\mathbf{u} = [u, w]^{\mathsf T}$ |
| displacement gradient | $u_{i,j}$ | $\nabla\mathbf{u}$ | (not stored) |
| strain | $\varepsilon_{ij} = \tfrac12(u_{i,j} + u_{j,i})$ | $\boldsymbol{\varepsilon} = \tfrac12(\nabla\mathbf{u} + \nabla\mathbf{u}^{\mathsf T})$ | $`\boldsymbol{\varepsilon}_V = \mathbf{S}\mathbf{u}`$, third entry $\gamma_{xz} = 2\varepsilon_{xz}$ |
| stress | $\sigma_{ij}$ | $\boldsymbol{\sigma}$ | $`\boldsymbol{\sigma}_V`$, third entry $\sigma_{xz}$ (no factor) |
| elasticity law | $\sigma_{ij} = D_{ijkl}\varepsilon_{kl}$ | $\boldsymbol{\sigma} = \mathbb{D} : \boldsymbol{\varepsilon}$ | $`\boldsymbol{\sigma}_V = \mathbf{D}\boldsymbol{\varepsilon}_V`$ |
| elasticity constants | $D_{ijkl}$, 16 entries | $\mathbb{D}$ | $\mathbf{D}$, $3 \times 3$: $D_{11} = D_{1111}$, $D_{12} = D_{1122}$, $D_{33} = D_{1212}$ |
| work product | $\sigma_{ij}\varepsilon_{ij}$ | $\boldsymbol{\sigma} : \boldsymbol{\varepsilon}$ | $`\boldsymbol{\sigma}_V^{\mathsf T}\boldsymbol{\varepsilon}_V`$ |
| equilibrium | $\sigma_{ij,j} + \beta_i = 0$ | $\nabla\cdot\boldsymbol{\sigma} + \boldsymbol{\beta} = \mathbf{0}$ | $`\mathbf{S}^{\mathsf T}\boldsymbol{\sigma}_V + \boldsymbol{\beta} = \mathbf{0}`$ |
| traction | $t_i = \sigma_{ij}m_j$ | $\mathbf{t} = \boldsymbol{\sigma}\mathbf{m}$ | $t_1 = \sigma_{xx}m_1 + \sigma_{xz}m_2$, $t_2 = \sigma_{xz}m_1 + \sigma_{zz}m_2$ |
| element field | $u_i^h = \sum_a \psi_a d_{ai}$ | $\mathbf{u}^h = \sum_a \psi_a\mathbf{d}^a$ | $`\mathbf{u}^h = \boldsymbol{\Psi}\mathbf{d}_e`$, $`\boldsymbol{\varepsilon}_V = \mathbf{B}\mathbf{d}_e`$ |
| element stiffness | $k_{aibk} = \int \psi_{a,j}D_{ijkl}\psi_{b,l} b \mathrm{d}A$ | $k_{aibk} = \int (\bar\lambda\psi_{a,i}\psi_{b,k} + \mu(\delta_{ik}\psi_{a,j}\psi_{b,j} + \psi_{a,k}\psi_{b,i})) b \mathrm{d}A$ | $`\mathbf{k}_e = \int \mathbf{B}^{\mathsf T}\mathbf{D}\mathbf{B} b \mathrm{d}A`$ |

with the strain operator and the shape-function matrix

```math
\mathbf{S} = \begin{bmatrix} \partial/\partial x & 0 \\ 0 & \partial/\partial z \\ \partial/\partial z & \partial/\partial x \end{bmatrix}, \qquad \boldsymbol{\Psi} = \begin{bmatrix} \psi_1 & 0 & \psi_2 & 0 & \cdots \\ 0 & \psi_1 & 0 & \psi_2 & \cdots \end{bmatrix}, \qquad \mathbf{B} = \mathbf{S}\boldsymbol{\Psi}
```

and $`\mathbf{d}_e = [d_{11}, d_{12}, d_{21}, d_{22}, \dots]^{\mathsf T}`$:
entry $k_{aibk}$ sits in row $2(a - 1) + i$ and column $2(b - 1) + k$ of
$`\mathbf{k}_e`$.

**The factor 2, in both places.** The Voigt strain stores
$\gamma_{xz} = 2\varepsilon_{xz}$, the stress $\sigma_{xz}$ itself. This is
what makes the work product come out right: the index sum has the shear
pair twice, $\sigma_{xz}\varepsilon_{xz} + \sigma_{zx}\varepsilon_{zx}$,
and the Voigt product once, $\sigma_{xz}\gamma_{xz}$. It also fixes the
third diagonal entry of $\mathbf{D}$: from (37),
$\sigma_{xz} = D_{1212}\varepsilon_{xz} + D_{1221}\varepsilon_{zx} = 2\mu\varepsilon_{xz} = \mu\gamma_{xz}$,
so $D_{33} = \mu$, not $2\mu$.

**Worked example: the figure's strain.** The displacement gradient
$u_{1,1} = 2$, $u_{1,2} = 1$, $u_{2,1} = 5$, $u_{2,2} = -1$ (all times
$10^{-3}$) gives $\varepsilon_{xx} = 2$, $\varepsilon_{zz} = -1$ and
$\varepsilon_{xz} = (1 + 5)/2 = 3$, so
$`\boldsymbol{\varepsilon}_V = [2, -1, 6]^{\mathsf T} \cdot 10^{-3}`$.
With the steel of the lab in plane stress (below),
$\sigma_{xx} = 230.77 \cdot (2 - 0.3) = 392.3$ MPa,
$\sigma_{zz} = 230.77 \cdot (0.6 - 1) = -92.31$ MPa and
$\sigma_{xz} = 80.77 \cdot 6 = 484.6$ MPa. The work product is
$392.3 \cdot 2 + 92.31 \cdot 1 + 484.6 \cdot 6 = 3785$ kJ/m³ either way;
dropping the factor 2 would give 2331 kJ/m³, 38 per cent short.

## The equations

Parts 1 and 2 used (1) to (32). This lab's equations, numbered as in the
README and in the code (`src/app/equations.py`):

| No. | Equation |
| --- | --- |
| (33) | strain $\varepsilon_{ij} = \tfrac12(u_{i,j} + u_{j,i})$, $`\boldsymbol{\varepsilon}_V = \mathbf{S}\mathbf{u}`$ |
| (34) | rigid motion $u_1 = \tau_1 - \theta x_2$, $u_2 = \tau_2 + \theta x_1$ |
| (35) | equilibrium $\sigma_{ij,j} + \beta_i = 0$, $\sigma_{ij} = \sigma_{ji}$ |
| (36) | traction $t_i = \sigma_{ij}m_j$ |
| (37) | Hooke's law $\sigma_{ij} = D_{ijkl}\varepsilon_{kl}$, $D_{ijkl} = \lambda\delta_{ij}\delta_{kl} + \mu(\delta_{ik}\delta_{jl} + \delta_{il}\delta_{jk})$ |
| (38) | Lamé constants $\lambda = E\nu/((1 + \nu)(1 - 2\nu))$, $\mu = E/(2(1 + \nu))$ |
| (39) | plane-stress $\mathbf{D}$, with $\bar\lambda = 2\lambda\mu/(\lambda + 2\mu)$ in place of $\lambda$ |
| (40) | plane-strain $\mathbf{D}$, with $\lambda$ |
| (41) | Voigt form $`\boldsymbol{\sigma}_V = \mathbf{D}\boldsymbol{\varepsilon}_V`$, $`\boldsymbol{\sigma}_V^{\mathsf T}\boldsymbol{\varepsilon}_V = \sigma_{ij}\varepsilon_{ij}`$ |
| (42) | weak form $a(\mathbf{u}, \mathbf{v}) = \int \varepsilon_{ij}(\mathbf{v})D_{ijkl}\varepsilon_{kl}(\mathbf{u}) b \mathrm{d}A$, $F(\mathbf{v}) = \int v_i\beta_i b \mathrm{d}A + \int v_i\bar t_i b \mathrm{d}s$ |
| (43) | $u_i^h = \sum_a \psi_a d_{ai}$, $`\boldsymbol{\varepsilon}_V = \mathbf{B}\mathbf{d}_e`$ |
| (44) | element stiffness $`\mathbf{k}_e = \int \mathbf{B}^{\mathsf T}\mathbf{D}\mathbf{B} b \mathrm{d}A`$, $k_{aibk} = \int \psi_{a,j}D_{ijkl}\psi_{b,l} b \mathrm{d}A$ |
| (45) | T3 shape functions $1 - \xi_1 - \xi_2$, $\xi_1$, $\xi_2$ |
| (46) | T3 stiffness $`\mathbf{k}_e = \mathbf{B}^{\mathsf T}\mathbf{D}\mathbf{B} b A_e`$ |
| (47) | Q4 shape functions $\psi_a = \tfrac14(1 + \xi_1^a\xi_1)(1 + \xi_2^a\xi_2)$ |
| (48) | mapping $x_i = \sum_a \psi_a x_i^a$, $J_{ij} = \partial x_i/\partial\xi_j$ |
| (49) | chain rule $\psi_{a,i} = (\partial\psi_a/\partial\xi_j)(J^{-1})_{ji}$, $\mathrm{d}A = \det\mathbf{J} \mathrm{d}\xi_1\mathrm{d}\xi_2$ |
| (50) | 2D Gauss rule $`\int g \mathrm{d}A \approx \sum_c \omega^{(c)}g(\boldsymbol{\xi}^{(c)})\det\mathbf{J}(\boldsymbol{\xi}^{(c)})`$ |
| (51) | edge load $`\mathbf{f}_e = \int \boldsymbol{\Psi}^{\mathsf T}\bar{\mathbf{t}} b \mathrm{d}s`$, $\mathrm{d}s = (\ell/2)\mathrm{d}\xi$ |
| (52) | body load $`\mathbf{f}_e = \int \boldsymbol{\Psi}^{\mathsf T}\boldsymbol{\beta} b \mathrm{d}A`$ |
| (53) | prescribed values $`\mathbf{K}_{ff}\mathbf{d}_f = \mathbf{f}_f - \mathbf{K}_{fp}\mathbf{d}_p`$ |
| (54) | recovered stress $`\boldsymbol{\sigma}_V = \mathbf{D}\mathbf{B}\mathbf{d}_e`$ |
| (55) | locking ratio $\zeta = (1 - \nu^2)/(1 + \tfrac12(1 - \nu)r^2)$, $r = \ell_x/\ell_z$ |
| (56) | error norms: $L^2$ with $`\mathbf{u}_{\text{fit}}`$ removed, energy $\sqrt{a(\mathbf{e}, \mathbf{e})}$ with $\mathbf{e} = \mathbf{u} - \mathbf{u}^h$, both relative |
| (57) | rates $\lVert\mathbf{u} - \mathbf{u}^h\rVert_a \le c\ell_{\max}$, $\lVert\mathbf{u} - \mathbf{u}^h\rVert_{L^2} \le c\ell_{\max}^2$ |
| (58) | energies $U_h = \tfrac12\mathbf{d}^{\mathsf T}\mathbf{K}\mathbf{d}$, $U = \tfrac12 a(\mathbf{u}, \mathbf{u})$ |
| (59) | tip deflection $w(L, 0) = PL^3/(3EI) + cL$ |

## Derivations

### Traction from a small triangle

Cut a small right triangle off the body at a boundary point: legs
$\mathrm{d}x$ and $\mathrm{d}z$ along the axes, hypotenuse of length
$\mathrm{d}s$ on the boundary with outward normal $\mathbf{m}$. The legs
have lengths $m_1\mathrm{d}s$ and $m_2\mathrm{d}s$, and their outward
normals are $`-\mathbf{e}_1`$ and $`-\mathbf{e}_2`$, so the force on them per
unit area is $-\sigma_{i1}$ and $-\sigma_{i2}$. The balance of forces along
$x_i$, times the width $b$:

```math
t_i b\mathrm{d}s - \sigma_{i1}m_1 b\mathrm{d}s - \sigma_{i2}m_2 b\mathrm{d}s + \beta_i b\frac{\mathrm{d}x\mathrm{d}z}{2} = 0
```

Divide by $b\mathrm{d}s$ and let the triangle shrink: the body-force term
is of the order of $\mathrm{d}s$ and vanishes, leaving
$t_i = \sigma_{ij}m_j$, (36).

### The stiffness in index and tensor form

Test the weak form (42) with one shape function in one direction,
$v_m = \psi_a\delta_{mi}$, so that $v_{m,n} = \psi_{a,n}\delta_{mi}$. By the
minor symmetries of $D_{ijkl}$ the strain of $\mathbf{v}$ may be replaced
by its gradient:

```math
\varepsilon_{mn}(\mathbf{v})D_{mnkl}\varepsilon_{kl}(\mathbf{u}^h) = v_{m,n}D_{mnkl}u_{k,l}^h = \psi_{a,j}D_{ijkl}\sum_b \psi_{b,l}d_{bk}
```

renaming $n$ to $j$. Integrated, this is row $(a, i)$ of
$`\mathbf{k}_e\mathbf{d}_e`$, and the coefficient of $d_{bk}$ is $k_{aibk}$
of (44). Put in $D_{ijkl}$ of (37), with $\bar\lambda$ for plane stress, and
each delta collapses one sum:

```math
\psi_{a,j}\bigl(\bar\lambda\delta_{ij}\delta_{kl} + \mu\delta_{ik}\delta_{jl} + \mu\delta_{il}\delta_{jk}\bigr)\psi_{b,l} = \bar\lambda\psi_{a,i}\psi_{b,k} + \mu\delta_{ik}\psi_{a,j}\psi_{b,j} + \mu\psi_{a,k}\psi_{b,i}
```

the tensor form of the README's step 6. The Voigt form is the same sum with
the pairs $(i, j)$ and $(k, l)$ flattened: column $(b, k)$ of $\mathbf{B}$
is the Voigt strain of $`\psi_b\mathbf{e}_k`$, and
$`\mathbf{B}^{\mathsf T}\mathbf{D}\mathbf{B}`$ pairs it with the Voigt
strain of $`\psi_a\mathbf{e}_i`$, the factor 2 of the shear entry included.
The `notations` lines of `make check` compare the three at every Gauss
point of the patch.

### Element matrices

**T3.** With $(x^a, z^a)$ the nodes, $2A_e = \det\mathbf{J} = (x^2 - x^1)(z^3 - z^1) - (x^3 - x^1)(z^2 - z^1)$
and

```math
\mathbf{B} = \frac{1}{2A_e}\begin{bmatrix} z^2 - z^3 & 0 & z^3 - z^1 & 0 & z^1 - z^2 & 0 \\ 0 & x^3 - x^2 & 0 & x^1 - x^3 & 0 & x^2 - x^1 \\ x^3 - x^2 & z^2 - z^3 & x^1 - x^3 & z^3 - z^1 & x^2 - x^1 & z^1 - z^2 \end{bmatrix}
```

constant on the element, so (46) is exact with one Gauss point. For the
triangle $(0, 0)$, $(0.1, 0)$, $(0, 0.1)$ m this is the $\mathbf{B}$ that
`make derive TOPIC=stiffness-t3` prints, with entries $\pm 10$ 1/m.

**Q4 on a rectangle.** On an $\ell_x \times \ell_z$ rectangle the
Jacobian is $\mathrm{diag}(\ell_x/2, \ell_z/2)$, and node 1's diagonal
block, integrated exactly (`make derive TOPIC=mapping-q4`, step 8), is

```math
\mathbf{k}_e(1, 1) = \frac{Eb}{1 - \nu^2}\begin{bmatrix} \dfrac{(1 - \nu)\ell_x^2 + 2\ell_z^2}{6\ell_x\ell_z} & \dfrac{1 + \nu}{8} \\ \dfrac{1 + \nu}{8} & \dfrac{(1 - \nu)\ell_z^2 + 2\ell_x^2}{6\ell_x\ell_z} \end{bmatrix}
```

On a square the diagonal entries are $(3 - \nu)/6 = 0.45$ and the coupling
$(1 + \nu)/8 = 0.1625$, in units of $Eb/(1 - \nu^2) = 11.54 \cdot 10^9$ N/m:
$5.19$ and $1.88$ in $10^9$ N/m, what `make solve` prints for element 1 of
the end-moment cantilever's $0.05 \times 0.05$ m elements. The $2 \times 2$
rule gives the same matrix, since the integrand has degree at most 2 in
each $\xi_i$.

### A Q4 Jacobian at one point

The element of `make derive TOPIC=mapping-q4` has nodes
$(x^a, z^a) = (0, 0)$, $(0.3, 0.02)$, $(0.35, 0.16)$, $(0.05, 0.12)$ m. At
the centre $\boldsymbol{\xi} = (0, 0)$,
$\partial\psi_a/\partial\xi_j = \xi_j^a/4$, so each entry of
$J_{ij} = \sum_a x_i^a\xi_j^a/4$ is a signed sum of the node coordinates
with the signs of the reference corners $(-1, -1)$, $(1, -1)$, $(1, 1)$,
$(-1, 1)$:

```math
\mathbf{J} = \frac14\begin{bmatrix} -0 + 0.3 + 0.35 - 0.05 & -0 - 0.3 + 0.35 + 0.05 \\ -0 + 0.02 + 0.16 - 0.12 & -0 - 0.02 + 0.16 + 0.12 \end{bmatrix} = \begin{bmatrix} 0.15 & 0.025 \\ 0.015 & 0.065 \end{bmatrix}
```

in metres. Its determinant is
$0.15 \cdot 0.065 - 0.025 \cdot 0.015 = 0.009375$ m², and since
$\det\mathbf{J} = j_0 + j_1\xi_1 + j_2\xi_2$ integrates to $4j_0$ over the
reference square, the element's area is $4 \cdot 0.009375 = 0.0375$ m², the
same as the shoelace formula gives. The inverse:

```math
\mathbf{J}^{-1} = \frac{1}{0.009375}\begin{bmatrix} 0.065 & -0.025 \\ -0.015 & 0.15 \end{bmatrix} = \begin{bmatrix} 6.933 & -2.667 \\ -1.6 & 16 \end{bmatrix}
```

in 1/m. Node 1 has $\partial\psi_1/\partial\xi_1 = \partial\psi_1/\partial\xi_2 = -1/4$
at the centre, and (49) gives

```math
\psi_{1,x} = -\tfrac14(6.933 - 1.6) = -\tfrac43, \qquad \psi_{1,z} = -\tfrac14(-2.667 + 16) = -\tfrac{10}{3}
```

in 1/m. The derivation's step 5 prints $\psi_{1,x}$ for every $\xi$,
$(-40\xi_1 + 140\xi_2 - 100)/(6\xi_1 - \xi_2 + 75)$, which at the centre
is $-100/75 = -4/3$; its denominator is $8000\det\mathbf{J}$, linear in
$\xi$, and $75/8000 = 0.009375$. At the four corners
$\det\mathbf{J} = 0.00875$, $0.01025$, $0.01$ and $0.0085$ m², all
positive: a convex element with its nodes the right way round.

### Why the distorted patch passes

The README's step 8 shows that the $2 \times 2$ rule does not integrate a
distorted Q4's stiffness exactly. The patch still comes out exact, to
rounding, and the reason is that a constant stress needs much less than
the whole stiffness.

**Claim.** If the nodal values $\mathbf{d}^{\ast}$ interpolate a linear
field with constant stress $\boldsymbol{\sigma}$, then every element's
$2 \times 2$ stiffness gives the same nodal forces as exact integration:
$`\mathbf{k}_e\mathbf{d}_e^{\ast} = \int \mathbf{B}^{\mathsf T}\boldsymbol{\sigma}_V b \mathrm{d}A`$.
**Proof.** The Q4 reproduces linear fields (its shape functions add up to 1
and reproduce $x$ and $z$, by (48)), so
$`\mathbf{B}\mathbf{d}_e^{\ast}`$ is the constant strain at every Gauss
point, and the rule evaluates
$`\sum_c \omega^{(c)}\mathbf{B}^{\mathsf T}\boldsymbol{\sigma}_V\det\mathbf{J} b`$
at its points. The entries of $`\mathbf{B}^{\mathsf T}\det\mathbf{J}`$ are
$\psi_{a,i}\det\mathbf{J}$, and by (49) with the adjugate in place of the
inverse,

```math
\psi_{a,1}\det\mathbf{J} = \frac{\partial\psi_a}{\partial\xi_1}J_{22} - \frac{\partial\psi_a}{\partial\xi_2}J_{21}, \qquad \psi_{a,2}\det\mathbf{J} = -\frac{\partial\psi_a}{\partial\xi_1}J_{12} + \frac{\partial\psi_a}{\partial\xi_2}J_{11}
```

On a bilinear element $\partial\psi_a/\partial\xi_1$ and $J_{i1}$ depend on
$\xi_2$ only, $\partial\psi_a/\partial\xi_2$ and $J_{i2}$ on $\xi_1$ only,
each linearly. Every product above is therefore of degree at most 1 in each
$\xi_i$, which the $2 \times 2$ rule integrates exactly. $\square$

Then, assembled, the force at an interior node is
$\int \psi_{a,j}\sigma_{ij} b \mathrm{d}A$ over the patch, which by the
divergence theorem is $\int \psi_a\sigma_{ij}m_j b \mathrm{d}s$ over its
boundary, zero for an interior node, whose $\psi_a$ vanishes there. So
$\mathbf{d}^{\ast}$ satisfies the free rows of (53) with no load, and since
$`\mathbf{K}_{ff}`$ is positive definite it is the solution. The T3 needs no
argument: its integrand is constant.

### The patch reactions

The patch's strain is $\varepsilon_{xx} = 10^{-3}$,
$\varepsilon_{zz} = 0.5 \cdot 10^{-3}$, $\gamma_{xz} = 10^{-3}$, and its
stress $\sigma_{xx} = 265.38$, $\sigma_{zz} = 184.62$, $\sigma_{xz} = 80.77$
MPa (worked out below). By the last section, the force on a held corner is
$\int \psi_a\sigma_{ij}m_j b \mathrm{d}s$ along the two edges that meet
there, and on each edge $\psi_a$ integrates to half the edge's length: half
of each adjacent edge's force $\sigma_{ij}m_j b\ell$. With $b = 0.05$ m:

- **Node 1**, $(0, 0)$: the top edge, $\ell = 0.24$ m,
  $\mathbf{m} = (0, -1)$, $\mathbf{t} = (-80.77, -184.62)$ MPa on
  $b\ell/2 = 0.006$ m²; the root edge, $\ell = 0.12$ m,
  $\mathbf{m} = (-1, 0)$, $\mathbf{t} = (-265.38, -80.77)$ MPa on
  $0.003$ m². In total $r_u = -484.6 - 796.2 = -1280.8$ kN and
  $r_w = -1107.7 - 242.3 = -1350.0$ kN.
- **Node 2**, $(0.24, 0)$: the top edge as before, $(-484.6, -1107.7)$ kN;
  the right edge, $\mathbf{m} = (1, 0)$, $\mathbf{t} = (265.38, 80.77)$ MPa
  on $0.003$ m², $(796.2, 242.3)$ kN. In total $r_u = 311.5$ kN and
  $r_w = -865.4$ kN.

Nodes 3 and 4 are their point reflections through the centre (3 opposite
1, 4 opposite 2), with every sign flipped, and the four
reactions add up to zero, as they must with no other load on the patch.
`make solve CASE=patch` prints $-1281$, $-1350$, $311.5$ and $-865.4$ kN.

### The exact fields

**Pure bending.** With $\chi = M/EI$, up to a rigid motion,

```math
u = \chi xz, \qquad w = -\frac{\chi x^2}{2} - \frac{\nu\chi z^2}{2}, \qquad \sigma_{xx} = \frac{Mz}{I}, \qquad \sigma_{zz} = \sigma_{xz} = 0
```

which has $u = w = \partial w/\partial x = 0$ at the root centroid.

**End shear** (Timoshenko and Goodier), with $G = \mu$ and the root
constant $c$:

```math
u = \frac{P}{EI}\left(\frac{x^2}{2} - Lx\right)z + \left(\frac{\nu P}{6EI} - \frac{P}{6GI}\right)z^3 + \left(\frac{Ph^2}{8GI} - c\right)z
```

```math
w = -\frac{\nu P}{2EI}(x - L)z^2 - \frac{P}{EI}\left(\frac{x^3}{6} - \frac{Lx^2}{2}\right) + cx
```

with $\sigma_{xx} = P(x - L)z/I$, $\sigma_{zz} = 0$ and
$\sigma_{xz} = (P/2I)(h^2/4 - z^2)$. **Check.** $\varepsilon_{xx} = u_{,x} = P(x - L)z/EI = \sigma_{xx}/E$;
$\varepsilon_{zz} = w_{,z} = -\nu P(x - L)z/EI = -\nu\sigma_{xx}/E$, the
Poisson contraction of $\sigma_{xx}$ alone; and

```math
\gamma_{xz} = u_{,z} + w_{,x} = \frac{P}{EI}\left(\frac{x^2}{2} - Lx\right) + \left(\frac{\nu P}{2EI} - \frac{P}{2GI}\right)z^2 + \frac{Ph^2}{8GI} - c - \frac{\nu P}{2EI}z^2 - \frac{P}{EI}\left(\frac{x^2}{2} - Lx\right) + c = \frac{P}{2GI}\left(\frac{h^2}{4} - z^2\right)
```

which is $\sigma_{xz}/G$. The stress satisfies (35) with no body force,
$\sigma_{xx,x} + \sigma_{xz,z} = Pz/I - Pz/I = 0$ and
$\sigma_{xz,x} + \sigma_{zz,z} = 0$; it vanishes on the top and bottom
faces, and the tip's $\sigma_{xz}$ integrates to
$\int \sigma_{xz}b \mathrm{d}z = (Pb/2I)(h^3/4 - h^3/12) = P$
(`make derive TOPIC=exact-end-shear`). The constant $c$ adds $-cz$ to $u$
and $cx$ to $w$: a rigid rotation, which changes no strain.

**The two root conditions.** At the root centroid $u = w = 0$ for every
$c$. Then $\partial w/\partial x = c$ there, so the axis is horizontal for
$c = 0$; and $\partial u/\partial z = Ph^2/(8GI) - c$, so the root section
is vertical there for $c = Ph^2/(8GI)$. At the tip,
$w(L, 0) = -(P/EI)(L^3/6 - L^3/2) + cL = PL^3/(3EI) + cL$, (59).

**Shifted to the supports.** The lab holds $u$ at both root corners and
$w$ at the bottom one (end shear; the end moment holds $w$ at the top
one). Before comparing nodes it adds the rigid motion (34) that makes the
exact field satisfy the same three conditions. For the end-shear case,
$L = h = 0.1$ m, that turns the field until the two root corners lie on one
vertical line, and moves the tip centre to $w = 0.006$ mm, against
Euler-Bernoulli's $PL^3/3EI = 0.00381$ mm.

### Locking with two rows

The README's (55) is for one row of elements: each element's strain is
$\chi$ times its own $z$. On the tour's $20 \times 2$ mesh each row is half
the depth, $\ell_z = h/2 = 0.05$ m, and with $\ell_x = 1/20$ m the
elements are square, $r = 1$, $\zeta(1) = 0.91/1.35 = 0.6741$.

Split the bending strain in a row centred on $\bar z = \mp h/4$ into a
mean and a rest: $\chi z = \chi\bar z + \chi(z - \bar z)$. The mean is a
uniform stretch or squeeze of the row, a constant strain, which the element
reproduces exactly, Poisson contraction included (the patch test). The rest
is each element's own pure bending, with curvature $\chi$ about its own
centre line, and it is this part that locks as in (55). The two parts store
no energy together: the cross term integrates an odd function of
$z - \bar z$ over the row. Their shares of the beam's energy go as
$\int z^2 \mathrm{d}z$:

```math
\int_{-h/2}^{h/2} z^2 \mathrm{d}z = \frac{h^3}{12}, \qquad 2\int_{-h/4}^{h/4} s^2 \mathrm{d}s = \frac{h^3}{48} = \frac14\cdot\frac{h^3}{12}
```

so the own bending is a quarter of the energy and the mean three quarters.
The quarter is stored $1/\zeta$ times over by the locked element, the rest
exactly, and as in step 14 the ratio of energies is the ratio of tip
deflections:

```math
\frac{w_h}{w} = \frac{1}{\tfrac34 + \tfrac14/\zeta(1)} = \frac{1}{0.75 + 0.3709} = 0.8922
```

The tour prints $-5.09804$ against $-5.71429$ mm, $0.89216$. With $n$ rows
the own-bending share is $1/n^2$, which is why the end-moment energy ladder
($10 \times 1$, $20 \times 2$, $40 \times 4$) rises with every refinement,
while refining one row only along the beam stops at
$\zeta \to 1 - \nu^2$.

### The locking energies

For one $\ell_x \times \ell_z$ element with the bilinear field
$u^h = \chi xz$, $w^h = 0$ (`make derive TOPIC=locking`), plane stress:

```math
U = \frac{Eb\chi^2\ell_x\ell_z^3}{24}, \qquad U_{\text{normal}} = \frac{Eb\chi^2\ell_x\ell_z^3}{24(1 - \nu^2)}, \qquad U_{\text{shear}} = \frac{Gb\chi^2\ell_x^3\ell_z}{24} = \frac{Eb\chi^2\ell_x^3\ell_z}{48(1 + \nu)}
```

The first is the beam's energy, $\tfrac12\int E\chi^2z^2 b \mathrm{d}A$;
the second is the same strain with $\varepsilon_{zz} = 0$, which plane
stress turns into $\sigma_{xx} = E\varepsilon_{xx}/(1 - \nu^2)$; the
third is $\tfrac12\int G(\chi x)^2 b \mathrm{d}A$. The ratio
$U/(U_{\text{normal}} + U_{\text{shear}})$ is

```math
\zeta = \frac{1}{\dfrac{1}{1 - \nu^2} + \dfrac{r^2}{2(1 + \nu)}} = \frac{1 - \nu^2}{1 + \tfrac12(1 - \nu)r^2}
```

(55), with $(1 - \nu^2)/(2(1 + \nu)) = (1 - \nu)/2$.

**Why energies give deflections.** For $u^h = \chi xz$, $w^h = 0$, the
nodal forces $`\mathbf{k}_e\mathbf{d}_e`$ have no $z$ components and equal
and opposite $x$ components at the corners, positive where $xz \gt 0$: a
couple, the shape of the consistent load of a linear end traction
(`make derive TOPIC=locking`, step 9). So under an end moment the element
takes this pattern, with some curvature $\chi^h$, plus a rigid motion. Its
energy at a curvature $\chi$ is quadratic in it,
$U^h(\chi) = \tfrac12(EI)^h\chi^2\ell_x$, and work balance gives
$M = (EI)^h\chi^h$; the beam has $U(\chi) = \tfrac12 EI\chi^2\ell_x$ and
$M = EI\chi$. At one $M$, $\chi^h/\chi = EI/(EI)^h = U(\chi)/U^h(\chi)$,
the two energies taken at the same curvature (step 10),
and the tip deflection $-\chi L^2/2$ of a row is proportional to the
curvature. So $\zeta$, the ratio of energies at equal curvature, is also
the ratio of tip deflections at equal moment.

## Gauss rules

| Rule | Points | Weights | Exact for | Used for |
| --- | --- | --- | --- | --- |
| triangle, 1 point | $(1/3, 1/3)$ | $1/2$ | total degree 1 | T3 stiffness |
| triangle, 3 points | $(1/6, 1/6)$, $(2/3, 1/6)$, $(1/6, 2/3)$ | $1/6$ each | total degree 2 | a test of the body load |
| square, $n \times n$ | $(\xi_k, \xi_m)$ from part 2's $n$-point rule | $\omega_k\omega_m$ | degree $2n - 1$ in each $\xi_i$ | Q4 stiffness ($2 \times 2$), error norms on squares ($4 \times 4$) |
| 1D, 3 points | part 2's | part 2's | degree 5 | edge loads (51) |
| 1D, 4 points | $\pm 0.339981$, $\pm 0.861136$ | $0.652145$, $0.347855$ | degree 7 | the $4 \times 4$ rules |
| triangle, collapsed $4 \times 4$ | the square's rule mapped onto the triangle (Duffy's map) | $\omega_k\omega_m$ times the map's Jacobian | total degree 6 | error norms on triangles |

The triangle rules come from exactness on the monomials,
$\int \xi_1^{p_1}\xi_2^{p_2} \mathrm{d}A = p_1!p_2!/(p_1 + p_2 + 2)!$ over
the reference triangle; the 4-point 1D rule from exactness on
$1, \xi, \dots, \xi^7$, as part 2's three
(`make derive TOPIC=gauss-4`); its points are the roots of
$35\xi^4 - 30\xi^2 + 3$. The collapsed rule maps
$(s, t) \in [-1, 1]^2$ to $\xi_1 = (1 + s)/2$,
$\xi_2 = (1 + t)(1 - s)/4$, with Jacobian $(1 - s)/8$: a monomial of total
degree up to 6 becomes a polynomial of degree at most 7 in $s$ and 6 in
$t$, which the $4 \times 4$ rule integrates exactly. Both norm rules are exact for the
lab's fields on its rectangles and straight-sided triangles.

**Edge loads.** Along an edge the two end nodes' shape functions are part
2's $\psi_{1,2} = (1 \mp \xi)/2$, with $\int \psi_1 \mathrm{d}\xi = 1$,
$\int \psi_1^2 \mathrm{d}\xi = 2/3$ and
$\int \psi_1\psi_2 \mathrm{d}\xi = 1/3$. A uniform $\bar t$ gives each node
$b\bar t\ell/2$; a linear one with end values $\bar t^1$, $\bar t^2$ gives
node 1 $b\ell(\bar t^1/3 + \bar t^2/6)$ (`make derive TOPIC=edge-load`).

## Worked numbers

The reference numbers are part 1's: $E = 210$ GPa, $\nu = 0.3$, a section
$b = 0.05$ m wide and $h = 0.1$ m deep,
$I = bh^3/12 = 4.167 \cdot 10^{-6}$ m⁴, $A = bh = 0.005$ m², $M = 10$ kN m
and $P = 10$ kN. `make solve` prints stiffness in $10^9$ N/m,
displacements in mm, stresses in MPa and forces in kN.

**Material constants.** By (38) and (39):

| Constant | Value |
| --- | --- |
| $\lambda = E\nu/((1 + \nu)(1 - 2\nu))$ | 121.15 GPa |
| $\mu = G = E/(2(1 + \nu))$ | 80.77 GPa |
| $\bar\lambda = 2\lambda\mu/(\lambda + 2\mu) = E\nu/(1 - \nu^2)$ | 69.23 GPa |
| $\bar\lambda + 2\mu = E/(1 - \nu^2)$, plane stress $D_{11}$ | 230.77 GPa |
| $\lambda + 2\mu$, plane strain $D_{11}$ | 282.69 GPa |

**The patch's stress.** The corner field $u = 10^{-3}(x + z/2)$,
$w = 10^{-3}(x + z)/2$ has $\varepsilon_{xx} = 10^{-3}$,
$\varepsilon_{zz} = 0.5 \cdot 10^{-3}$ and
$\gamma_{xz} = 0.5 \cdot 10^{-3} + 0.5 \cdot 10^{-3} = 10^{-3}$. Then

```math
\sigma_{xx} = 230.77(1 + 0.3 \cdot 0.5) = 265.38, \qquad \sigma_{zz} = 230.77(0.3 + 0.5) = 184.62, \qquad \sigma_{xz} = 80.77 \cdot 1 = 80.77
```

in MPa. The work product
$`\boldsymbol{\sigma}_V^{\mathsf T}\boldsymbol{\varepsilon}_V = 265.38 + 92.31 + 80.77 = 438.46`$
kJ/m³; counting $\sigma_{xz}\varepsilon_{xz}$ once, without the factor 2,
gives $398.08$, short by $40.38/438.46 = 9.2 \cdot 10^{-2}$, the value of
the last `notations` line.

**The right triangle.** For $(0, 0)$, $(0.1, 0)$, $(0, 0.1)$ m,
$A_e = 0.005$ m², and the first column of $\mathbf{B}$ is
$(-10, 0, -10)$ 1/m. Its diagonal entry is
$k_{11} = bA_e \cdot 100 \cdot (D_{11} + D_{33}) = 0.05 \cdot 0.005 \cdot 100 \cdot 311.54 \cdot 10^9 = 7.788 \cdot 10^9$
N/m $= 101250000000/13$ N/m, or $(3 - \nu)/4 = 0.675$ in units of
$Eb/(1 - \nu^2)$.

**The end moment's tip loads**, on the $20 \times 2$ mesh: nodes at
$z = -0.05$, $0$, $0.05$ m, $\sigma_{xx} = Mz/I = -120$, $0$, $120$ MPa,
edges of $\ell = 0.05$ m. The upper edge gives the top node
$0.05 \cdot 0.05 \cdot (-120/3 + 0/6)$ MN $= -0.1$ MN $= -100$ kN and the
middle one $0.05 \cdot 0.05 \cdot (-120/6)$ MN $= -50$ kN; the lower edge mirrors it. The
couple is $100 \cdot 0.1 = 10$ kN m $= M$.

**Part 1's beam**, $L = 1$ m:
$PL^3/(3EI) = 3.81$ mm and $PL/(GA) = 0.0248$ mm. The root condition
$c = Ph^2/(8IG)$ adds $cL = 3PL/(2GA) = 0.0371$ mm, part 1's Timoshenko
beam $PL/(\kappa GA) = 1.2PL/(GA) = 0.0297$ mm.

**The deep cantilever**, $L = h = 0.1$ m: Euler-Bernoulli's tip deflection
is $PL^3/(3EI) = 0.00381$ mm; the exact one, shifted to the lab's supports,
is $0.006$ mm.
