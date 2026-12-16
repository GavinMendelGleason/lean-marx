# The geometry of production and the limits of shadow prices

**Research handoff · 15 December 2026**

## Mandate

Investigate how the physical rules of production constrain economic valuations. Start with a question that has a precise answer, then look for the assumptions under which that answer changes.

> If two production systems have identical minimum labour costs for every order involving at most $k$ distinct goods, how far apart can their costs be on a larger order?

The first milestone is a machine-checked proof of a sharp bound, a reproducible computational check, and a counterexample to recovering joint production from pairwise observations. The longer-term goal is to characterise which transformations can be recovered from prices when production involves joint outputs, reusable knowledge, or prerequisites.

**Start with sections 1–3.** Use Lean 4 and Mathlib for finite proofs and Python for exploration. The first theorem needs only finite sums and inequalities. Keep general linear programming duality outside its proof dependencies.

## 1. Fix the economic model

A unit of labour is the numeraire. For $n$ goods and $m$ activities, let columns of $A,B\in\mathbb R_{\ge0}^{n\times m}$ record inputs and outputs. Write $M=B-A$, and let $\ell\ge0$ give labour per activity. The first model permits divisible activities, constant returns, free disposal and simultaneous balancing of intermediate goods. It ignores timing, initial inventories and capacity limits. Assume every nonnegative final demand is feasible at finite cost.

For $d\ge0$, compute

$$
C(d)=\min_{x\ge0}\{\ell^\top x:Mx\ge d\}
=\max_{p\in P}p^\top d,\qquad
P=\{p\ge0:M^\top p\le\ell\}.
$$

Here $x$ is an activity plan. A feasible price $p$ bounds the labour cost below, since $p^\top d\le p^\top Mx\le\ell^\top x$. Matching primal and dual values certify the optimum. The zero vector is feasible in $P$, and a feasible plan for each unit demand bounds each price coordinate. Thus $P$ is compact.

Distinguish three objects throughout the project.

- **Admissible prices** are all $p\in P$.
- **Shadow prices at $d$** are the maximisers of $p^\top d$. Several can support the same demand. At a kink, report the optimal face or the relevant one-sided sensitivity.
- **Observable cost** $C$ is the support function of $P$ restricted to nonnegative demands. It is monotone, subadditive and positively homogeneous.

### Baseline and first diagnostic

In the open Leontief model $B=I$, $A\ge0$ and $\rho(A)<1$. Then $p^*=(I-A^\top)^{-1}\ell$ is a greatest feasible price, and $C(d)=(p^*)^\top d$ for every $d\ge0$. Prove this by multiplying the price inequalities by the nonnegative inverse.

For any compact $P$ in this model, set $u_i=C(e_i)$. Establish the equivalence

$$
u\in P
\quad\Longleftrightarrow\quad
C(\mathbf1)=\sum_i C(e_i)
\quad\Longleftrightarrow\quad
C(d)=u^\top d\text{ for every }d\ge0.
$$

For the middle implication, a maximiser at $\mathbf1$ must attain every coordinate maximum. This gives a cheap test for whether one labour valuation suffices. Multiple competing single-output techniques with unconstrained inputs can still admit one greatest price. Test that case before attributing nonlinearity to technical choice.

## 2. First theorem — what can sparse orders reveal?

Let $C,D$ be nonnegative, monotone, subadditive, positively homogeneous cost functions on $\mathbb R_{\ge0}^n$. Fix $1\le k\le n$. Suppose

$$
C(z)=D(z)\qquad\text{whenever }|\operatorname{supp}z|\le k.
$$

The hypothesis includes **arbitrary quantities** of those goods. A catalogue of binary baskets is a weaker observation model.

### Bound and proof

For every demand $d$,

$$
\boxed{C(d)\le\frac nk D(d)\quad\text{and}\quad D(d)\le\frac nk C(d).}
$$

Let $d_S$ retain the coordinates of $d$ in $S$ and set all others to zero. Each coordinate occurs in $r=\binom{n-1}{k-1}$ of the $k$-subsets, so $\sum_{|S|=k}d_S=rd$. Therefore

