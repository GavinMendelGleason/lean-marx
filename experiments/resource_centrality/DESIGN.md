# Resource centrality experiment design

Frozen 20 December 2026 before the fresh seed-20261222 draws.

## Inputs and provenance

- `docs/labour-resource-comparison-plan.md` — research plan.
- `docs/sparse-von-neumann.zip` — original generator and pilot outputs. SHA-256
  `9235757582498ea8dd5c082967ff4a65e11692ac0b46ab720edf117c12b8365a`.
- `docs/random-feasible-economies.zip` — fixed-technique and Austrian extracts.
  SHA-256 `d102ca2ef473e8908badb4832c2f01abf3e7c35a6d4e8378b82e6d4ec9c22106`.

The generator in `generator.py` is byte-for-byte behaviorally identical to
`experiment.py` in the sparse-von-neumann archive. `pilot.py` reproduces the
archive's 200 joint-production draws using the original solver convention.

## Paired technology and seeds

- 12 goods, 24 processes, two processes with each main product.
- Original generator: two blocks, mandatory predecessor cycle, successive
  disjoint supplier matchings, input weights uniform on `[0.5, 1.5]`
  normalized to process budgets uniform on `[0.4, 0.7]`, secondary output
  uniform on `[0.10, 0.45]` with a derangement per block.
- Degrees `k in {2, 4, 8, 12}`; every process has `k` inputs and every good is
  used by `2k` available processes.
- Variants: `joint` (primary), `single` (no secondary output), `concentrated`
  (mandatory predecessor receives 70% of input budget).
- Existing draws: seed `20261220`, `rep = 0..199`, paired across all degrees
  and variants.
- Fresh draws: seed `20261222`, `rep = 0..999`, the same generator function and
  pairing. No draw is regenerated because of its result.
- Bootstrap: fresh seed `20261223`, 10,000 complete-base-draw resamples.
- The pilot reproduction uses the original archive's solver convention
  (`shadow_original`, simple growth `g = 1/g*` and `0.99`). It is kept
  separate from the new valuation tables.

## Frozen run grid

Primary synthetic experiment:

- Joint variant, `k in {2, 4, 8, 12}`, net demand `d = 1_12`.
- Growth regimes: simple reproduction `g = 1` and near maximal
  `g = 0.99 g*`, with `g*` solved by `frontier` for the same technology.
- Existing 200 draws and fresh 1,000 draws.
- Every scenario evaluates reference claims `c`, hours `h`, independent
  placebo `r`, and all twelve commodity rows `a_j = A[j, :]`.
- One-good deletion counts are computed for every resource (the 12 commodity
  rows are the primary use; hours, placebo and reference delete every process).

Controls and sensitivities:

- Existing 200 draws: all three variants across `k`, simple and near-max
  growth, uniform basket.
- Sensitivity positive uneven basket: `d = (1, 2, ..., 12)` on the existing
  200 joint draws at `k = 2, 4, 8, 12`, simple growth.
- One-good sensitivity: `d = e_i` for each good `i` on the existing 200 joint
  draws at `k = 2, 12`, simple growth.
- Common-support generator: for existing 200 draws, at each sparse degree
  `k in {2, 4, 8}`, selected goods are the base draw's `target`
  `[target]`; at `k in {4, 8}` also run `[target, (target+1) mod 12]`.
  Selected goods enter every process; remaining `k - len(selected)` inputs
  are the highest-ranked non-selected goods for that process; input weights
  are normalized to the original process budget, preserving process input
  count and total.
- Controlled substitutions: existing 200 joint draws at `k = 2, 12`, simple
  growth, uniform basket.

## Valuation and avoidability

For net-production matrix `M_g = B - g A` and direct requirement `a`:

```
min_{x >= 0} a^T x  s.t. M_g x >= d
max_{p >= 0} d^T p  s.t. M_g^T p <= a
```

Both primal and dual are solved with `scipy.optimize.linprog(method="highs-ds",
primal_feasibility_tolerance=1e-9, dual_feasibility_tolerance=1e-9)`. A
resource valuation is eligible only when the full order is feasible, primal
and dual statuses are `ok`, primal/dual agreement and feasibility residuals are
within `1e-7`, and the minimum cost exceeds `1e-10`.

Avoidability: first check feasibility with all processes. Then delete every
process with `a_i > 0` (structural zeros, tolerance `0.0`) and solve the
remaining feasibility problem for the same order. The generator's smallest
positive input coefficient is above `1.5e-2`; a structural-zero sensitivity
with a `1e-6` positive floor changes deletion, confirming that exact zeros are
decisive and not numerical artefacts. If feasible, the minimum
cost is zero and the resource is recorded as `avoidable`, with no normalised
price and no win/loss. If infeasible and the minimum cost is positive, it is
eligible. For each resource, one-good deletion tests solve the same deletion
problem for every `d = e_i`, reporting blocked/evaluated fraction.

Reference `c` is always the independent positive claims vector; it is excluded
from the commodity ranking and from the round-robin candidate set. Hours `h`
and placebo `r` are independent lognormal vectors from the generator; they are
exchangeable by construction.

## Distances, optimal faces and unresolved orderings

For nonzero price vector `p`, with `q = 1_12` fixed physically:

```
s_i(p) = q_i p_i / (q^T p)
D_a = 0.5 * sum_i |s_i(p_a) - s_i(p_c)|
```

