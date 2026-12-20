# Does sparsity leave room for multiple prices?

**LeanMarx research note · 20 December 2026 · Exploratory von Neumann simulation**

## Finding

With two inputs per joint-production process, 18 of 200 economies admitted visibly different normalised supporting prices at maximum expansion. At twelve inputs, none did. In 176 of 200 paired comparisons the sparse economy also admitted more price variation when the valuation bound was relaxed by 1%.

The most informative cases involved **goods dropped from the optimal plan**. Each good appeared equally often in the available recipes, yet the growth-maximising mix sometimes stopped both making and using a good. Relative prices among the remaining goods were numerically pinned down. Redistributing just 0.1% of each input total across all goods restored numerical uniqueness in every exceptional case, with almost no change in width at 1% tolerance.

These findings describe this generator. The analytical two-good example below shows that joint production can also leave a range of relative prices when every good remains active.

## 1. What is being measured?

There are $n=12$ goods and $m=24$ processes. The input and output matrices $A,B\in\mathbb R_+^{n\times m}$ have one column per process. Let $x\ge0$ denote process intensities, $p\ge0$ commodity prices, and $M(g)=B-gA$. The growth factor $g$ is gross, so $g=1$ replaces inputs at unchanged scale.

The primal problem seeks the largest $g$ with $M(g)x\ge0$ and $\mathbf1^\top x=1$. At this factor $g_*$ the supporting price set is

$$
P_0=\{p\ge0:\mathbf1^\top p=1,\ M(g_*)^\top p\le0\}.
$$

The unit of each good is fixed across all treatments. Thus $p_i$ is the share of good $i$ in the cost of a basket containing one unit of each good. This is a geometric measure in those units. Changing units while retaining an all-ones basket changes the experiment. No empirical budget weights are assumed.

For a tolerance $\delta\ge0$ define

$$
P_\delta=\{p\ge0:\mathbf1^\top p=1,\ B^\top p\le(1+\delta)g_* A^\top p\}.
$$

The main width statistic is

$$
W_\delta=\max_i\left(\max_{p\in P_\delta}p_i-\min_{p\in P_\delta}p_i\right)
=\max_{p,q\in P_\delta}\|p-q\|_\infty .
$$

Twenty-four linear programmes compute each width. For example, $W_{.01}=0.047$ means the cost share of one good can differ by up to 4.7 percentage points between admissible valuations. The 1% refers to the upper bound on the gross output-to-input value ratio. It is not a reduction in physical growth or a 1% change in every price. This width has an exact linear programming formulation and avoids sampling arbitrary directions to estimate an angle.

## 2. Constructing sparse feasible economies

Generate 200 independent base draws. Each produces all four input counts and all three model variants, giving 2,400 paired cases. In a base draw, hold outputs, input totals, potential input weights, process cost vectors and the sampled commodity fixed. There are two processes with each good as main product.

1. In each of two blocks of 12 processes, assign a mandatory predecessor using the same random directed cycle through the goods. This makes the available technology connected even at low degree.
2. Add successive disjoint supplier matchings, using random costs and minimum-cost assignment among unused edges. Use the first $k=2,4,8,12$ matchings. Every process has exactly $k$ distinct inputs and every good enters exactly $2k$ available processes. Supports are nested. The distribution is not uniform over all regular graphs.
3. Draw each potential input weight uniformly on $[0.5,1.5]$ and renormalise the selected weights to the process input total, drawn uniformly on $[0.4,0.7]$. Existing input coefficients change when new suppliers enter.
4. Each joint process supplies one unit of its main product and a second product in an amount uniform on $[0.10,0.45]$. The secondary products form a random derangement in each block. This gives every good two main and two secondary appearances.
5. The single-output control removes the secondary product while keeping both competing techniques. It changes total output as well as output composition. The concentrated control retains joint production and gives the mandatory supplier 70% of the input total, distributing the rest over the other inputs.