$$
rC(d)
=C\left(\sum_{|S|=k}d_S\right)
\le\sum_{|S|=k}C(d_S)
=\sum_{|S|=k}D(d_S)
\le\binom nk D(d).
$$

Divide by $r$ and exchange $C,D$. This proof handles zero costs. For a demand supported on $s$ goods the factor improves to $\max(1,s/k)$ by working only on its support.

**Lean strategy.** Prove a finite fractional-cover lemma first. If nonnegative weights $\alpha_j$ satisfy $d\le\sum_j\alpha_j z_j$, derive $C(d)\le\sum_j\alpha_j C(z_j)$. Instantiate it with the $k$-subsets. Prove the counting identity by summing membership indicators in both orders. Prefer $kC(d)\le nD(d)$ for the public statement, with explicit casts. Keep assumptions on $C,D$ visible.

### Sharp example

Economy I produces any good separately for one labour unit. Economy II has those same techniques plus an activity producing one of every good together for $k$ labour units.

$$
P_I=[0,1]^n,\qquad P_{II}=\{p\in[0,1]^n:\sum_i p_i\le k\}.
$$

In Economy I cost is the sum of all quantities. In Economy II it is the sum of the $k$ largest quantities. To see the latter, shift price weight from a smaller demand coordinate to a larger one until the largest $k$ coordinates carry unit prices. For the Lean sharpness proof, avoid sorting. For any sparse demand the indicator of its support is dual feasible and pays the full separate-production cost. For $\mathbf1$, any $k$ unit prices attain $k$, and the joint activity costs exactly $k$.

| Demand, $n=3$, $k=2$ | Economy I | Economy II |
|---|---:|---:|
| $(1,0,0)$ | 1 | 1 |
| $(2,5,0)$ | 7 | 7 |
| $(1,1,1)$ | 3 | 2 |
| $(2,5,1)$ | 8 | 7 |

Every pair of goods has the same projected feasible price set in these two economies. A test involving all three exposes the economy of scope.

**Status.** The proof above is a working mathematical argument. Its ingredients are standard fractional covering and the support function of a capped cube. Investigate prior art before making a novelty claim. The Lean proofs of the bound and of sharpness are in `LeanMarx/Production/SparseBound.lean` and `LeanMarx/Production/SharpExample.lean`; the general research questions below remain project work.

## 3. Reproduce the first experiment

Create one deterministic driver that solves both primal and dual programmes, retains the optimisers and checks the certificates independently of the solver status.

**Status.** Implemented as `experiments/sparse_demand/driver.py`; run `nix develop -i -k HOME -c python experiments/sparse_demand/driver.py --check`. It checks the 3,045 binary pairs, 132 general demands and the exact rational certificates for the table in section 2 (see `experiments/sparse_demand/README.md`).

1. For $n=3,\dots,8$ and $k=1,\dots,n-1$, construct Economy II with net production matrix $[I_n\mid\mathbf1]$ and labour vector $(1,\ldots,1,k)$.
2. Enumerate every nonempty binary demand $d=\mathbf1_S$. Economy I has cost $|S|$. Check Economy II against $\min(k,|S|)$.
3. For each demand check $x,p\ge0$, $Mx\ge d$, $M^\top p\le\ell$ and $\ell^\top x=p^\top d$. Record maximum violations and the primal–dual gap. Use exact rational certificates for the named examples.
4. Add unequal, fractional and zero demands. Compare against the sum of the largest $k$ quantities. Include ties and $k=n$.
5. Save the smallest failing case with the matrices, demand, witnesses, solver version, seed where applicable and residuals. Use an explicit absolute and relative tolerance for floating-point checks.

A preliminary SciPy/HiGHS run for this handoff checked **3,045 primal–dual pairs** from step 2. Both solves succeeded in every case. The primal value matched $\min(k,|S|)$ and agreed with the dual to absolute tolerance $10^{-8}$. This run covered binary demands and objective values. The general quantity argument is in section 2. The independent feasibility checks in step 3 are part of the implementation milestone.