For the primary basket `d = q`, the representative is the minimum Euclidean
norm point on the optimal share face: minimize `||s||^2` subject to `s >= 0`,
`q^T s = 1`, `M_g^T s <= a/C_a`, where `C_a = d^T p = q^T s`. For an arbitrary
basket, minimize `||u||^2` over `u, t >= 0` subject to `q^T u = 1`,
`d^T u = t C_a`, `M_g^T u <= t a`, with `u = p/(q^T p)` and
`t = 1/(q^T p)`. The minimizer is solved with SLSQP (`ftol = 1e-12`), with a
scipy `trust-constr` linear-constraint fallback when SLSQP fails or violates a
constraint; the result is checked against the linear constraints and the
solver-selected optimum. The
solver-selected valuation is kept only for pilot reproduction.

Coordinate ranges on each generated face solve 24 LPs (min/max each
coordinate). `diameter_bound = 0.5 * sum_i (max_i - min_i)`. A pairwise
ordering is unresolved when its distance gap is larger than the tie tolerance
`1e-9` and no larger than the sum of the two candidate diameter bounds plus
twice the reference diameter bound. Unresolved counts and best/worst ranks are
recorded. Ties have absolute distance gap at most `1e-9` and split half a
point.

## Ranking and round robin

Let `J` be the committed commodity rows with eligible normalised valuations.
The commodity denominator is `|J|`, reported alongside `D_h`, `Δ_h`, and
`|J|/12`; an empty `J` makes both rank statistics undefined, and `|J| = 1` is
labelled a single comparison.

```
R_h = (#{j in J: D_j > D_h} + 0.5 * #{j in J: D_j = D_h}) / |J|
Δ_h = median_{j in J} D_j - D_h
```

High `R_h` and positive `Δ_h` favour hours. The placebo is ranked on the same
`J` and its margin `R_h - R_r`, `Δ_h - Δ_r` is reported. A separate complete
round robin among all defined non-reference candidates (`hours`, `placebo`,
eligible commodities) awards one point per pair (half each on ties); the
average win rate over resources is checked to equal 50% in every economy:
`win_rate = points / (m - 1)`, so the mean is exactly 0.5.

## Structural measures

- Ubiquity: fraction of the 24 processes with `a_i > 0`.
- Concentration: `sum_i (a_i / sum_j a_j)^2` across processes in the
  generator's fixed activity units.
- Indispensability: full-order deletion result and fraction of one-good
  orders blocked by deletion.
- Network position: start from direct main products of processes with
  `a_i > 0`; process `j` has main product `j mod 12`; an edge `u -> v` means a
  process with main product `u` consumes good `v`; report the size of the
  upstream closure including direct products.
- Realised dependence: share of active processes (`x_ref > 1e-7`) in the
  reference claims plan that use the resource; secondary diagnostic.

## Controlled substitutions

For each commodity row `j` with support `S` (size `s`) and magnitudes `m`:

- `actual`: the original commodity row.
- `row_randomized`: place the `m` magnitudes on a uniformly drawn support of
  size `s` (a random permutation of the magnitudes on that support).
- `labour_on_row_support`: place `h[S]` on `S`, zero elsewhere.
- `labour_on_random_support`: place the same selected magnitudes `h[S]` on a
  uniformly drawn support of size `s`, zero elsewhere.
- `placebo_on_row_support` and `placebo_on_random_support`: the same two
  interventions using `r[S]`.

`A`, `B` and the reference technology are unchanged. Avoidability is
recomputed after every intervention. The intervention's distance is ranked
against the original scenario's `J` without redefining `J` per intervention.
Sampling uses a deterministic RNG seeded by `(seed, rep, k, case, basket)`.

## Matching coverage

For each scenario, a commodity row matches hours when its support count equals
hours' support count, its one-good blocked count equals hours', and its
concentration is within `tol * |hours concentration|` for `tol in {0.05, 0.10,
0.20}`. Report eligible-commodity coverage and mark a tolerance unidentified
when no matched commodity exists. Dense `k = 12` and the common-support
generator provide the cases where ubiquitous commodity rows can exist.

## Numerical tolerances and software

- Active process threshold `1e-7`; cost threshold `1e-10`; certificate check
  `1e-7`; tie tolerance `1e-9`.
- Solver: SciPy 1.18.1 / HiGHS `highs-ds`; NumPy 2.5.5; pandas 3.1.2;
  Python 3.12.3 in this execution environment. The repository dev shell was
  unavailable (`/nix/var/nix/daemon-socket/socket: Permission denied`), so the
  Python scripts were run with the local venv using those versions; the
  original pilot was run with the same SciPy/NumPy APIs.

## Outputs

- `pilot_reproduction.csv`, `pilot_comparison.md`
- `resources.csv`, `faces.csv`, `economies.csv`, `matched.csv`
- Large raw tables `resources.csv` and `faces.csv` are archived in git as
  `resources.csv.gz` and `faces.csv.gz`; decompress them before rerunning
  `report.py`.
- `seed_manifest.json`, `summary.json`, `results.md`, `first_figure.png`
- `test_resources.py` focused checks

## Interpretation rules

A rank alone is not evidence of proximity: report absolute distances,
denominators, ties, unresolved comparisons and avoidability first. Report
negative, unidentified and numerical-failure outcomes. Synthetic shadow
prices describe the generator and the specified demand; they are not observed
Austrian prices or forecasts. A single observed Austrian table cannot identify
substitution indispensability.
