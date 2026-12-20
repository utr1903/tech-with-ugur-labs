# Computational mechanics from zero, part 3: plane elasticity with finite elements

In this lab I move the finite element method from a bar to a plane: a
cantilever cut out of part 1's steel section, loaded in its own plane, and a
small patch of crooked elements. The displacement becomes a vector, strain
and stress become tensors, and the elasticity law a tensor of fourth order,
each written three ways (with indices, as tensors, and as the Voigt matrices
a program uses) and computed all three ways. The weak form follows by the
divergence theorem, and two elements are built from nothing: the three-node
triangle in closed form, and the four-node quadrilateral through its
mapping, its Jacobian, the chain rule and 2D Gauss rules. Three problems with
exact solutions measure both, and one shows the quadrilateral locking in
bending by exactly the amount a formula, derived first, predicts.

This is part 3 of the series "Computational mechanics from zero". Part 1,
"bars and beams solved exactly"
([lab-bar-beam-exact-solutions](../lab-bar-beam-exact-solutions/README.md)),
derived the beam theories this lab is measured against; part 2, "finite
elements on a bar"
([lab-bar-finite-elements](../lab-bar-finite-elements/README.md)), built the
finite element method in one dimension: weak form, Galerkin, Gauss rules,
assembly, supports and a hand-written Cholesky solver. This lab uses all of
it and repeats none of the proofs, so part 2 is the place to start if a step
here feels quick.