Minimal reproduction of the preliminary run, with NumPy and SciPy installed:

~~~python
from itertools import combinations

import numpy as np
from scipy.optimize import linprog

checked = 0
for n in range(3, 9):
    for k in range(1, n):
        net = np.column_stack((np.eye(n), np.ones(n)))
        labour = np.r_[np.ones(n), k]
        for size in range(1, n + 1):
            for subset in combinations(range(n), size):
                demand = np.zeros(n)
                demand[list(subset)] = 1
                primal = linprog(labour, A_ub=-net, b_ub=-demand, method="highs")
                dual = linprog(-demand, A_ub=net.T, b_ub=labour, method="highs")
                assert primal.success and dual.success
                assert abs(primal.fun - min(size, k)) < 1e-8
                assert abs(primal.fun + dual.fun) < 1e-8
                checked += 1
assert checked == 3045
~~~

## 4. Which geometry can observations recover?

### Identify the observable object

A full nonnegative demand oracle determines the compact convex **downward closure**

$$
K=\{q\ge0:\exists p\in P,\ q\le p\}.
$$

Prove $K=\{q\ge0:q^\top d\le C(d)\ \forall d\ge0\}$ by separation. When separating a nonnegative point from $K$, replace negative components of the separating normal with zero. Downward closure preserves the supremum and the value at the point can only rise.

For an instructive example compare $P=[0,1]^2$ with $P'=\{0\le p_1\le p_2\le1\}$. Adding the activity that converts good 2 into good 1 with zero labour imposes $p_1\le p_2$. Both sets have the same greatest element, so they give the same cost on all nonnegative orders. The conversion opportunities differ. Record which observations would reveal the difference, such as a demand combined with an initial endowment.

**Status.** Proved in `LeanMarx/Production/Observable.lean` (`downwardClosure_eq_observableSet`) for nonempty compact **convex** $P$; convexity is necessary, since $P=\{(1,0),(0,1)\}$ and $q=(\tfrac12,\tfrac12)$ violate the equality. The square and triangle example is `LeanMarx/Production/Indistinguishable.lean`.

### Recover higher-order constraints

For a fixed $k$, define the largest price set consistent with all sparse orders by

$$
K_k=\{q\ge0:q^\top d\le C(d)\text{ for all }d\ge0
\text{ with }|\operatorname{supp}d|\le k\}.
$$

Equivalently, test membership in every coordinate projection of $K$ onto $k$ coordinates. Prove the equivalence, then establish for full-dimensional polyhedral $K$ that $K_k=K$ exactly when every upper facet has a normal supported on at most $k$ coordinates. Treat the coordinate lower bounds separately. Use finite half-space representations of the projected polytopes for the converse.

**Status.** The projection equivalence is `sparseOrderClosure_eq_projOrderSet` in `LeanMarx/Production/Projections.lean`, for nonempty compact **convex** nonnegative $P$ (convexity is necessary). The facet criterion is `facetCriterion` in `LeanMarx/Production/Facets.lean`, for a finite irredundant family with nonnegative normals whose polytope is full-dimensional and **compact** (compactness is necessary: the empty family in dimension 1). The capped cube with $1\le c<n$ needs observation order $n$ (`cappedCube_needs_observation_order_n`).

**Research target.** Relate this minimum sufficient $k$ to the structure of the original production network. Start with joint-output activities and no intermediate inputs. Then allow intermediate goods and project away their prices. A recipe with few outputs can hide a large joint activity after elimination. Test this by producing one intermediate for $k$ units of labour and recursively splitting it into two children at zero labour until there are $n$ final goods. Retain the single-good techniques. Check whether the projected economy reproduces the capped cube, then repeat with positive splitting costs.

**Status.** With zero splitting cost the projected economy is exactly the capped cube for every binary tree (`tree_projection_eq_cappedCube` in `LeanMarx/Production/HiddenIntermediates.lean`), although every activity has at most two outputs; a bound on outputs per technique therefore does not survive elimination of intermediates. `experiments/hidden_intermediates/` (root labour fixed at 1, $n\le8$) finds the minimum sufficient order is $n$ for $c<1$ and 1 for $c=1$, for balanced, caterpillar and cyclic trees alike; with this metric (largest facet support) tree shape made no difference in the cases run.