Feasibility is guaranteed by construction. Within the first block alone, the primary output matrix is the identity and the input column sums are at most 0.7. Its input matrix has spectral radius at most 0.7. Any gross expansion strictly below $1/0.7$ can therefore accommodate a positive additional order. Secondary outputs and optional processes enlarge the feasible set. This design omits disconnected economies and it does not fix the expansion factor across cases.

## 3. Results

Each row is a median over 200 draws, except for the count of cases supporting multiple directions. Widths are percentage points of basket cost.

| Production | Inputs | Gross growth factor | Multiple directions | Width at 1% | Width at 5% |
|---|---:|---:|---:|---:|---:|
| Joint | 2 | 2.617 | 18 | 4.69 | 10.93 |
| Joint | 4 | 2.598 | 1 | 4.39 | 10.99 |
| Joint | 8 | 2.576 | 0 | 3.14 | 10.42 |
| Joint | 12 | 2.562 | 0 | 2.73 | 10.10 |
| Single output | 2 | 2.010 | 0 | 2.42 | 7.77 |
| Single output | 4 | 2.006 | 0 | 1.97 | 7.43 |
| Single output | 8 | 1.994 | 0 | 1.49 | 6.83 |
| Single output | 12 | 1.989 | 0 | 1.18 | 5.84 |
| Concentrated joint | 2 | 2.604 | 5 | 2.94 | 9.55 |
| Concentrated joint | 4 | 2.594 | 0 | 2.48 | 9.31 |
| Concentrated joint | 8 | 2.595 | 0 | 2.24 | 9.05 |
| Concentrated joint | 12 | 2.587 | 0 | 2.11 | 8.95 |

In the main joint model the median **paired** difference $W_{.01}(2)-W_{.01}(12)$ was 2.01 percentage points. A percentile interval from 10,000 bootstrap resamples of the 200 complete pairs was 1.75 to 2.35 points. The direction held in 176/200 pairs, compared with 200/200 for single output and 159/200 for concentrated joint production. The intervals measure variation in the chosen generator. The 5% column illustrates why the choice of tolerance matters.

### What selects a price?

For any feasible optimal pair, $p^\top M(g_*)x=0$. Let $J$ be the processes used by a particular optimal $x$ and $S$ the goods with positive physical slack. Every supporting price must satisfy

$$
M(g_*)_{\cdot J}^\top p=0,\qquad p_i=0\ (i\in S),\qquad \mathbf1^\top p=1 .
$$

If these equations have full column rank, at most one normalised supporting price exists. Lower rank alone does not prove multiplicity. We also optimise coordinate ranges. When a good is neither used nor made, its row vanishes on the active columns. Inactive processes can still bound its price.

In the 24 cases with a rank deficit, all had positive width under both very small numerical relaxations. The sets of inputs and outputs of the selected plan agreed in every run. Twenty-two exceptional cases omitted one good, one omitted three, and one omitted five. For those cases the maximum width after normalising only the goods used by the plan was below $3.1\times10^{-7}$. In all other cases all 12 goods remained in the selected plan. These are numerical findings about the computed optima.

**Controlled perturbation.** For the 24 exceptions, replace each input column by $(1-\varepsilon)A_{\cdot j}+\varepsilon\mathbf1(\sum_i A_{ij})/12$ and solve afresh. With $\varepsilon=0.001$, all 24 equality systems became full rank. Median width at a 1% relaxation moved only from 5.550 to 5.545 percentage points. A unique mathematical price direction can still be sensitive to economically small departures from the optimality condition.

**Analytical counterexample.** Let each of three processes consume $(1,1)$ and respectively produce $(2,2),(3,0.5),(0.5,3)$. Maximum growth is two, achieved using the first process. Both goods are active. Supporting prices satisfy $2/3\le p_1/p_2\le3/2$, so normalising their sum to one gives $0.4\le p_1\le0.6$. The width is exactly 0.2. The simulator tests this example. The inactive-goods explanation in the random sample is not a universal theorem.

## 4. What about labour?

The growth calculation above involves no labour objective. To test its relation to labour, draw three independent process requirements $h,r,c$ with standard normal logs. Think of these as hours, an equally ubiquitous comparison input, and independent direct claims. For each vector $a$ separately, solve