> Companion post: [Computational mechanics from zero, part 3: plane elasticity with finite elements](https://techwithugur.dev/posts/plane-elasticity-finite-elements/)

## A change of plan

Part 2 ended by announcing beams for part 3: Hermite shape functions for the
Euler-Bernoulli beam, and the Timoshenko beam with its shear locking. I
changed my mind. Hermite cubics reproduce Euler-Bernoulli theory exactly at
the nodes, which is a fine result and a short one: the mathematics is part
2's with a second derivative in place of the first. Moving up a dimension is
where the mathematics changes, from numbers to vectors and tensors, from an
interval to an area that has to be mapped, from one rigid motion to three.
And shear locking, the effect beams would have shown, appears here anyway:
the four-node element bending in the 2D cantilever locks, and step 14
derives by how much before the lab measures it.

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
| `make solve` | Solve one case: `make solve CASE=<name> [ELEMENT=<t3\|q4>] [MESH=<nx>x<nz>]` |
| `make converge` | Measure the error slopes on nested meshes |
| `make locking` | Measure shear locking against the formula |
| `make check` | Run every check |
| `make figures` | Draw the lecture's figures |
| `make e2e` | Run every step from a clean build and verify it (several minutes) |
| `make test` | Run the quality gate |
| `make clean` | Stop the lab; delete its output and both lab images |

Without a name, `make derive` lists the 23 topics and `make solve` the three
cases. `make solve` uses the four-node element unless `ELEMENT=t3` is given,
and each cantilever's own mesh unless `MESH` is: `20x2` cells for
`cantilever-end-moment`, `4x4` for `cantilever-end-shear`. The patch mesh is
fixed. A mesh may have at most 1300 degrees of freedom,
$2(n_x + 1)(n_z + 1)$ for $n_x \times n_z$ cells: the Cholesky solver is
part 2's plain Python loop, and at the cap a solve takes about a minute on
my machine.

## The lecture

Every step is a Make target that runs in a container. Make prints the
`docker compose` command before it runs it. Every output below is pasted from
one session on my machine, run in the order of this README on a machine
without the lab's image; long outputs are shortened, and every cut is marked
with `...` and said in the text (the check lines use `…` themselves, for a
range of meshes). The lab uses no randomness, and the only clock is the
solve time that `make solve` and `make converge` print: those lines will
differ on your machine, everything else will not.

**Notation.** The symbols follow the series' notation table, extended here
without changing a row; the whole table, the sign conventions and the
translation between the three notations are in [MATHS.md](MATHS.md). Part
1's $\sigma$, $\varepsilon$ and $\gamma$ are now the components
$\sigma_{xx}$, $\varepsilon_{xx}$ and $\gamma_{xz}$ of a tensor: the same
quantities, one entry each. Several usual letters were taken by parts 1 and
2, so this part uses others: $\chi$ for a curvature ($\kappa$ is the shear
correction factor), $\mathbf{m}$ for the outward normal ($n$ counts Gauss
points), $(c)$ to number the points of a 2D rule ($g$ is gravity, $k$ an
index), $p_1, p_2$ for the exponents of a monomial, $\zeta$ for the locking
ratio ($\rho$ is the density), $\beta_i$ for the body force ($b$ is the
width), $\ell_x$, $\ell_z$, $\ell_{\max}$ for element sizes ($h$ is the
section height), and $\mathcal{B}$, $\partial\mathcal{B}$ for the body and
its boundary ($\Omega$ and $\Gamma$ are taken). A node number is written
*above*: $x^a$ is the $x$ of node $a$, $x^2$ the $x$ of node 2, never a
square. Part 1 numbered its equations (1) to (13) and part 2 (14) to (32);
this lab's are (33) to (59), and the code quotes them.

### Before step 1: build the lab and take the tour

```bash
make up
```

`make up` builds the one image every step runs in and takes the tour: every
case with both elements on its default mesh, a few nodes against the exact
field, and that case's lines of `make check` (step 17). What you should see
(Docker's build output, the patch, the end-shear cantilever and every check
line cut):

```text
docker compose --profile steps build lab
...
 plane-fe:local  Built
docker compose --profile steps run --rm lab app tour
...

cantilever-end-moment: pure bending, L = 1 m
--------------------------------------------
cantilever-end-moment, q4: nodes against the exact field
  node 21 (x = 1 m, z = -0.05 m) [mm]: u_h = -0.509804, u = -0.571429; w_h = -5.09804, w = -5.71429
  node 42 (x = 1 m, z = 0 m) [mm]: u_h = 1.22639e-14, u = 0; w_h = -5.09422, w = -5.71
  node 63 (x = 1 m, z = 0.05 m) [mm]: u_h = 0.509804, u = 0.571429; w_h = -5.09804, w = -5.71429
...

cantilever-end-moment, t3: nodes against the exact field
  node 21 (x = 1 m, z = -0.05 m) [mm]: u_h = -0.309434, u = -0.571429; w_h = -3.10356, w = -5.71429
  node 42 (x = 1 m, z = 0 m) [mm]: u_h = 0.0015189, u = 0; w_h = -3.09634, w = -5.71
  node 63 (x = 1 m, z = 0.05 m) [mm]: u_h = 0.309434, u = 0.571429; w_h = -3.09434, w = -5.71429
...

the link to part 1:
  link: part 1 beam, L = 1 m: |w(L, 0) - part 1 Euler-Bernoulli w(L)| / w(L), c = 0 = 1.1e-16 (limit 1e-10)
  link: part 1 beam, L = 1 m: shear term of w(L, 0) / (P L / (G A)), c = 0 = 0.0e+00 (limit 0, ±1e-10)
  link: part 1 beam, L = 1 m: shear term of w(L, 0) / (P L / (G A)), c = P h^2 / (8 I G) = 1.5 (limit 1.5, ±1e-10 relative)
  link: part 1 beam, L = 1 m: part 1 Timoshenko: (w(L) - Euler-Bernoulli w(L)) / (P L / (G A)) = 1.2 (limit 1/kappa = 1.2 (kappa = 5/6), ±1e-10 relative)

The rates, the energy ladders and locking: run `make check`.
```

The cut patch comes out exact at every node, on a mesh of deliberately
crooked elements (step 12). The end-moment cantilever does not: its tip
deflection is
$-5.098$ mm against an exact $-5.714$ mm with four-node elements, 89 per
cent, and $-3.10$ mm with triangles, 54 per cent, although the mesh has 20
elements along the beam. That is shear locking, and by step 14 the 89 per
cent is a number we can predict. The link lines at the end tie the plane
solution to part 1's beams (step 16).

### Step 1: three notations

In a plane, a small square of material can stretch along $x$, stretch
along $z$, and change its right angle: strain needs three numbers, and so
does stress. The literature writes them three ways, often on one page:

- **Index notation.** Coordinates $x_1 = x$, $x_2 = z$; displacements
  $u_1 = u$, $u_2 = w$. Latin indices $i, j, k, l$ take the values 1 and 2,
  and a repeated index is summed: $\sigma_{ij}m_j$ means
  $\sigma_{i1}m_1 + \sigma_{i2}m_2$. A comma is a derivative,
  $u_{i,j} = \partial u_i/\partial x_j$, and $\delta_{ij}$ is 1 for $i = j$
  and 0 otherwise. Every formula is a statement about components.
- **Tensor notation.** The same objects without indices: the displacement
  $\mathbf{u}$, the strain $\boldsymbol{\varepsilon}$ and the stress
  $\boldsymbol{\sigma}$ as $2 \times 2$ symmetric matrices, the elasticity
  tensor $\mathbb{D}$, and $\mathbb{D} : \boldsymbol{\varepsilon}$ for its
  action. Short, and closest to the physics.
- **Voigt notation.** The symmetric tensors flattened to columns of three,
  $`\boldsymbol{\varepsilon}_V = [\varepsilon_{xx}, \varepsilon_{zz}, \gamma_{xz}]^{\mathsf T}`$
  and $`\boldsymbol{\sigma}_V = [\sigma_{xx}, \sigma_{zz}, \sigma_{xz}]^{\mathsf T}`$,
  and the elasticity law a $3 \times 3$ matrix $\mathbf{D}$. This is the
  form a program uses, and the form with a trap in it: the third strain
  entry is the engineering shear strain $\gamma_{xz} = 2\varepsilon_{xz}$
  (part 1's $\gamma$), the stress entry carries no such factor.

![Three panels showing one strain field, from the displacement gradient u_1,1 = 2, u_1,2 = 1, u_2,1 = 5, u_2,2 = -1 (all times 10^-3). Left, index notation: eps_11 = 2, eps_12 = 3, eps_21 = 3, eps_22 = -1, with eps_ij = (u_i,j + u_j,i)/2. Middle, tensor notation: the symmetric 2 by 2 matrix with 2 and -1 on the diagonal and 3 off it. Right, Voigt notation: the column 2, -1, 6 labelled eps_xx, eps_zz, gamma_xz, the 6 boxed with gamma_xz = 2 eps_xz = 2 times 3; below, the stress column sigma_xx, sigma_zz, sigma_xz has no factor 2](images/notations.svg)

The figure is one strain field three ways; the boxed 6 is the factor 2. A
short translation table, the full one in
[MATHS.md](MATHS.md#three-notations-one-table):

| Quantity | Index | Tensor | Voigt |
| --- | --- | --- | --- |
| strain | $\varepsilon_{ij}$ | $\boldsymbol{\varepsilon}$ | $`\boldsymbol{\varepsilon}_V`$, with $\gamma_{xz} = 2\varepsilon_{xz}$ |
| stress | $\sigma_{ij}$ | $\boldsymbol{\sigma}$ | $`\boldsymbol{\sigma}_V`$ |
| elasticity law | $\sigma_{ij} = D_{ijkl}\varepsilon_{kl}$ | $\boldsymbol{\sigma} = \mathbb{D} : \boldsymbol{\varepsilon}$ | $`\boldsymbol{\sigma}_V = \mathbf{D}\boldsymbol{\varepsilon}_V`$ |
| work product | $\sigma_{ij}\varepsilon_{ij}$ | $\boldsymbol{\sigma} : \boldsymbol{\varepsilon}$ | $`\boldsymbol{\sigma}_V^{\mathsf T}\boldsymbol{\varepsilon}_V`$ |
| element stiffness | $k_{aibk}$ | (see step 6) | $`\mathbf{k}_e`$ |

`src/app/numeric/tensors.py` computes stress and element stiffness all
three ways: with `numpy.einsum`, whose subscripts read like the formula
(`"ijkl,kl->ij"` is $D_{ijkl}\varepsilon_{kl}$), on $2 \times 2$ arrays, and
in the plain loops the solver uses. Step 17 compares them.

### Step 2: strain and the rigid-body motions

**Strain.** The displacement gradient $u_{i,j}$ holds four numbers. Its
symmetric part is the strain; its antisymmetric part,
$\tfrac12(u_{2,1} - u_{1,2})$, is a small rotation, which stretches nothing:

```math
\varepsilon_{ij} = \tfrac12(u_{i,j} + u_{j,i}), \qquad \boldsymbol{\varepsilon} = \tfrac12(\nabla\mathbf{u} + \nabla\mathbf{u}^{\mathsf T}), \qquad \boldsymbol{\varepsilon}_V = \mathbf{S}\mathbf{u} \qquad (33)
```

In components, $\varepsilon_{xx} = \partial u/\partial x$,
$\varepsilon_{zz} = \partial w/\partial z$ and
$\gamma_{xz} = 2\varepsilon_{xz} = \partial u/\partial z + \partial w/\partial x$,
and the strain operator $\mathbf{S}$ is the matrix of derivatives that
produces them:

```math
\mathbf{S} = \begin{bmatrix} \partial/\partial x & 0 \\ 0 & \partial/\partial z \\ \partial/\partial z & \partial/\partial x \end{bmatrix}
```

**The rigid-body motions.** Two translations and a small rotation:

```math
u_1 = \tau_1 - \theta x_2, \qquad u_2 = \tau_2 + \theta x_1 \qquad (34)
```

**Claim.** On a connected body, a displacement field has zero strain
everywhere if and only if it is a rigid-body motion (34). **Proof.** (34) has
$u_{1,1} = u_{2,2} = 0$ and $u_{1,2} + u_{2,1} = -\theta + \theta = 0$, so
its strain is zero. For the converse, every second derivative of $u$ is a
combination of first derivatives of $\varepsilon$:

```math
u_{i,jk} = \varepsilon_{ij,k} + \varepsilon_{ik,j} - \varepsilon_{jk,i}
```

which is checked by writing out the right-hand side with (33),

```math
\tfrac12(u_{i,jk} + u_{j,ik}) + \tfrac12(u_{i,kj} + u_{k,ij}) - \tfrac12(u_{j,ki} + u_{k,ji})
```

where, since the order of differentiation does not matter, everything but
$u_{i,jk}$ cancels. With $\varepsilon = 0$ every
second derivative vanishes, so $u$ is linear:
$u_i = a_i + b_{ij}x_j$. Its strain is the symmetric part of $b_{ij}$,
which must be zero: $b_{11} = b_{22} = 0$ and $b_{12} = -b_{21}$. Call
$b_{21} = \theta$ and $a_i = \tau_i$, and this is (34). $\square$

`make derive TOPIC=rigid-body` does the same in SymPy. In 1D the only
motion without strain was a shift; here there are three, and step 11 needs
three supports to stop them. The rotation is small: (33) is the linearised
strain.

### Step 3: equilibrium, and why the stress is symmetric

**Stress.** Cut the body by a small face whose outward normal points along
$+x_j$. The force per unit area that the outside material exerts on it, in
direction $x_i$, is $\sigma_{ij}$. Tension is positive, and on a $+x$ face
the shear points along $+z$ when it is positive, which makes part 1's shear
force and moment $V = \int \sigma_{xz} b \mathrm{d}z$ and
$M = \int \sigma_{xx} z b \mathrm{d}z$, sagging positive. The lab's $z$
points down, as in part 1, and every figure draws it so:

![A square element with x to the right and z pointing down. sigma_xx pulls outwards on the left and right faces, sigma_zz on the top and bottom faces. On the right face sigma_xz points down, on the left face up; on the bottom face sigma_zx points right, on the top face left; caption: tension positive, sigma_xz on the +x face points along +z (down)](images/stress-element.svg)

**Equilibrium.** Take a small rectangle $\mathrm{d}x \times \mathrm{d}z$ of
thickness $b$ with a body force $\beta_i$ per unit volume. The forces along
$x$ are the change of $\sigma_{xx}$ across $\mathrm{d}x$ times the face
$b\mathrm{d}z$, the change of $\sigma_{xz}$ across $\mathrm{d}z$ times the
face $b\mathrm{d}x$, and $\beta_x b\mathrm{d}x\mathrm{d}z$. Divide by the
volume and let it shrink, and do the same along $z$:

```math
\sigma_{ij,j} + \beta_i = 0, \qquad \sigma_{ij} = \sigma_{ji} \qquad (35)
```

**Claim.** $\sigma_{xz} = \sigma_{zx}$. **Proof.** Take moments about the
centre of the rectangle. The normal stresses and the body force act through
the centre, up to terms that are smaller by a further factor
$\mathrm{d}x$ or $\mathrm{d}z$. The shear forces on the two $x$ faces,
$\sigma_{zx} b\mathrm{d}z$ each, form a couple with lever arm
$\mathrm{d}x$; the shear forces on the two $z$ faces,
$\sigma_{xz} b\mathrm{d}x$ each, a couple of the opposite sense with lever arm
$\mathrm{d}z$. Their sum,
$(\sigma_{zx} - \sigma_{xz}) b\mathrm{d}x\mathrm{d}z$, must vanish faster
than the volume, which leaves $\sigma_{zx} = \sigma_{xz}$. $\square$

So the figure's $\sigma_{xz}$ and $\sigma_{zx}$ are one number
(`make derive TOPIC=equilibrium` does both balances in SymPy).

**Traction.** On the boundary, with outward unit normal $\mathbf{m}$, the
force per unit area is the traction

```math
t_i = \sigma_{ij}m_j \qquad (36)
```

A small triangle cut off at the boundary, balanced as it shrinks, gives
(36) ([MATHS.md](MATHS.md#traction-from-a-small-triangle)). On the free
end of a cantilever, $\mathbf{m} = (1, 0)$ and
$\mathbf{t} = (\sigma_{xx}, \sigma_{xz})$; on its root,
$\mathbf{m} = (-1, 0)$ and the signs flip.

### Step 4: the elasticity law, plane stress and plane strain

**Isotropic elasticity.** A linear law that treats every direction alike
has two constants, Lamé's $\lambda$ and $\mu$:

```math
\sigma_{ij} = D_{ijkl}\varepsilon_{kl}, \qquad D_{ijkl} = \lambda\delta_{ij}\delta_{kl} + \mu(\delta_{ik}\delta_{jl} + \delta_{il}\delta_{jk}), \qquad \boldsymbol{\sigma} = \mathbb{D} : \boldsymbol{\varepsilon} \qquad (37)
```

```math
\lambda = \frac{E\nu}{(1 + \nu)(1 - 2\nu)}, \qquad \mu = \frac{E}{2(1 + \nu)} \qquad (38)
```

Written out,
$\sigma_{ij} = \lambda\varepsilon_{kk}\delta_{ij} + 2\mu\varepsilon_{ij}$:
$\mu$ is part 1's shear modulus $G$. $D_{ijkl}$ has
the *minor symmetries* $D_{ijkl} = D_{jikl} = D_{ijlk}$, because stress and
strain are symmetric, and the *major symmetry* $D_{ijkl} = D_{klij}$, which
makes the stiffness matrix symmetric in step 6. For part 1's steel,
$E = 210$ GPa and $\nu = 0.3$: $\lambda = 121.15$ GPa and
$\mu = G = 80.77$ GPa.

**Plane stress.** The lab's cantilever is a slice of thickness $b$, loaded
in its plane, with free faces front and back. The stress across the
thickness, $\sigma_{yy}$, is zero there and, for a thin slice, taken to be
zero throughout; the thickness strain $\varepsilon_{yy}$ is whatever makes
it so. `make derive TOPIC=plane-stress` eliminates it (step 1, the
out-of-plane stress; 3 and 5, the full in-plane law and the check that the
2D law reproduces it; and 7, the matrix in $E$ and $\nu$, cut):

```bash
make derive TOPIC=plane-stress
```

```text
docker compose --profile steps run --rm lab app derive plane-stress 
Plane stress
============

...

2. Plane stress: sigma_yy = 0
  The thickness contracts freely; eps_yy follows from the in-plane strain.
         λ⋅(-εₓₓ - ε_zz)
  ε_yy = ───────────────
             λ + 2⋅μ    

...

4. lambda becomes lambda-bar
  The coefficient of eps_zz in sigma_xx plays the part of lambda.
        ∂                  
  λ̄ = ─────(σₓₓ(εₓₓ, ε_zz))
      ∂ε_zz                
       2⋅λ⋅μ 
  λ̄ = ───────
      λ + 2⋅μ

...

6. The plane-stress matrix (39)
  The 2D isotropic matrix, lambda-bar in place of lambda.
  ⎡σₓₓ ⎤   ⎡λ̄ + 2⋅μ     λ̄     0⎤ ⎡εₓₓ ⎤
  ⎢    ⎥   ⎢                   ⎥ ⎢    ⎥
  ⎢σ_zz⎥ = ⎢   λ̄     λ̄ + 2⋅μ  0⎥⋅⎢ε_zz⎥
  ⎢    ⎥   ⎢                   ⎥ ⎢    ⎥
  ⎣σ_xz⎦   ⎣   0        0     μ⎦ ⎣γ_xz⎦
```

So plane stress is the 2D isotropic law with $\lambda$ replaced by
$\bar\lambda = 2\lambda\mu/(\lambda + 2\mu)$:

```math
\mathbf{D} = \begin{bmatrix} \bar\lambda + 2\mu & \bar\lambda & 0 \\ \bar\lambda & \bar\lambda + 2\mu & 0 \\ 0 & 0 & \mu \end{bmatrix} = \frac{E}{1 - \nu^2}\begin{bmatrix} 1 & \nu & 0 \\ \nu & 1 & 0 \\ 0 & 0 & \frac{1 - \nu}{2} \end{bmatrix}, \qquad \bar\lambda = \frac{2\lambda\mu}{\lambda + 2\mu} \qquad (39)
```

For steel, $\bar\lambda = 69.23$ GPa and
$\bar\lambda + 2\mu = E/(1 - \nu^2) = 230.77$ GPa. **Plane strain**, a long body whose thickness
cannot change ($\varepsilon_{yy} = 0$), keeps $\lambda$
(`make derive TOPIC=plane-strain`):

```math
\mathbf{D} = \begin{bmatrix} \lambda + 2\mu & \lambda & 0 \\ \lambda & \lambda + 2\mu & 0 \\ 0 & 0 & \mu \end{bmatrix} = \frac{E}{(1 + \nu)(1 - 2\nu)}\begin{bmatrix} 1 - \nu & \nu & 0 \\ \nu & 1 - \nu & 0 \\ 0 & 0 & \frac{1 - 2\nu}{2} \end{bmatrix} \qquad (40)
```

with $\lambda + 2\mu = 282.69$ GPa for steel, stiffer than plane stress.
No case uses plane strain; it is derived and tested.

**The factor 2.** In Voigt form the law and the work product are

```math
\boldsymbol{\sigma}_V = \mathbf{D}\boldsymbol{\varepsilon}_V, \qquad \boldsymbol{\sigma}_V^{\mathsf T}\boldsymbol{\varepsilon}_V = \sigma_{ij}\varepsilon_{ij} \qquad (41)
```

**Claim.** The second equation holds because the strain column carries
$\gamma_{xz} = 2\varepsilon_{xz}$, and fails without it. **Proof.** The
double sum has four terms, and the shear pair appears twice:
$\sigma_{ij}\varepsilon_{ij} = \sigma_{xx}\varepsilon_{xx} + \sigma_{zz}\varepsilon_{zz} + 2\sigma_{xz}\varepsilon_{xz}$,
using $\sigma_{zx}\varepsilon_{zx} = \sigma_{xz}\varepsilon_{xz}$. The
Voigt product has three terms, the last
$\sigma_{xz}\gamma_{xz} = 2\sigma_{xz}\varepsilon_{xz}$. With $\varepsilon_{xz}$ in the column
instead, the product misses $\sigma_{xz}\varepsilon_{xz}$. $\square$

That is also why the shear entry of (39) is $\mu$ and not $2\mu$:
$\sigma_{xz} = \mu\gamma_{xz} = 2\mu\varepsilon_{xz}$. **Worked numbers.**
The patch of step 12 has the uniform strain $\varepsilon_{xx} = 10^{-3}$,
$\varepsilon_{zz} = 0.5 \cdot 10^{-3}$, $\gamma_{xz} = 10^{-3}$. By (39),
$\sigma_{xx} = 230.77 \cdot (1 + 0.3 \cdot 0.5)$ MPa $= 265.4$ MPa,
$\sigma_{zz} = 230.77 \cdot (0.3 + 0.5)$ MPa $= 184.6$ MPa and
$\sigma_{xz} = 80.77$ MPa. Then
$`\boldsymbol{\sigma}_V^{\mathsf T}\boldsymbol{\varepsilon}_V = 265.4 + 92.3 + 80.8 = 438.5`$
kJ/m³, and without the factor 2 the shear term halves to 40.4 and the
product is 9.2 per cent short: the `9.2e-02` of step 17's `notations`
line.

### Step 5: the weak form

**The idea is part 2's.** Multiply equilibrium (35) by a test field
$v_i$, a virtual displacement that is zero where $u_i$ is prescribed,
integrate over the body $\mathcal{B}$ with thickness $b$, and move one
derivative from the stress onto $v_i$. In 1D that was integration by parts;
in 2D it is the product rule and the divergence theorem.

**Product rule.**
$`v_i\sigma_{ij,j} = (v_i\sigma_{ij})_{,j} - v_{i,j}\sigma_{ij}`$.
**Divergence theorem.** For any field $g_j$,
$\int_{\mathcal{B}} g_{j,j} \mathrm{d}A = \int_{\partial\mathcal{B}} g_jm_j \mathrm{d}s$.
On a rectangle this is the fundamental theorem of calculus once in each
direction,
$\int\int \partial g_x/\partial x \mathrm{d}x\mathrm{d}z = \int (g_x(L, z) - g_x(0, z)) \mathrm{d}z$,
with $m_x = +1$ on the right edge and $-1$ on the left;
`make derive TOPIC=weak-form` does exactly that, term by term. With
$g_j = v_i\sigma_{ij}$ the boundary term is $v_i\sigma_{ij}m_j = v_it_i$
by (36). **Symmetry.** In $v_{i,j}\sigma_{ij}$ only the symmetric part of
$v_{i,j}$ survives against the symmetric $\sigma_{ij}$, and that part is
$\varepsilon_{ij}(\mathbf{v})$. With $\sigma_{ij} = D_{ijkl}\varepsilon_{kl}$
and $t_i = \bar t_i$ where a traction is prescribed:

```math
a(\mathbf{u}, \mathbf{v}) = \int_{\mathcal{B}} \varepsilon_{ij}(\mathbf{v}) D_{ijkl}\varepsilon_{kl}(\mathbf{u}) b \mathrm{d}A, \qquad F(\mathbf{v}) = \int_{\mathcal{B}} v_i\beta_i b \mathrm{d}A + \int_{\partial\mathcal{B}} v_i\bar t_i b \mathrm{d}s \qquad (42)
```

and the weak form is part 2's (14),
$a(\mathbf{u}, \mathbf{v}) = F(\mathbf{v})$ for every admissible
$\mathbf{v}$. Prescribed displacements
are essential (imposed on $\mathbf{u}$, so $\mathbf{v} = \mathbf{0}$
there), tractions natural (they enter through $F$), as in part 2.

**What carries over.** $a$ is bilinear, and symmetric by the major symmetry
of $D_{ijkl}$; $F$ is linear. Part 2's proofs used nothing else, so they
hold word for word, and I quote them: virtual work (14), minimum potential
energy (16), best approximation (28) and the energy bound (29). **What is
new** is the positive part.
$`a(\mathbf{v}, \mathbf{v}) = \int \boldsymbol{\varepsilon}_V^{\mathsf T}\mathbf{D}\boldsymbol{\varepsilon}_V b \mathrm{d}A`$
with $\mathbf{D}$ positive definite (for $E \gt 0$ and
$-1 \lt \nu \lt 1/2$), so it is zero only when the strain is zero
everywhere, which by step 2 means a rigid-body motion. In 1D that was a
constant; here it is a three-parameter family.

### Step 6: Galerkin's idea, and the B matrix

**Discretise.** Each component of the displacement is interpolated with the
same shape functions, and node $a$ carries two numbers, $d_{a1}$ (its $u$)
and $d_{a2}$ (its $w$):

```math
u_i^h = \sum_a \psi_a d_{ai}, \qquad \boldsymbol{\varepsilon}_V = \mathbf{B}\mathbf{d}_e \qquad (43)
```

The superscript $h$ marks the finite element field (part 2's $u_h$; the
subscript is an index now). $`\mathbf{d}_e = [d_{11}, d_{12}, d_{21}, d_{22}, \dots]^{\mathsf T}`$
lists an element's nodal values, $u$ then $w$ for each node, and
$`\mathbf{u}^h = \boldsymbol{\Psi}\mathbf{d}_e`$ with
$\boldsymbol{\Psi}$ the $2 \times 2n_a$ matrix that puts $\psi_a$ under
both of node $a$'s entries. Applying $\mathbf{S}$ of (33) gives
$\mathbf{B}$, one $3 \times 2$ block per node, with
$\psi_{a,i} = \partial\psi_a/\partial x_i$:

![The B matrix of a four-node element: three rows, eps_xx, eps_zz and gamma_xz, and eight columns, d_11, d_12 for node 1 up to d_41, d_42 for node 4, in four coloured blocks. Each block is psi_a,1 and 0 in the first row, 0 and psi_a,2 in the second, psi_a,2 and psi_a,1 in the third; caption: the third row is gamma_xz = u_,z + w_,x, the factor 2 of eps_xz](images/b-matrix.svg)

**The element stiffness.** Galerkin's step is part 2's (17) with vectors:
test with each shape function in each direction. The element's share of
$a(\cdot,\cdot)$, in Voigt and in index form:

```math
\mathbf{k}_e = \int \mathbf{B}^{\mathsf T}\mathbf{D}\mathbf{B} b \mathrm{d}A, \qquad k_{aibk} = \int \psi_{a,j}D_{ijkl}\psi_{b,l} b \mathrm{d}A \qquad (44)
```

$k_{aibk}$ is the force along $x_i$ at node $a$ per unit displacement along
$x_k$ at node $b$; it is (42) with a shape function in one direction on
each side ([MATHS.md](MATHS.md#the-stiffness-in-index-and-tensor-form)).
Put (37) in, with $\bar\lambda$ for plane stress, and the delta products
pick out the **tensor form**:

```math
k_{aibk} = \int \bigl(\bar\lambda\psi_{a,i}\psi_{b,k} + \mu(\delta_{ik}\psi_{a,j}\psi_{b,j} + \psi_{a,k}\psi_{b,i})\bigr) b \mathrm{d}A
```

All three are the same numbers in a different order: $k_{aibk}$ sits in row
$2a - 1 + (i - 1)$ and column $2b - 1 + (k - 1)$ of $`\mathbf{k}_e`$ (the
code counts from 0: node $a$'s $u$ and $w$ are entries $2a$ and $2a + 1$).
Assembly is part 2's (24), now two entries per node.

### Step 7: the three-node triangle (T3)

**Shape functions.** On the reference triangle with corners $(0, 0)$,
$(1, 0)$, $(0, 1)$ in $(\xi_1, \xi_2)$, each linear function that is 1 at
its own corner and 0 at the others:

```math
\psi_1 = 1 - \xi_1 - \xi_2, \qquad \psi_2 = \xi_1, \qquad \psi_3 = \xi_2 \qquad (45)
```

(`make derive TOPIC=shape-t3`). They add up to 1 and reproduce every linear
field, so the rigid motions (34) are in the element space. The map
$x_i = \sum_a \psi_a x_i^a$ is affine, so $\mathbf{J}$, the gradients and
$\mathbf{B}$ are constant on the element. That gives the element its other
name, the constant-strain triangle, and the stiffness integral is the
integrand times the area:

```math
\mathbf{k}_e = \mathbf{B}^{\mathsf T}\mathbf{D}\mathbf{B} b A_e \qquad (46)
```

`make derive TOPIC=stiffness-t3` builds it for symbolic node coordinates and
then for the right triangle $(0, 0)$, $(0.1, 0)$, $(0, 0.1)$ m (steps 1 to
5, the Jacobian, the constant $\mathbf{B}$, the general $`\mathbf{k}_e`$,
the triangle's $\mathbf{B}$ and its stiffness in units of
$Eb/(1 - \nu^2)$, cut; this is the last step):

```bash
make derive TOPIC=stiffness-t3
```

```text
docker compose --profile steps run --rm lab app derive stiffness-t3 
Stiffness matrix of the three-node triangle
===========================================

...

6. With E = 210 GPa, nu = 3/10, b = 1/20 m
  Exact rationals, in N/m.
       ⎡101250000000                  -75000000000   -26250000000   -26250000000   -22500000000 ⎤
       ⎢────────────    3750000000    ─────────────  ─────────────  ─────────────  ─────────────⎥
       ⎢     13                            13             13             13             13      ⎥
       ⎢                                                                                        ⎥
       ⎢               101250000000   -22500000000   -26250000000   -26250000000   -75000000000 ⎥
       ⎢ 3750000000    ────────────   ─────────────  ─────────────  ─────────────  ─────────────⎥
       ⎢                    13             13             13             13             13      ⎥
       ⎢                                                                                        ⎥
       ⎢-75000000000   -22500000000    75000000000                                  22500000000 ⎥
       ⎢─────────────  ─────────────   ───────────         0              0         ─────────── ⎥
       ⎢     13             13             13                                           13      ⎥
  kₑ = ⎢                                                                                        ⎥
       ⎢-26250000000   -26250000000                   26250000000    26250000000                ⎥
       ⎢─────────────  ─────────────        0         ───────────    ───────────         0      ⎥
       ⎢     13             13                            13             13                     ⎥
       ⎢                                                                                        ⎥
       ⎢-26250000000   -26250000000                   26250000000    26250000000                ⎥
       ⎢─────────────  ─────────────        0         ───────────    ───────────         0      ⎥
       ⎢     13             13                            13             13                     ⎥
       ⎢                                                                                        ⎥
       ⎢-22500000000   -75000000000    22500000000                                  75000000000 ⎥
       ⎢─────────────  ─────────────   ───────────         0              0         ─────────── ⎥
       ⎣     13             13             13                                           13      ⎦
```

**By hand.** $\det\mathbf{J} = 2A_e$ and each gradient is a coordinate
difference over $2A_e$. For this triangle $A_e = 0.005$ m² and the first
column of $\mathbf{B}$ is $(\psi_{1,x}, 0, \psi_{1,z}) = (-10, 0, -10)$
1/m. Then
$k_{11} = bA_e \cdot 100(D_{11} + D_{33}) = 0.05 \cdot 0.005 \cdot 100 \cdot (230.77 + 80.77) \cdot 10^9$
N/m $= 7.788 \cdot 10^9$ N/m, which is
$101250000000/13$. In units of $Eb/(1 - \nu^2) = 11.54 \cdot 10^9$ N/m that
is $(3 - \nu)/4 = 0.675$.

**Size does not matter.** $\mathbf{B}$ scales as one over the element size
and $A_e$ as its square, so a T3's stiffness depends on its shape only.
Element 1 of step 13's $8 \times 8$ mesh is this triangle with legs of 12.5
mm, mirrored left to right, and its printed $`\mathbf{k}_e`$ holds the same
numbers, 7.79, 3.75, 5.77, 2.02 and 1.73 in $10^9$ N/m, with the right angle
at its local node 2 and the sign of every coupling between $u$ and $w$ flipped.

### Step 8: the four-node quadrilateral (Q4)

**Shape functions.** On the reference square $-1 \le \xi_1, \xi_2 \le 1$,
with node $a$ at the corner $(\xi_1^a, \xi_2^a)$, nodes 1 to 4 at
$(-1, -1)$, $(1, -1)$, $(1, 1)$, $(-1, 1)$:

```math
\psi_a = \tfrac14(1 + \xi_1^a\xi_1)(1 + \xi_2^a\xi_2) \qquad (47)
```

Each is the product of two of part 2's linear functions (19), *bilinear*:
linear in each coordinate, with one $\xi_1\xi_2$ term
(`make derive TOPIC=shape-q4` finds them from the 16 interpolation
conditions).

**The mapping.** The same functions map the square onto the physical
element (*isoparametric*, as in part 2), and the Jacobian is the matrix of
derivatives of that map:

```math
x_i = \sum_a \psi_a x_i^a, \qquad J_{ij} = \frac{\partial x_i}{\partial\xi_j} \qquad (48)
```

Its columns are the images of the two reference directions; the figure
draws them for a triangle and a quadrilateral. Nodes are numbered so that
$\det\mathbf{J} \gt 0$ in $(x, z)$, counter-clockwise in those coordinates;
with $z$ drawn downwards that looks clockwise on every figure.

![Top: the reference triangle with nodes 1, 2, 3 is mapped by x(xi) onto a skewed physical triangle; arrows for xi_1 (blue) and xi_2 (green, down) on the reference element become the columns J_i1 and J_i2 of the Jacobian on the physical one, stretched and turned. Bottom: the same for the reference square, nodes 1 to 4 clockwise on the page from the top left, mapped onto a distorted quadrilateral; caption: x_i = sum over a of x_i^a psi_a(xi); z and xi_2 point down](images/mapping.svg)

**The chain rule.** $\psi_a$ is known as a function of $\xi$, and $\mathbf{B}$
needs its derivatives along $x$. By the chain rule
$\partial\psi_a/\partial\xi_j = \psi_{a,i}J_{ij}$; solve for $\psi_{a,i}$,
and transform the area element too:

```math
\psi_{a,i} = \frac{\partial\psi_a}{\partial\xi_j}(J^{-1})_{ji}, \qquad \mathrm{d}A = \det\mathbf{J} \mathrm{d}\xi_1\mathrm{d}\xi_2 \qquad (49)
```

**Worked example: one point of a distorted element.** For the element with
nodes $(0, 0)$, $(0.3, 0.02)$, $(0.35, 0.16)$, $(0.05, 0.12)$ m, the one
`make derive TOPIC=mapping-q4` uses, at its centre $\xi = (0, 0)$:
$\mathbf{J} = [0.15, 0.025; 0.015, 0.065]$, $\det\mathbf{J} = 0.009375$
m² (a quarter of the element's area, since the reference square has area
4), and node 1's gradient is $\psi_{1,x} = -4/3$ and $\psi_{1,z} = -10/3$
1/m. The derivation's step 5 prints $\psi_{1,x}$ as a function of $\xi$,
$(-40\xi_1 + 140\xi_2 - 100)/(6\xi_1 - \xi_2 + 75)$, which is $-4/3$ at
the centre. Every number is worked out in
[MATHS.md](MATHS.md#a-q4-jacobian-at-one-point).

**A bad element.** The $\xi_1\xi_2$ terms cancel in $\det\mathbf{J}$, so it
is linear, $\det\mathbf{J} = j_0 + j_1\xi_1 + j_2\xi_2$, and a linear
function on a square takes its smallest value at a corner. So
$\det\mathbf{J} \gt 0$ everywhere exactly when it is positive at the four
corners, which is when the element is convex and its nodes run the right
way. The derivation's step 4 evaluates it at the corners of the re-entrant
element $(0, 0)$, $(1, 0)$, $(0.3, 0.3)$, $(0, 1)$: $1/4$, $3/40$,
$-1/10$, $3/40$. At the third corner the map folds over, and an area
computed with it would be partly negative. The loops refuse such an
element with a `MeshError` that names it and its $\det\mathbf{J}$.

**Which elements integrate exactly.** On a rectangle $\ell_x \times \ell_z$
the Jacobian is the constant $\mathrm{diag}(\ell_x/2, \ell_z/2)$, the
gradients are polynomials of degree at most 1 in each $\xi_i$, and the
integrand of (44) has degree at most 2 in each: the $2 \times 2$ Gauss rule
of the next step is exact, and so on a parallelogram. On any other element
$\det\mathbf{J}$ varies and sits in the denominator of every gradient, and
no Gauss rule integrates the rational integrand exactly: for the worked
element, $2 \times 2$
misses the $4 \times 4$ stiffness by $3.6 \cdot 10^{-4}$ of its largest
entry and $3 \times 3$ by $6.0 \cdot 10^{-7}$ (measured by a test). The lab
uses $2 \times 2$ everywhere; step 12 shows why the distorted patch still
comes out exact.

### Step 9: Gauss rules in two dimensions

**The idea.** As in part 2's (23), an integral becomes a weighted sum,
now over points $\boldsymbol{\xi}^{(c)}$ of the reference element, with the
Jacobian of (49) inside:

```math
\int g \mathrm{d}A \approx \sum_c \omega^{(c)} g(\boldsymbol{\xi}^{(c)})\det\mathbf{J}(\boldsymbol{\xi}^{(c)}) \qquad (50)
```

**On the square** a rule is a product of two of part 2's 1D rules:
points $(\xi_k, \xi_m)$ with weights $\omega_k\omega_m$. The $n \times n$
rule is exact for every $\xi_1^{p_1}\xi_2^{p_2}$ with both exponents up to
$2n - 1$, and its weights add up to 4, the area of the square
(`make derive TOPIC=gauss-square`). The lab adds a 4-point 1D rule to part
2's three, derived the same way (`make derive TOPIC=gauss-4`), for the error
norms of step 15.

**On the triangle** a product does not fit, so the points come from
exactness on the monomials $\xi_1^{p_1}\xi_2^{p_2}$ directly, whose integral
over the triangle is $p_1!p_2!/(p_1 + p_2 + 2)!$. One point at the centroid
$(1/3, 1/3)$ with weight $1/2$ is exact to degree 1
(`make derive TOPIC=gauss-triangle-1`), which is all a T3 stiffness needs:
its integrand is constant. For degree 2 there are six conditions, and a
symmetric ansatz cuts the unknowns to two (step 1, the six exactness
equations, step 3, the equations that remain, and step 6, the first degree
missed, cut):

```bash
make derive TOPIC=gauss-triangle-3
```

```text
docker compose --profile steps run --rm lab app derive gauss-triangle-3 
The 3-point rule on the triangle
================================

...

2. Symmetric ansatz
  The points are permuted by the triangle's symmetries, with one weight: two unknowns, a and omega.
  ξ⁽¹⁾ = (a, a)
  ξ⁽²⁾ = (1 - 2⋅a, a)
  ξ⁽³⁾ = (a, 1 - 2⋅a)
  ω⁽¹⁾ = ω
  ω⁽²⁾ = ω
  ω⁽³⁾ = ω

...

4. Solutions
  With three points both a = 1/6 and a = 1/2 solve them (a = 1/2 puts the points at the edge
  midpoints); the lab uses a = 1/6.
  a = 1/6
  a = 1/2
  ω = 1/6

5. The rule
  Weights 1/6 each, summing to the area 1/2.
  ξ⁽¹⁾ = (1/6, 1/6)
  ξ⁽²⁾ = (2/3, 1/6)
  ξ⁽³⁾ = (1/6, 2/3)
```

Both $a = 1/2$ (the edge midpoints) and $a = 1/6$ (inside) are exact to
degree 2; the lab uses $1/6$, in a test of the body-force load. No case
needs it.

![Gauss points drawn as discs whose area is proportional to the weight, in reference coordinates with xi_2 down. Triangles: one point with weight 1/2, and three points with weight 1/6 each near the corners. Squares: 1 by 1, one large disc of weight 4; 2 by 2, four equal discs of weight 1; 3 by 3, nine discs of weights 25/81 at the corners, 40/81 at the edge midpoints and 64/81 in the centre; the weights add up to the area](images/gauss-points.svg)

**Which rule where.** T3 stiffness: 1 point. Q4 stiffness: $2 \times 2$.
Edge loads: part 2's 3-point rule along the edge (step 10). Error norms:
$4 \times 4$ on squares, and on triangles a $4 \times 4$ rule collapsed onto
the triangle (Duffy's map), exact to total degree 6: both are exact for the
lab's fields on its rectangles and straight-sided triangles.

### Step 10: loads on an edge, and in the body

**Edge loads.** On an element edge of length $\ell$, only the two shape
functions of its end nodes are non-zero, and along the edge they reduce to
part 2's linear functions (19) of an edge coordinate $\xi$; the arc length
is $\mathrm{d}s = (\ell/2)\mathrm{d}\xi$. The load vector of a prescribed
traction $\bar{\mathbf{t}}$ is

```math
\mathbf{f}_e = \int \boldsymbol{\Psi}^{\mathsf T}\bar{\mathbf{t}} b \mathrm{d}s, \qquad \mathrm{d}s = \frac{\ell}{2}\mathrm{d}\xi \qquad (51)
```

`make derive TOPIC=edge-load` evaluates it: a uniform traction puts half of
the edge's force $b\bar t\ell$ on each node, and a linear one splits as
part 2's ramp did, a third of a node's own value and a sixth of the other's,
times $b\ell$. The lab integrates (51) with the 3-point rule, exact for the
parabolic shear of the end-shear case times a linear shape function.

**Worked example: the end moment.** On the $20 \times 2$ mesh the tip edge
has nodes at $z = -0.05$, $0$ and $0.05$ m, where
$\sigma_{xx} = Mz/I = -120$, $0$ and $120$ MPa. The upper edge,
$\ell = 0.05$ m, puts $0.05 \cdot 0.05 \cdot (2 \cdot (-120) + 0)/6$ MN $= -100$
kN on the top node and $0.05 \cdot 0.05 \cdot (-120)/6$ MN $= -50$ kN on
the middle one; the lower edge mirrors it. The middle node gets
$-50 + 50 = 0$, and $\pm 100$ kN at $z = \pm 0.05$ m make a couple of
$100 \cdot 0.1$ kN m $= 10$ kN m $= M$. Step 17's `equilibrium` lines check
that every case's nodal loads have the resultants of the exact traction,
to $1.8 \cdot 10^{-16}$ relative.

**Body loads** enter the same way, over the area:

```math
\mathbf{f}_e = \int \boldsymbol{\Psi}^{\mathsf T}\boldsymbol{\beta} b \mathrm{d}A \qquad (52)
```

(`make derive TOPIC=body-load`). No case has one; a test computes it on a
triangle and on a rectangle and compares with SymPy.

### Step 11: supports, prescribed values and the three rigid modes

**Prescribed values.** A support fixes one degree of freedom, not always to
zero: the patch prescribes the exact field on its four corners. Split the
degrees of freedom into free ones ($f$) and prescribed ones ($p$); the free
rows of $\mathbf{K}\mathbf{d} = \mathbf{f}$ are

```math
\mathbf{K}_{ff}\mathbf{d}_f = \mathbf{f}_f - \mathbf{K}_{fp}\mathbf{d}_p \qquad (53)
```

the free block with its right-hand side corrected by the known values. Part
2's Cholesky (26) and (27) solve it, in `src/app/numeric/cholesky.py`
copied byte for byte. The prescribed rows give the reactions, part 2's
(25), $`\mathbf{r} = \mathbf{K}_{\mathrm{r}}\mathbf{d} - \mathbf{f}_{\mathrm{r}}`$:
`make solve` prints $\mathbf{r}$ itself, the force the support puts on the
node along $+x$ or $+z$.

**Claim.** Before supports, $\mathbf{K}$ is symmetric positive semidefinite
and its null space is exactly the three rigid-body motions. **Proof.**
Symmetry is part 2's argument with the major symmetry of $D_{ijkl}$. For
any nodal vector $\mathbf{v}$ with field $v^h$, as in part 2's step 10,
$\mathbf{v}^{\mathsf T}\mathbf{K}\mathbf{v} = a(v^h, v^h) \ge 0$, zero only
if the strain of $v^h$ vanishes on every element. By step 2, $v^h$ is then
a rigid motion on each element. Two neighbours share an edge with two nodes,
and two rigid motions that agree at two distinct points agree everywhere
(three unknowns, four equations), so on a connected mesh it is one rigid
motion for the whole body. Conversely, the elements reproduce linear
fields, so all three rigid motions are in the space. $\square$

**Three constraints, and where.** A rigid motion is a small rotation about
some point, or a translation. A support that stops the motion of point $P$
along a direction stops the rotation about a centre $C$ unless the line
through $P$ in that direction passes through $C$. So three constraints stop
every rigid motion unless their three lines meet in one point (a rotation
about it survives) or are all parallel (a translation across them
survives). The cantilevers use $u$ at the top and bottom root corners and
$w$ at one of them: two parallel horizontal lines and a vertical one, which
never meet in one point. Three constraints are also the most that stop only
the rigid motions: a fourth would hold the body against its own
deformation, and its reactions would in general no longer be zero.

The checks see both halves: Cholesky refuses the unsupported $\mathbf{K}$
at column $n - 2$ of $n$ (14 of 16 for the patch: the first $n - 3$ columns
are independent and the next pivot is zero to rounding), NumPy counts
exactly three eigenvalues below $10^{-10}$ of the largest, and after the
supports the factorisation succeeds.

### Step 12: the patch test

**The case.** MacNeal and Harder's patch: a $0.24 \times 0.12$ m rectangle
cut into five crooked quadrilaterals around four interior nodes, or ten
triangles. The corners get the linear field $u = 10^{-3}(x + z/2)$,
$w = 10^{-3}(x + z)/2$, which is also the exact solution, a constant strain.
As elements shrink, a smooth field looks more and more linear on each, so
convergence needs an element that reproduces a constant strain on any mesh,
crooked ones included: the first thing to ask of an element.

![The patch: a 0.24 by 0.12 rectangle with corners 1 to 4 and interior nodes 5 to 8. Left, five Q4 elements: four trapezoids around a central quadrilateral 5-6-7-8, labelled e1 to e5. Right, ten T3 elements, each quadrilateral split along its first diagonal, the triangles alternately shaded; caption: z points down, so the numbering looks clockwise](images/patch.svg)

`make solve` prints the mesh, the first element's stiffness (cut), every
node against the exact field, centroid stresses and reactions:

```bash
make solve CASE=patch
```

```text
docker compose --profile steps run --rm lab app solve patch  
patch: q4 elements
------------------
  mesh      8 nodes, 5 elements
  unknowns  8

...

displacements at the shown nodes, against the exact field [mm]:
  node  x [m]  z [m]    u_h      u    w_h      w
     1      0      0      0      0      0      0
     2   0.24      0   0.24   0.24   0.12   0.12
     3   0.24   0.12    0.3    0.3   0.18   0.18
     4      0   0.12   0.06   0.06   0.06   0.06
     5   0.04   0.02   0.05   0.05   0.03   0.03
     6   0.18   0.03  0.195  0.195  0.105  0.105
     7   0.16   0.08    0.2    0.2   0.12   0.12
     8   0.08   0.08   0.12   0.12   0.08   0.08

centroid stresses, against the exact field [MPa]:
  element   xx_h     xx   zz_h     zz   xz_h     xz
        1  265.4  265.4  184.6  184.6  80.77  80.77
        2  265.4  265.4  184.6  184.6  80.77  80.77
        3  265.4  265.4  184.6  184.6  80.77  80.77
        4  265.4  265.4  184.6  184.6  80.77  80.77

reactions, the support force on the node [kN]:
  node  dof       r
     1    u   -1281
     1    w   -1350
     2    u   311.5
     2    w  -865.4
     3    u    1281
     3    w    1350
     4    u  -311.5
     4    w   865.4

solve time: 0.004 s
```

The interior nodes 5 to 8 are exact, and the stresses are the worked
numbers of step 4: 265.4, 184.6 and 80.77 MPa, in every element shown. The
stress is recovered from the solution element by element,

```math
\boldsymbol{\sigma}_V = \mathbf{D}\mathbf{B}\mathbf{d}_e \qquad (54)
```

here at the centroid ($\xi = (0, 0)$ for Q4, $(1/3, 1/3)$ for T3). Step 17
checks every Gauss point of both meshes: the largest stress error is
$1.7 \cdot 10^{-15}$ of the largest stress.

**Why the crooked Q4 passes** although step 8 said its $`\mathbf{k}_e`$ is
not integrated exactly: a constant stress only needs
$\int \psi_{a,i} \mathrm{d}A$, and $\psi_{a,i}\det\mathbf{J}$ is a
polynomial of degree at most 1 in each $\xi_i$, which $2 \times 2$
integrates exactly ([MATHS.md](MATHS.md#why-the-distorted-patch-passes)).

**The reactions are an edge load.** No traction acts on the patch; its
corners are held. With the exact uniform stress inside, the force on a
corner must be what that stress would put on it as an edge load (51): half
of each adjacent edge's force $\sigma_{ij}m_j b\ell$. At node 1, the top
edge ($\ell = 0.24$ m, $`\mathbf{m} = (0, -1)`$) and the root edge
($\ell = 0.12$ m, $`\mathbf{m} = (-1, 0)`$) give
$r_u = -80.77 \cdot 0.006 - 265.4 \cdot 0.003 = -1281$ kN and
$r_w = -184.6 \cdot 0.006 - 80.77 \cdot 0.003 = -1350$ kN (stresses in MPa,
areas in m²), the printed values; node 2 is in
[MATHS.md](MATHS.md#the-patch-reactions).

The figure shows the deformed patch and the stress against the exact one;
$\sigma_{xx}$ is the same colour in every element because it is the same
number:

![The patch with five Q4 elements. Left: the mesh in grey and the deformed mesh in blue, magnified 100 times; the rectangle stretches, mostly to the right and down. Middle and right: sigma_xx at the element centroids, finite element and exact, every element the same deep orange on a scale from -265 to 265 MPa; sigma_xx is at least 0 here, so only the upper half of the scale is used](images/case-patch.svg)

### Step 13: the two cantilevers and their exact solutions

Both are part 1's steel section in its own plane: $b = 0.05$ m,
$h = 0.1$ m, $I = bh^3/12 = 4.167 \cdot 10^{-6}$ m⁴, root at $x = 0$, $z$
from $-h/2$ (top) to $h/2$. Both ends carry the exact field's traction, so
the three constraints of step 11 only stop the rigid motions and their
reactions must be zero (step 17 finds them below $5.7 \cdot 10^{-12}$ of the
load). The exact fields are coded in `src/plane_key/`, and a test has SymPy
check equilibrium, the elasticity law and the traction conditions
(`make derive TOPIC=exact-end-moment`, `exact-end-shear`, `exact-patch`).

**Pure bending** (`cantilever-end-moment`, $L = 1$ m, $M = 10$ kN m). The
exact field, with curvature $\chi = M/EI$:

```math
\sigma_{xx} = \frac{Mz}{I}, \qquad \sigma_{zz} = \sigma_{xz} = 0, \qquad u = \chi xz, \qquad w = -\frac{\chi x^2}{2} - \frac{\nu\chi z^2}{2}
```

plus a rigid motion. Check: $\varepsilon_{xx} = \chi z = \sigma_{xx}/E$;
$\varepsilon_{zz} = -\nu\chi z$, the Poisson contraction of a stress
$\sigma_{xx}$ alone; and $\gamma_{xz} = \chi x - \chi x = 0$. The second
term of $w$ is that contraction: the upper half of the section, in
compression, thickens, and the lower half thins. A sagging $M$ bends the
cantilever upwards: with the lab's supports the tip corners move to
$w = -\chi L^2/2 = -5.714$ mm, the tour's exact value (the tip centre, at
$-5.71$ mm, differs by the Poisson term).

**End shear** (`cantilever-end-shear`, $P = 10$ kN along $+z$ on the free
end, distributed as a parabola). Timoshenko and Goodier's solution, with
$G = \mu$:

```math
\sigma_{xx} = \frac{P(x - L)z}{I}, \qquad \sigma_{zz} = 0, \qquad \sigma_{xz} = \frac{P}{2I}\left(\frac{h^2}{4} - z^2\right)
```

and displacements cubic in $x$ and $z$, written out in
[MATHS.md](MATHS.md#the-exact-fields) with a constant $c$ in both.
The constant $c$ is a rigid rotation that the root condition chooses, and
step 16 is about it; the case uses $c = 0$. Its beam is deep:
$L = h = 0.1$ m, chosen for step 15, and at $L/h = 1$ it is hardly a beam.
The exact tip centre, shifted to the lab's supports, moves 0.006 mm where
Euler-Bernoulli's $PL^3/3EI$ gives 0.00381 mm.

**Comparing with a rigid motion in the way.** The finite element solution is
pinned by three nodal values; the exact field has its own rigid motion.
Before a nodal comparison the lab adds to the exact field the rigid motion
(34) that makes it satisfy the same three constraints, three linear
equations for $\tau_1$, $\tau_2$, $\theta$, solved by hand-written
elimination in `src/app/numeric/rigid.py`. The end-shear case with
triangles, on $8 \times 8$ cells:

```bash
make solve CASE=cantilever-end-shear ELEMENT=t3 MESH=8x8
```

```text
docker compose --profile steps run --rm lab app solve cantilever-end-shear --element t3 --mesh 8x8
cantilever-end-shear: t3 elements
---------------------------------
  mesh      81 nodes, 128 elements
  unknowns  159

k_e of element 1, in units of 1e9 N/m:
       5.77         0     -5.77      1.73         0     -1.73
          0      2.02      2.02     -2.02     -2.02         0
      -5.77      2.02      7.79     -3.75     -2.02      1.73
       1.73     -2.02     -3.75      7.79      2.02     -5.77
          0     -2.02     -2.02      2.02      2.02         0
      -1.73         0      1.73     -5.77         0      5.77

displacements at the shown nodes, against the exact field [mm]:
  node  x [m]  z [m]         u_h          u        w_h      w
     1      0  -0.05           0          0  -0.000216      0
     9    0.1  -0.05    0.002572   0.002857   0.005619  0.006
    45    0.1      0  -5.835e-05          0   0.005616  0.006
    73      0   0.05           0          0          0      0
    81    0.1   0.05   -0.002713  -0.002857   0.005593  0.006

centroid stresses, against the exact field [MPa]:
  element    xx_h       xx    zz_h  zz    xz_h      xz
        1   10.06    10.08  0.5349   0  0.3263  0.4792
       33   5.681    4.583  0.7038   0   2.208   2.479
       65  0.1157  -0.9167  0.6014   0   2.484   2.979
       97  -5.484   -6.417  0.4319   0   1.299   1.979

reactions, the support force on the node [kN]:
  node  dof           r
     1    u   -1.06e-13
    73    u    6.56e-14
    73    w  -1.168e-13

solve time: 0.111 s
```

Its first $`\mathbf{k}_e`$ is the worked triangle of step 7. The tip
deflections are 6 to 7 per cent short of 0.006 mm, and the tip centre's
$u_h$ is not quite zero: a coarse mesh of constant-strain triangles. The
centroid stresses show what a constant-strain element can do: one value
per element, which meets the exact field at the centroid only roughly
(0.12 against $-0.92$ MPa of $\sigma_{xx}$ in element 65), and a
$\sigma_{zz}$ of half an MPa where the exact one is zero. The reactions
are zero to $10^{-13}$ kN. The solve time changes from run to run.

![The pure-bending cantilever on 20 by 2 Q4 elements. Top: the mesh in grey and the deformed mesh in blue, magnified 20 times, curving upwards to the tip. Below: sigma_xx at the element centroids, finite element and exact, blue in the upper row of elements and orange in the lower, on a scale from -60 to 60 MPa; the finite element colours are paler, since 53.5 MPa stands against 60](images/case-cantilever-end-moment.svg)

![The end-shear cantilever on 4 by 4 Q4 elements, 0.1 m square. Left: the mesh in grey and the deformed mesh in blue, magnified 2000 times, sheared downwards towards the tip. Middle and right: sigma_xz at the element centroids, finite element and exact, light orange in the top and bottom rows and deep orange in the two middle rows, the parabola across the depth, on a scale from -2.81 to 2.81 MPa; sigma_xz is at least 0 here, so only the upper half of the scale is used](images/case-cantilever-end-shear.svg)

### Step 14: shear locking

The tour found the four-node element 11 per cent short in pure bending on
$20 \times 2$ elements, and the triangles 46 per cent. Take one rectangular
Q4, $\ell_x \times \ell_z$, centred on the origin, and give its corners the
exact pure-bending displacements. The figure shows what it can and cannot
follow:

![One rectangular element in pure bending, displacements magnified. The exact field (blue) bends the element into a curved shape whose top and bottom edges are arcs and whose vertical lines stay perpendicular to them; the bilinear element (orange) through the same corner positions has straight edges, and its vertical lines tilt against the horizontal ones, leaving small shaded angles marked gamma_xz; captions: exact gamma_xz = u_,z + w_,x = 0 everywhere; element gamma_xz = chi x, not 0 off the centre line x = 0, so it stores shear](images/locking-mode.svg)

**Two defects.** The corner values of $w$ are all equal,
$-\chi(\ell_x^2 + \nu\ell_z^2)/8$: a translation, which costs nothing. What is left is
$u^h = \chi xz$ and $w^h = 0$, since $xz$ is bilinear and $x^2$ and $z^2$ are
not. Its strain:

- $\varepsilon_{xx}^h = \chi z$, right.
- $\gamma_{xz}^h = \chi x$, where the beam has none: **parasitic shear**.
  The exact field cancels $u_{,z} = \chi x$ with $w_{,x} = -\chi x$, and a
  bilinear $w$ cannot make $-\chi x$.
- $\varepsilon_{zz}^h = 0$, where the beam has $-\nu\chi z$: **no Poisson
  contraction**. A section that cannot thicken where it is compressed and
  thin where it is stretched bends with $E/(1 - \nu^2)$ in place of $E$.

`make derive TOPIC=locking` turns both into energies and a ratio (steps 1
to 4, the nodal values and the strain above; 7, the check that the element
energy is these two parts and nothing else; 8 to 10, the beam's energy,
why the element answers a moment with this pattern only, and why a ratio
of energies is a ratio of deflections, cut):

```bash
make derive TOPIC=locking
```

```text
docker compose --profile steps run --rm lab app derive locking 
Shear locking of the four-node element
======================================

...

5. Energy of the parasitic shear
  G gamma_xz^2 / 2 integrated: grows with ell_x^3, so long elements lock hardest.
                2   3    
           E⋅b⋅χ ⋅ℓₓ ⋅ℓ_z
  Uₛₕₑₐᵣ = ──────────────
             48⋅(ν + 1)  

6. Energy of the bending strain: no Poisson contraction
  eps_zz^h = 0 where the beam has -nu chi z: the depth cannot contract, and the modulus is E / (1 -
  nu^2) instead of E.
                   2       3  
             -E⋅b⋅χ ⋅ℓₓ⋅ℓ_z   
  Uₙₒᵣₘₐₗ = ──────────────────
            24⋅(ν - 1)⋅(ν + 1)

...

11. The locking ratio (55)
  zeta = chi^h / chi = U / U^h with r = ell_x / ell_z.
      χʰ
  ζ = ──
      χ 
      2⋅(ν - 1)⋅(ν + 1)
  ζ = ─────────────────
         2      2      
        r ⋅ν - r  - 2  
               2        
          1 - ν         
  ζ - ────────────── = 0
       2                
      r ⋅(1 - ν)        
      ────────── + 1    
          2             
```

**The locking ratio.** The beam stores
$U = Eb\chi^2\ell_x\ell_z^3/24$ in this element. The element stores the
same bending energy divided by $1 - \nu^2$, plus the parasitic shear
energy, which grows with $\ell_x^3$. At the same moment the element bends
less, by the ratio of the energies; the tip deflection of a row of such
elements, over the exact one, is

```math
\zeta = \frac{1 - \nu^2}{1 + \tfrac12(1 - \nu)r^2}, \qquad r = \frac{\ell_x}{\ell_z} \qquad (55)
```

Both parts are visible in it. Long, flat elements ($r$ large) lock through
the shear term: at $r = 10$, $\zeta = 0.91/36 = 0.0253$, the beam 40 times
too stiff. Short elements ($r \to 0$) lose the shear term but keep the
contraction: $\zeta \to 1 - \nu^2 = 0.91$, never 1, however fine the mesh is
made along the beam.

```bash
make locking
```

```text
docker compose --profile steps run --rm lab app locking
cantilever-end-moment: one row of elements, tip deflection over the exact
-------------------------------------------------------------------------
      r  n_x       zeta Q4  zeta predicted  difference   zeta T3
     10    1  0.0252777778    0.0252777778   -3.03e-15  0.008526
      5    2  0.0933333333    0.0933333333    8.65e-15  0.031828
      2    5  0.3791666667    0.3791666667    3.05e-13  0.131275
      1   10  0.6740740741    0.6740740741   -3.89e-13  0.231930
    0.5   20  0.8367816092    0.8367816092    7.13e-13  0.282932
   0.25   40  0.8905198777    0.8905198777   -9.18e-12  0.298133
  0.125   80  0.9050505051    0.9050505051    6.00e-12  0.302030
```

The measured ratio is the predicted one to $9.2 \cdot 10^{-12}$ on one row of
$n_x$ elements, from one element to 80. The triangles are stiffer still:
each holds one constant strain, and one row of them has two triangles
across the depth for a strain that changes sign there. For them the lab
claims no formula and prints the measured $\zeta$ with no limit.

![Locking ratio zeta against the aspect ratio r = l_x / l_z of one row of elements, on a logarithmic axis from 0.125 to 10. The predicted curve for Q4 falls from 1 - nu^2 = 0.91 at small r, through 0.67 at r = 1, to about 0.025 at r = 10, and the measured Q4 points sit on it; the T3 points lie far below, about 0.30 for small r and falling to about 0.01 at r = 10](images/locking.svg)

**The tour's 89 per cent.** The tour's mesh has two rows of square
elements. Only each element's own bending locks, not the mean strain of its
row, and with two rows that is a quarter of the energy; so the tip reaches
$1/(3/4 + (1/4)/0.6741) = 0.892$ of the exact deflection, the tour's
$-5.098/-5.714$ ([MATHS.md](MATHS.md#locking-with-two-rows)). More rows
leave less to lock, which is why the end-moment energy ladder of step 17
rises with every refinement, while one row never gets past $1 - \nu^2$.

**The cure, later.** Both defects come from asking a bilinear field for a
strain it cannot make. The usual cure for the shear part is selective
reduced integration: evaluate the shear term of $`\mathbf{k}_e`$ at the
centre only, where the parasitic $\gamma_{xz} = \chi x$ is zero. The
missing contraction needs more, such as extra internal strain modes. Both
are left for a later part; this lab keeps the full $2 \times 2$ rule, and
locks.

### Step 15: convergence rates

**The errors.** Two relative errors, both integrated with the norm rules of
step 9:

```math
\frac{\lVert\mathbf{u} - \mathbf{u}^h - \mathbf{u}_{\text{fit}}\rVert_{L^2}}{\lVert\mathbf{u}\rVert_{L^2}}, \qquad \sqrt{\frac{a(\mathbf{u} - \mathbf{u}^h, \mathbf{u} - \mathbf{u}^h)}{a(\mathbf{u}, \mathbf{u})}} \qquad (56)
```

with $\lVert\mathbf{v}\rVert_{L^2} = \sqrt{\int v_iv_i \mathrm{d}A}$ and
$`\mathbf{u}_{\text{fit}}`$ the rigid motion closest to the error
$\mathbf{u} - \mathbf{u}^h$ in that norm, a $3 \times 3$ least-squares
(Gram) system solved by hand. The energy error needs no such step: a rigid
motion has no strain energy. **Why the best fit.** A problem with tractions
all round fixes $\mathbf{u}$ only up to a rigid motion, and the error
estimates below are about the error with the closest rigid motion removed.
The three pinned nodal values are not something the theory sees: a value at
one point is not controlled by the energy in two dimensions. Matching the
rigid motion at those three nodes only, the first thing I tried, gave a
polluted $L^2$ slope of 1.70 for Q4 at $16 \times 16$ against the theory's
2.

**The rates.** For linear elements and a smooth solution, with
$\ell_{\max}$ the largest element diameter (cited here, as in part 2, not
proved):

```math
\lVert\mathbf{u} - \mathbf{u}^h\rVert_a \le c\ell_{\max}, \qquad \lVert\mathbf{u} - \mathbf{u}^h\rVert_{L^2} \le c\ell_{\max}^2 \qquad (57)
```

so halving the elements should halve the energy error and quarter the $L^2$
error: slopes 1 and 2 on log-log axes. **The energies** obey part 2's bound
(29):

```math
U_h = \tfrac12\mathbf{d}^{\mathsf T}\mathbf{K}\mathbf{d}, \qquad U = \tfrac12 a(\mathbf{u}, \mathbf{u}) \qquad (58)
```

with
$U - U_h = \tfrac12 a(\mathbf{u} - \mathbf{u}^h, \mathbf{u} - \mathbf{u}^h)$,
so $(U_h - U)/U$ is minus the square of the relative energy
error.

**Why $L/h = 1$.** The rates of (57) hold once the mesh is fine enough.
On a slender cantilever, $L/h = 4$ on $32 \times 8$ cells, the triangles
reached only 1.79 and 0.89 at the largest mesh the lab allows: locking
keeps a coarse mesh of a slender beam far from that range. A deep cantilever,
$L = h$, meshed with square cells from $2 \times 2$ to $16 \times 16$ (575
unknowns), gets there with the meshes the hand-written solver can afford:

```bash
make converge
```

```text
docker compose --profile steps run --rm lab app converge
cantilever-end-shear: q4 elements
---------------------------------
   mesh  unknowns  L2 error  energy error  solve [s]
    2x2        15   0.05556        0.3893       0.00
    4x4        47   0.01582        0.2061       0.02
    8x8       159  0.004124        0.1047       0.15
  16x16       575  0.001044       0.05263       4.50

          pair  L2 slope  theory  energy slope  theory
    2x2 to 4x4     1.812       2         0.918       1
    4x4 to 8x8     1.940       2         0.976       1
  8x8 to 16x16     1.982       2         0.993       1

cantilever-end-shear: t3 elements
---------------------------------
   mesh  unknowns  L2 error  energy error  solve [s]
    2x2        15   0.09244        0.5622       0.00
    4x4        47   0.03815         0.338       0.01
    8x8       159   0.01243        0.1843       0.11
  16x16       575  0.003468       0.09538       4.33

          pair  L2 slope  theory  energy slope  theory
    2x2 to 4x4     1.277       2         0.734       1
    4x4 to 8x8     1.617       2         0.875       1
  8x8 to 16x16     1.842       2         0.950       1

total time: 9.9 s
```

The solve times will differ on your machine; the $16 \times 16$ solve takes
about 4.4 s here. The four-node element's slopes are 1.812, 1.940, 1.982 for
$L^2$ and 0.918, 0.976, 0.993 for energy: on the theory. The triangles'
are 1.277, 1.617, 1.842 and 0.734, 0.875, 0.950: still approaching their
asymptotic slopes at 575 unknowns, the distance to the theory falling by
half or more at every refinement (0.723, 0.383, 0.158 for $L^2$). The energy errors tie
to step 17's energy lines: on $16 \times 16$, $0.05263^2 = 0.0028$ and
$0.09538^2 = 0.0091$, the printed $-2.8 \cdot 10^{-3}$ and
$-9.1 \cdot 10^{-3}$.

![Two log-log plots against the largest element diameter l_max from 70.7 mm down to 8.84 mm. Left, the relative L2 error: Q4 falls from about 0.056 to 0.001 with slope 1.98 at the end, T3 lies above it, from about 0.09 to 0.0035, slope 1.84; a triangle marks slope 2. Right, the relative energy error: Q4 from 0.39 to 0.053, slope 0.99, T3 above, from 0.56 to 0.095, slope 0.95; a triangle marks slope 1](images/convergence.svg)

### Step 16: the link to part 1

The end-shear field holds for any $L$, so it can be evaluated at part 1's
cantilever, $L = 1$ m. Its tip deflection at the centroid is

```math
w(L, 0) = \frac{PL^3}{3EI} + cL \qquad (59)
```

and $c$ is decided by how the root is held, which a beam theory never has to
say. **Timoshenko and Goodier's first choice**, the one the lab's case
uses: $u = w = \partial w/\partial x = 0$ at the root centroid, the axis
horizontal there. Then $c = 0$, and the shear term is **exactly zero**: the
tip deflection is Euler-Bernoulli's $PL^3/3EI = 3.81$ mm, part 1's value,
which the first `link` line checks to $1.1 \cdot 10^{-16}$. **The other
classic choice**: $\partial u/\partial z = 0$ at the root centroid, the
root section vertical there. Then $c = Ph^2/(8IG)$ and, with
$I = bh^3/12$ and $A = bh$,

```math
cL = \frac{Ph^2L}{8IG} = \frac{3PL}{2GA}
```

a shear term of $1.5PL/(GA) = 0.0371$ mm. Part 1's Timoshenko beam added
$PL/(\kappa GA)$ with $\kappa = 5/6$, $1.2PL/(GA) = 0.0297$ mm. The plane
solution brackets part 1's shear term between 0 and 1.5 times $PL/(GA)$,
and the root decides where: a clamp is not a single condition at one point
of a plane body. `make derive TOPIC=part-1-link` derives both constants and
the bracket in SymPy; the `link` lines of the tour and of `make check`
evaluate the plane key at part 1's beam and hold the two shear terms to 0
and 1.5 times $PL/(GA)$, and part 1's to $1/\kappa = 1.2$, within
$10^{-10}$.

### Step 17: the checks

`make check` runs eight checks over every case and element: the solver, the
three notations, the patch, the rates, the energy bound, equilibrium,
locking and the link to part 1. Each line states what was computed, the
value and its limit. The six solver lines of the patch with four-node
elements, a few lines of each other check, and the summary (the rest cut):

```bash
make check
```

```text
docker compose --profile steps run --rm lab app check
solver: patch, q4, fixed mesh: largest |K_ij - K_ji| = 0.0e+00 (limit 0)
solver: patch, q4, fixed mesh: largest |K r| / max|K|, r = tau1, tau2, theta scaled to largest entry 1 = 1.5e-16 (limit 1e-10)
solver: patch, q4, fixed mesh: Cholesky of K before supports refused; first pivot not positive = column 14 (limit refused)
solver: patch, q4, fixed mesh: eigenvalues of K below 1e-10 of the largest (the rigid modes) = 3 (limit 3)
solver: patch, q4, fixed mesh: K_ff factorised; largest |d_f - d_numpy| / max|d_numpy| = 2.0e-16 (limit 1e-10)
solver: patch, q4, fixed mesh: largest |K_ff d_f - (f_f - K_fp d_p)| / max|f_f - K_fp d_p| = 2.9e-16 (limit 1e-10)
...
notations: patch, q4, fixed mesh: largest stress gap, index and tensor against D eps_V, relative, every element and Gauss point = 2.2e-16 (limit 1e-10)
notations: patch, q4, fixed mesh: largest k gap per unit area, index and tensor against B^T D B, relative, every element and Gauss point = 3.1e-16 (limit 1e-10)
notations: patch, q4, fixed mesh: largest |sigma_V . eps_V - sigma_ij eps_ij| / |sigma_ij eps_ij|, every element and Gauss point = 1.3e-16 (limit 1e-10)
notations: patch, q4, fixed mesh: smallest |product without the factor 2 - sigma_ij eps_ij|, relative, every element and Gauss point = 9.2e-02 (limit > 1e-06)
...
patch: patch, q4, fixed mesh: largest nodal |d - d_exact| / max|d_exact| = 2.7e-16 (limit 1e-10)
patch: patch, q4, fixed mesh: largest |sigma_h - sigma| at every Gauss point / max|sigma| = 1.1e-15 (limit 1e-10)
...
rates: cantilever-end-shear, q4, 2x2…16x16: slope of the L2 error, 8x8 to 16x16; distance to 2 falls at every refinement (0.188, 0.060, 0.018) = 1.982 (limit theory 2, ±0.2, distance falling)
rates: cantilever-end-shear, q4, 2x2…16x16: slope of the energy error, 8x8 to 16x16; distance to 1 falls at every refinement (0.082, 0.024, 0.007) = 0.993 (limit theory 1, ±0.2, distance falling)
...
energy: cantilever-end-shear, q4, 2x2…16x16: largest (U_h - U) / U = -2.8e-03 (limit <= 1e-10)
energy: cantilever-end-shear, q4, 2x2…16x16: smallest rise of U_h / U from one mesh to the next = 8.2e-03 (limit > 0)
...
equilibrium: cantilever-end-shear, q4, 4x4: root: largest |nodal-load resultant - closed form| (F_x, F_z / P; moment / P L) = 1.8e-16 (limit 1e-10)
equilibrium: cantilever-end-shear, q4, 4x4: tip: largest |nodal-load resultant - closed form| (F_x, F_z / P; moment / P L) = 2.3e-16 (limit 1e-10)
equilibrium: cantilever-end-shear, q4, 4x4: largest |reaction| / P; zero because the element space holds the rigid modes (sum psi_a = 1, linear fields reproduced), so the nodal loads balance as the tractions do = 7.8e-15 (limit 1e-10)
...
locking: cantilever-end-moment, q4, 40x1: |zeta - zeta predicted|, r = 0.25 (n_x = 40) = 9.2e-12 (limit 1e-10)
...
locking: cantilever-end-moment, t3, 40x1: zeta, r = 0.25 (n_x = 40) = 0.298 (no limit: no closed form)
...
link: part 1 beam, L = 1 m: |w(L, 0) - part 1 Euler-Bernoulli w(L)| / w(L), c = 0 = 1.1e-16 (limit 1e-10)
link: part 1 beam, L = 1 m: shear term of w(L, 0) / (P L / (G A)), c = 0 = 0.0e+00 (limit 0, ±1e-10)
link: part 1 beam, L = 1 m: shear term of w(L, 0) / (P L / (G A)), c = P h^2 / (8 I G) = 1.5 (limit 1.5, ±1e-10 relative)
link: part 1 beam, L = 1 m: part 1 Timoshenko: (w(L) - Euler-Bernoulli w(L)) / (P L / (G A)) = 1.2 (limit 1/kappa = 1.2 (kappa = 5/6), ±1e-10 relative)
89 of 89 checks hold their limit; 7 locking lines printed without a limit
```

**89 of 89, and 7.** There are 96 lines. 89 are held to a limit, and all 89
hold it. The other 7 are the triangles' locking ratios, one per row of step
14: there is no closed form to hold them to, so they print the measured
$\zeta$ with "no limit: no closed form", are not counted, and cannot fail.

**The limits** are in `src/app/checks/model.py`. Every value that should be
exact to rounding is held to $10^{-10}$ relative. Part 2 used $10^{-11}$,
which is too thin here: the largest rounding value in this run is the
locking difference of $9.2 \cdot 10^{-12}$ at $r = 0.25$ (40 elements),
which would pass $10^{-11}$ by less than ten per cent. The largest per
check, in this run: solver $2.1 \cdot 10^{-12}$ ($\mathbf{d}$ against
NumPy, triangles in pure bending; residuals at most $3.2 \cdot 10^{-13}$),
notations $3.1 \cdot 10^{-16}$, patch $1.7 \cdot 10^{-15}$, energy of the
patch $7.2 \cdot 10^{-16}$, equilibrium $5.7 \cdot 10^{-12}$ (a reaction of
the triangles in pure bending, over $M/h$), locking $9.2 \cdot 10^{-12}$,
link $1.1 \cdot 10^{-16}$. What each check tests:

- **solver.** $\mathbf{K}$ symmetric exactly (limit 0), the rigid vectors
  in its null space, Cholesky refusing it before the supports and three
  eigenvalues at rounding (step 11); after the supports, $\mathbf{d}$
  against `numpy.linalg.solve` and the residual of (53).
- **notations.** Stress and stiffness three ways at every Gauss point of
  the patch, and (41); the last line holds the product *without* the factor
  2 more than $10^{-6}$ away from the true one (measured
  $9.2 \cdot 10^{-2}$), so the factor cannot be dropped unnoticed.
- **patch.** Nodal displacements and the stress at every Gauss point.
- **rates.** The last slope of step 15 within 0.2 of the theory, and the
  distance to the theory falling at every refinement.
- **energy.** $U_h \le U(1 + 10^{-10})$, and $U_h$ rising on nested meshes
  (end shear $2 \times 2$ to $16 \times 16$; end moment $10 \times 1$,
  $20 \times 2$, $40 \times 4$); $U_h = U$ for the patch.
- **equilibrium, locking, link.** Steps 13, 14 and 16.

Every check module has a test that feeds it a wrong input and asserts that
the line fails. `make check` exits non-zero if any line held to a limit
fails, and takes about 17 s.

### The two sides and the keys

The derivation side, `src/app/derive/`, works in SymPy with exact fractions
and records each step as data, printed as text or, with `FORMAT=latex`, as
`$$` blocks. The numerical side, `src/app/numeric/`, is plain loops over
elements, Gauss points and local nodes, with NumPy arrays as storage; only
`tensors.py` (`einsum`, whole-array tensor arithmetic) and `crosscheck.py`
(`numpy.linalg`) may do more. Neither side imports the other, and tests
enforce both rules, so the tie tests (`src/app/tie_*_test.py`) compare two
independent computations.

The exact solutions of this lab live in [src/plane_key/](src/plane_key/__init__.py),
standard library only, one module per case, with a registry, for later parts
to copy. Part 1's answer key, [src/answer_key/](src/answer_key/__init__.py),
is copied byte for byte from part 2 (where it was copied from part 1) and
supplies the Euler-Bernoulli and Timoshenko tip deflections of step 16. Its
headers say "Generated by `make key`" because part 1 generated them; this
lab has no `make key`. `make e2e` compares it, and `cholesky.py`, with part
2's when `../lab-bar-finite-elements` is present, and prints "part 2 not
present: skipped" otherwise.

### The figures

`make figures` draws the 12 figures into `output/`, the same, byte for byte,
on every run; `make e2e` compares each with its copy in `images/`.

### Everything at once: make e2e

`make e2e` is the whole lecture, unattended: the quality gate (`make test`:
Ruff, its format check, mypy in strict mode, deptry and pytest), the tour,
all 23 derivations in text and LaTeX, every case solved with both elements,
an unknown case refused in one line, every check, the convergence and
locking studies, the figures compared byte for byte with `images/`, and the
files copied from part 2 compared with part 2's. A successful run ends with
`make clean` (`E2E_KEEP=1 make e2e` keeps everything); a failed run names
the step and leaves everything in place. On my machine it takes about 3
minutes once the images are built; the first run adds the build.

### When a step fails, and the logs

A step that cannot run prints one plain line, with no traceback: a name
that does not exist (a case, an element, a topic, a format) gets the list of
valid values; a malformed `MESH`, a mesh above 1300 degrees of freedom, or
any `MESH` for the patch is refused with the reason; and every step but
`up`, `test`, `e2e` and `clean` says "run `make up` first" when the image
is missing. The steps log at `critical`; to see a step's JSON log, raise
the level for one command (`.env.example` lists the setting):

```bash
LOG_LEVEL=info make solve CASE=patch
```

The JSON lines are written to standard output, between the step's own lines;
leave `LOG_LEVEL` unset to get the plain text back.

### Where the series goes next

The plane brought vectors, tensors, mapped elements and three rigid modes,
and one failure: linear elements lock in bending, by an amount this lab
predicts and measures. The next steps follow from it. Reduced and selective
integration, the classic cure for the parasitic shear, and its price, the
spurious zero-energy modes a single Gauss point lets through. Higher-order
elements (the six-node triangle and the eight- and nine-node
quadrilaterals), whose quadratic fields hold the pure-bending field exactly
and whose errors fall faster. Volumetric locking, the stiffening of plane
strain elements as $\nu$ approaches $1/2$, which this lab only mentions,
since every case here uses $\nu = 0.3$. And faster
solvers: this lab stores $\mathbf{K}$ in full and factorises it with part
2's loop, which is why a mesh is capped at 1300 degrees of freedom; a solver
that uses the band or the sparsity of $\mathbf{K}$ is taken further in the
later parts on performance.

## How the code is laid out

```text
src/app/
├── numeric/     the hand-written side: tensors (the three notations), shape
│                functions, Gauss rules, mapping, element matrices, mesh,
│                assembly, supports, Cholesky, rigid motions, recovery,
│                norms, energies; crosscheck.py is the only NumPy-solver user
├── derive/      the SymPy side: the 23 derivation topics as recorded steps
├── render/      the text and LaTeX printers of a derivation
├── study/       the convergence study and the locking table
├── checks/      the eight checks; every limit in model.py
├── figures/     the README's figures
├── commands/    one module per `app` command, which the Make targets run
├── lib/         the one small file helper the figures need
├── cases.py     the three cases: meshes, supports, edge tractions, the mesh cap
├── reference.py part 1's steel section and the loads in SI units
├── key.py       the exact field of a case, and its rigid shift to the supports
├── equations.py the equation numbers (33) to (59), once
├── tie_*_test.py  the tests that tie the two sides together
└── __main__.py  the `app` entrypoint, beside settings, errors and logging
src/plane_key/   this lab's exact solutions, standard library only
src/answer_key/  part 1's answer key, unchanged, standard library only
scripts/e2e.sh   the whole lecture, unattended
images/          the 12 figures, as `make figures` draws them
```

The modules of the lecture open with the step they implement, and every line
that implements a numbered equation quotes it (`# (44) ...`). Start with
`numeric/tensors.py`, `numeric/shape.py`, `numeric/mapping.py` and
`numeric/element.py`, then `numeric/solve.py`, which strings the steps
together. Each `*_test.py` sits next to the module it tests.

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