### Distances between bundles

Study $d_P(x,y)=\max_{p\in P}|p^\top(x-y)|$. Prove the triangle inequality and describe its kernel as the orthogonal complement of the span of $P$. For finite activity systems the induced norm on the quotient is polyhedral. In dimension at least two its unit ball cannot be an ellipsoid. Take $x=(2,0)$ and $y=(0,1)$ in the example above. The square gives distance 2, attained at $(1,0)$. The triangle $p_1\le p_2$ gives distance 1. Thus even complete knowledge of positive demand costs leaves some distances between bundles undetermined.

For the transport special case, a unit conversion $i\to j$ costing $c_{ij}$ imposes $p_j-p_i\le c_{ij}$. On a finite strongly connected network with nonnegative costs, the largest feasible spread $p_t-p_s$ is the shortest directed distance. Fix $p_s=0$ and use distances from $s$ as a witness. This model allows conversion of an existing unit. Pure transport alone cannot supply arbitrary positive final demand from zero stocks.

**Status.** The bundle distance results are in `LeanMarx/Production/Indistinguishable.lean`; the transport theorem is `transport_spread_eq_distance` in `LeanMarx/Production/Transport.lean`.

## 5. Beyond simultaneous linear production

### Operational semantics

Write $x\succeq y$ when stock $x$ can produce $y$. For the discrete model, represent a stock by a vector of natural numbers. A step consuming $a$ and returning $b$ requires $x\ge a$ and yields $x-a+b$. Add explicit disposal, identify the conserved or consumed quantities, and specify whether labour belongs in the stock or in a separate cost account. Use only one accounting convention per theorem.

Test four relations separately.

| Relation | Witness |
|---|---|
| Sequential conversion | A finite enabled execution from the initial stock |
| Catalytic conversion | A stock $c$ and an execution $x+c\to y+c$ |
| Many-copy conversion | An execution $nx\to my$ for positive integers $m,n$ |
| Fractional net feasibility | A nonnegative activity vector satisfying the aggregate balances |

First counterexample: the sole process $L+M\to Y+M$ requires a machine $M$. From $nL$ alone no execution produces any $Y$, for any $n$. With one borrowed machine, $nL+M\to nY+M$. The aggregate balances cancel the machine. Any additive valuation also cancels it. Prove this example before attempting a completeness theorem.

For a proposed conversion rate, prove the bound

$$
R(x,y)=\sup\{m/n:nx\succeq my\}
\le\inf_{v(y)>0}\frac{v(x)}{v(y)}
$$

for nonnegative additive monotones, with rates in the extended nonnegative reals and the empty achievable set assigned rate zero. State assumptions on the valuation family. Compare the precise definitions of catalytic, regularised and many-copy rates with Fritz before asserting equality. Test which extra resources may be borrowed and which must be returned.

### Reusable information

Model a library as a persistent permission or available fact alongside consumable labour and computing time. A duplicable resource $K\succeq K\otimes K$ forces every finite nonnegative additive monotone to satisfy $v(K)=0$. This gives a second minimal counterexample. A positive creation cost can coexist with zero marginal copying cost. Explore a state-dependent value function with a separate acquisition step, and compare the costs of one, ten and a thousand uses. Record capacity, version and maintenance assumptions explicitly.

### Tensor comparison

Fix a field, labelled sites and a restriction preorder. An economic interpretation of tensor product must specify which resources coexist. A direct sum provides a separate block label across participating sites. Specify the operational meaning of that label before importing spectral axioms.

For a spectral point $F$, $H=c\log_2 F$ adds under tensor product and satisfies

$$
H(T\oplus U)=c\log_2\left(2^{H(T)/c}+2^{H(U)/c}\right)
$$

on nonzero tensors at fixed scale $c>0$. An ordinary choice of production techniques takes a minimum of costs. Derive a process that implements the direct-sum law, or exhibit a failed axiom. An explicit obstruction is a valid result.