$$
\min_{y\ge0}a^\top y\quad\text{subject to }(B-gA)y\ge\mathbf1,
\qquad
\max_{p\ge0}\mathbf1^\top p\quad\text{subject to }(B-gA)^\top p\le a .
$$

Normalise each optimal dual vector to sum to one. Compare valuations using half the sum of absolute differences (total variation). This is separate from the maximum coordinate width above. Different objectives may select different techniques. These are synthetic shadow prices for the same additional net order. They are neither observed market prices nor forecasts.

| Inputs, joint model | Median hours–claims distance at $g=1$ | At $g=0.99g_*$ | Hours beat equally widespread rival at $g=1$ |
|---|---:|---:|---:|
| 2 | 0.332 | 0.0113 | 50.5% |
| 4 | 0.325 | 0.0089 | 50.5% |
| 8 | 0.315 | 0.0073 | 50.5% |
| 12 | 0.320 | 0.0069 | 50.0% |

Near maximal expansion very different objectives give similar valuations. The equally widespread rival is exchangeable with hours by design. Each has half the probability of a non-tie. Labour-specific explanations require an independently justified asymmetry.

**A problem for the random commodity comparison.** Use of a randomly chosen good as an input can be avoidable under technique substitution and joint production. At $g=1$ in the two-input joint model, 192/200 sampled goods had zero minimum intermediate use for the specified positive final order. These comparisons have no normalisable price vector. They are recorded as missing in the commodity distance, never counted as labour wins. This differs fundamentally from propagating a commodity through a fixed Leontief technique. A follow-up should compare compulsory inputs, report avoidance separately and vary the demand basket.

## 5. Numerical checks and reproduction

The solver finds the zero of $\min_{p\in\Delta}\max_j[M(g)^\top p]_j$, where $\Delta$ is the price simplex. The LP multipliers provide the process mix. A safeguarded update uses $p^\top A x$ as the magnitude of the local slope. At all 2,400 solutions the largest primal and dual feasibility violations were below $2\times10^{-11}$. Separate LPs at factors $g_*(1\pm10^{-5})$ confirmed the sign change for every case.

Active-set threshold $10^{-7}$, rank tolerance $10^{-8}$, solver feasibility tolerances $10^{-9}$. The boundary estimate uses a relative relaxation of $10^{-8}$ to avoid infeasibility from rounding. Among full-rank cases the largest measured boundary width was below $1.5\times10^{-5}$. Among deficient cases the smallest exceeded $0.0011$ and survived a second calculation at $10^{-9}$ relative relaxation. This separation is a numerical diagnostic, not an exact arithmetic proof.

Run the following in the extracted directory with Python 3.12, NumPy 2.3.5, SciPy 1.17.0 and pandas 2.2.3. No network or Austrian data required.

~~~bash
python experiment.py --workers 6
python audit.py
python bridge.py
python summarise.py
~~~

The files runs.csv, audit.csv, bridge.csv and summary.csv contain the corresponding outputs. The last three scripts expect the complete default 200 draws. For a small independent check, run the first script with --reps 5 --out quick.csv. Random seeds are derived from 20261220 and the replication number, and the paired bootstrap uses 20261221. A specific matrix pair is recovered with technology(design(rep), k, case) in experiment.py. The main case is 'joint'. The code also checks a two-good Leontief system against the inverse and reciprocal spectral radius.

For the standard primal and dual formulation see [QuantEcon, Von Neumann Growth Model](https://tools-techniques.quantecon.org/von_neumann_model.html). Here processes are columns. The random generator, width, perturbations and tests are exploratory choices for this programme.

## 6. What to do next

Run a factorial design varying the number of techniques, strength of secondary output and input degree separately. Include a family with an independently required positive demand for every good. Compare the rank of the active technology, the price spread on used goods and the minimum cost of avoiding each input. A useful Lean target is the full-rank uniqueness criterion above and its restriction to the active goods. The empirical target is whether the same small links that determine mathematical uniqueness matter for relative prices at realistic tolerances.