Use the Euclidean tensor theorem as a comparison. It places tensor indices at sites and prices a shared label through the mean width of their convex hull. The bundle norm in section 4 instead takes a supremum of price differences. To connect them, define the price of an economic resource shared by a set of users, prove its composition laws, and test whether pairwise prices force the price of a triple. Compare independent production, joint production and reusable permissions on the same three-user example.

## 6. Work order and acceptance criteria

~~~mermaid
flowchart TD
    A["Specify resources and observations"] --> B["LP baseline and examples"]
    A --> C["Lean finite cover lemma"]
    B --> D["Sharp sparse demand bound"]
    C --> D
    D --> E["Price projections and facets"]
    E --> F["Hidden intermediates"]
    A --> G["Sequential and catalytic models"]
    G --> H["Conversion rate bounds"]
    G --> I["Persistent information"]
    F --> J["Compare spectral axioms"]
    H --> J
    I --> J
~~~

| Work package | Deliverable | Completion test |
|---|---|---|
| 1. Foundations | Definitions and a notation table | Every theorem states its production and observation model |
| 2. Leontief and LP | Derivations, fixtures and certificate checker | Greatest-price criterion proved and joint-production examples reproduced |
| 3. Geometry | Downward closure, projections and graph specialisation | Explicit indistinguishable economies and a separating observation |
| 4. Sparse observations | Lean bound, sharp witnesses and experiment driver | Generic proof builds, sharpness holds for arbitrary $n,k$, preliminary run reproduced |
| 5. Convertibility | Executable semantics and rate comparison | Machine and copying counterexamples verified, prior theorem assumptions matched |
| 6. Spectral extensions | One precise embedding or obstruction | Each claimed correspondence preserves the stated operations and order |

**First review point.** Submit the sparse theorem, sharp example and LP fixtures together. Include the exact command to rebuild, software versions and an axiom report for public Lean results. Check that the proof quantifies over general costs and demands. Tests on fixed economies exercise the implementation only. Record any unproved supporting result explicitly.

**Second review point.** Decide whether bounds on the number of outputs per technique survive elimination of intermediates. If the binary splitting construction defeats that conjecture, investigate a joint bound on branching, depth and shared dependencies. Compare systems with acyclic and cyclic production graphs.

**Final report.** Separate established results, elementary derivations, machine-checked statements, computational observations and conjectures. For each failed claim give the smallest counterexample found and the assumption it violates. Report whether the proposed spectrum recovers actual production, a relaxation, or only bounds.

## 7. Reading order

1. **Resource convertibility.** Match definitions of conversion, cancellation, catalysts and rates to the operational model. [Tobias Fritz, Resource convertibility and ordered commutative monoids](https://arxiv.org/abs/1504.03661)
2. **Economic baseline.** Confirm the orientation of the input matrix and the transposed price equations. [Congressional Budget Office, Input-Output Model Analysis](https://www.cbo.gov/sites/default/files/111th-congress-2009-2010/workingpaper/2010-04-io_model_paper_0.pdf)
3. **Duality and paths.** Use shortest-path potentials as the smallest example of a price certificate. [MIT 6.854, Duality](https://courses.csail.mit.edu/6.854/16/Notes/n12-duality.html)
4. **Fractional covers.** Compare binary basket costs with maxima of additive valuations and check existing bounds. [Uriel Feige, Combinatorial auctions and the configuration LP](https://www.wisdom.weizmann.ac.il/~feige/AGT2024/11CLP.pdf)
5. **Asymptotic spectra.** Check the hypotheses that permit an order to be recovered from spectral points after regularisation. [Jeroen Zuiddam, dissertation, chapter 2](https://staff.fnwi.uva.nl/j.zuiddam/diss/diss_v2.pdf)
6. **Tensor geometry.** Read sections 1–2 and 5–6 for the price axioms, shared-label formula and compatibility across placements. [Euclidean geometry in the asymptotic spectrum of tensors](https://mathcommunity.github.io/oai-math-revised/papers/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026/paper.pdf)
