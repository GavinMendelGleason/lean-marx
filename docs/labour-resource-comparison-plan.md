# Does labour fit prices better than comparable resources?

**LeanMarx research plan · 20 December 2026 · Proposed extension to the sparse von Neumann experiment**

## Research question

When labour is close to a price vector, how much of that agreement comes from the production network, how much comes from the widespread use of labour, and how much remains after comparing inputs with similar roles?

The first deliverable is a **complete ranking of resources within each economy**, accompanied by absolute distances and a separate account of which inputs production can avoid. The primary experiment concerns synthetic shadow prices. The Austrian extension concerns observed money values. Report them separately.

## 1. What would 50% tell us?

Fix the technology, demand and reference price calculation. Let $D_h$ and $D_r$ be the distances of labour and a rival resource from that reference. If their joint distribution is invariant under exchanging the labels, then

$$
\Pr(D_h<D_r)=\Pr(D_r<D_h)=\tfrac12[1-\Pr(D_h=D_r)].
$$

There is also a separate arithmetic fact. In a complete round robin among $m$ resources, awarding half a point for ties, the average win rate is exactly 50% in **every** economy. Each pair distributes one point. Individual resources can still finish first or last consistently.

Use both facts as implementation checks. Neither establishes that every resource performs equally well. A first-place finish matters little if all distances are virtually zero.

### What the pilot measured

The earlier joint-production experiment used 200 paired base draws at each input count. At simple reproduction, labour beat its identically generated rival in 50.5%, 50.5%, 50.5% and 50.0% of draws for 2, 4, 8 and 12 inputs per process. At two inputs the independently sampled commodity could be avoided in 192 of 200 draws. Only eight comparisons against that commodity's normalised valuation were defined.

Those 192 cases concern **one sampled commodity per draw**. They do not tell us how many of the twelve goods were avoidable in any given economy. Enumerating all twelve is the first task.

## 2. Freeze the experiment

Use the generator and checks from `sparse-von-neumann.zip`. Put the new work under `experiments/resource_centrality/` and preserve the original pilot outputs.

| Design element | Primary specification |
|---|---|
| Technology | 12 goods, 24 processes, two techniques per main product, joint production |
| Input count $k$ | 2, 4, 8 and 12 inputs per process, with each good used by exactly $2k$ available processes |
| Controls | Single output and concentrated joint production, using the same base draws |
| Replication | Reproduce the 200 existing base draws with seed 20261220. Freeze the analysis before generating 1,000 fresh base draws with seed 20261222. |
| Net demand $d$ | One unit of every good. As sensitivities use positive uneven baskets and one-good orders, separately. |
| Gross expansion $g$ | Simple reproduction $g=1$ first. Compare with $g=0.99g_*$, where $g_*$ is the maximum balanced expansion factor of that economy. |
| Pairing | Reuse the same base technology, random quantities and cost draws across degrees and variants as in the pilot. Only the base draw is an independent replication. |

The old runs are exploratory. Use them to debug definitions and choose numerical tolerances. Record those choices before examining the fresh draws. Never redraw an economy because a result is inconvenient.

## 3. Calculate every resource valuation

Use supplier goods in rows. $A,B\in\mathbb R_+^{n\times m}$ record inputs and outputs per process. $x\in\mathbb R_+^m$ gives process intensities and $d\in\mathbb R_+^n$ the additional net order. Write $M_g=B-gA$.

For any direct requirement $a\in\mathbb R_+^m$, measured per process, solve the primal and dual problems

$$
C_a(d,g)=\min_{x\ge0}\{a^\top x:M_gx\ge d\}
=\max_{p\ge0}\{d^\top p:M_g^\top p\le a\}.
$$

Check feasibility and primal–dual agreement. For each economy, degree, variant, expansion factor and basket, evaluate the following vectors on the same technology.

| Vector | Role |
|---|---|
| $c$ | Independent positive direct claims. Its optimal dual valuation is the common reference. Exclude it from the ranking. |
| $h$ | Positive direct hours in every process |
| $r$ | Independent positive placebo drawn from the same distribution as $h$ |
| $a_j=A_{j,\cdot}^\top$ for every $j$ | Direct intermediate use of commodity $j$. Final delivery of the commodity is excluded. |

The reference is generated independently of the direct hours, although all valuations share the technology. Each objective may select a different technique. This is the intended distinction from measuring all requirements on one fixed production plan.

### A. Separate avoidability from fit

First check whether the order is feasible with all processes. Then delete the processes for which $a_i>0$ and solve the remaining feasibility problem. If the order can still be met, $C_a=0$ and there is no positive resource bill to normalise. Record **avoidable**. Give no win or loss for that comparison.

For feasible orders with an attained minimum this deletion test is exact. A nonnegative sum $a^\top x$ vanishes precisely when every process consuming the resource has zero intensity. Use structural zeros from the generator. Check small positive coefficients separately as a sensitivity.

**Useful proposition for Lean.** Under constant returns and free disposal, avoidability is the same for every strictly positive order at fixed $g$. If the reduced technology can supply $d>0$, multiply its plan by $\max_i d'_i/d_i$ to supply any other $d'>0$. Thus changing the proportions of a positive basket tests price sensitivity. To study changes in indispensability, vary the support of demand, impose capacity constraints, or vary $g$.

For each commodity, additionally solve the $n$ one-good deletion tests. Report the fraction of these orders requiring that input. This distinguishes an input essential to one product from a bottleneck affecting most products.

### B. Measure absolute proximity

Normalise each nonzero price vector with the same strictly positive reference basket $q=\mathbf1_n$, even when the demand basket changes. Define price shares and distance by

$$
s_i(p)=\frac{q_i p_i}{q^\top p},\qquad
D_a=\frac12\sum_i|s_i(p_a)-s_i(p_c)|.
$$

Zero means proportionality. A distance of 0.02 means that moving 2% of the reference basket's expenditure between goods would reconcile the two share vectors. Keep $q$ physically fixed under any change of units. Report $D_h$, each $D_j$, the median commodity distance and their distribution. Record the spread between resource valuations themselves to detect general concentration.

**Multiple dual optima.** For the primary basket $d=q$, use the minimum Euclidean norm point on each optimal share face as a reproducible representative. The normalising denominator is the optimal objective. Verify the optimum first, then minimise squared shares subject to the same constraints and objective. For other baskets normalise the face using $u=p/(q^\top p)$ and $t=1/(q^\top p)$, imposing $q^\top u=1$, $M_g^\top u\le ta$ and $d^\top u=tC_a$. Minimise squared shares in $u$.

Check sensitivity by computing coordinate ranges on each ambiguous optimal face. Half the sum of share ranges bounds its total variation diameter. Flag a pairwise ordering as unresolved if its distance gap is no larger than the sum of the two candidate diameter bounds plus twice the reference bound. Preserve unresolved counts and show worst- and best-case ranks. Keep the original solver-selected valuation only for reproducing the pilot.

### C. Rank labour without hiding the denominator

Let $J$ be the commodities with a defined normalised valuation. For each economy calculate

$$
R_h=\frac{\#\{j\in J:D_j>D_h\}+\tfrac12\#\{j\in J:D_j=D_h\}}{|J|},
\qquad
\Delta_h=\operatorname{median}_{j\in J}D_j-D_h.
$$

High $R_h$ and positive $\Delta_h$ favour labour. Report $|J|/n$ alongside both. When $J$ is empty, both statistics are undefined. When only one rival survives, label it a single comparison. Publish the entire distribution of denominators, including zeros. Rank the placebo on the same $J$ and report its margin alongside labour's.

Use a separate complete round robin among all defined candidates to verify the 50% identity. Do not mix the placebo into the commodity denominator of the primary labour rank.

## 4. Distinguish ubiquity, concentration and indispensability

Measure each resource before consulting the reference-price scores.

| Property | Measure |
|---|---|
| Ubiquity | Fraction of available processes with positive direct use |
| Concentration | Sum of squared shares of direct use across processes in the generator's fixed activity units |
| Indispensability | Full-order deletion result and fraction of one-good orders blocked by deletion |
| Network position | Number of distinct main products reached directly and through supplier paths, with the path convention recorded |
| Realised dependence | Share of active processes using the input under the reference plan, reported as a secondary outcome-sensitive diagnostic |

**The main identification problem is lack of overlap.** Labour enters all 24 processes. At $k=2$ every intermediate good enters exactly four. No commodity in that treatment matches labour's ubiquity. Fitting a regression across this gap cannot identify a conditional labour advantage.

Run three comparisons in order.

1. **Actual rows.** Rank labour against all eligible commodity rows at each degree. This describes the combined effect of all structural differences.
2. **Controlled substitutions.** For each row, keep its nonzero magnitudes and randomise their process positions. Separately put labour intensities on that row's support, and on a uniformly sampled support of the same size, using the same selected magnitudes. Recompute avoidability after each intervention. Keep $A,B$ unchanged. These are artificial requirements and do not change production recipes.
3. **Common support.** In the dense treatment, compare labour with ubiquitous commodity rows. In a second generator allow selected goods to enter every process while retaining sparse inputs elsewhere. Preserve each process's input count and total. Compare resources within the same economy, requiring equal support counts, equal one-good deletion counts and concentration within 10% of labour's. Report coverage before interpreting results. Repeat at 5% and 20%. If no adequate matches exist, report the comparison as unidentified.

Use the same interventions on the placebo. If a resulting advantage follows whichever input receives the labour-like structure, that is evidence for a structural explanation. A residual in this synthetic model warrants a search for remaining asymmetries, including the fact that a commodity row also helps define the technology. Labour has no special institutional role in the baseline generator.

## 5. Estimation and interpretation

The primary result is a two-part description at simple reproduction in the joint model. Report the distribution of eligible counts and the distribution of $\Delta_h$ conditional on at least one rival, separately at each $k$. Give equal weight to economies. Also report paired changes in $D_h$ and the rival median from simple reproduction to near-maximal growth. Repeat on the intersection of eligible rivals so that changes in composition are visible.

Use 10,000 paired bootstrap resamples of complete base draws for 95% intervals, with seed 20261223. Report medians and 5th–95th percentiles across economies separately from the sampling uncertainty of the medians. Keep missing comparisons, ties, ambiguous optima and numerical failures distinct. These intervals describe the generator.

| Possible finding | Defensible interpretation |
|---|---|
| All distances collapse while ranks remain dispersed | Shared production geometry explains proximity. A rank alone exaggerates differences. |
| Labour ranks highly but the ubiquitous placebo does too | Ubiquity or another shared property is sufficient in this design. |
| Labour's advantage disappears after restricting support | Investigate coverage and the ability to substitute away from inputs. |
| Most commodities have zero minimum cost | Report indispensability first. There is little basis for a price ranking. |
| Labour consistently beats its exchangeable placebo | Audit label handling, solver selection, leakage and sampling variability before interpreting the result. |
| Observed labour beats comparable inputs in independent data | Test wage coverage, skill mobility and workforce reproduction as competing mechanisms. |

### Austrian follow-up

Use the existing 2019 domestic table to compare embodied hours, electricity, other physical measures and monetary supplier rows separately. Report both the 60- and 63-industry panels. The monetary rows already contain price information. In base-year euro units the observed price vector is constant, so use dispersion of content per euro or normalised share distances. A single observed input-output table does not reveal feasible alternative techniques. Label indispensability under substitution as unobserved until independent process data are available.

## 6. Implementation order and acceptance criteria

| Stage | Output | Check before proceeding |
|---|---|---|
| 1. Reproduce | `DESIGN.md` and pilot comparison | Recover the four joint-model placebo win rates and 192/200 zero-cost cases using the original solver convention. |
| 2. Enumerate | `resources.csv` | One row per resource and scenario, including all 12 commodities, hours, placebo and the reference. Record costs, eligibility, support and solver status. |
| 3. Verify | `test_resources.py` and `faces.csv` | Check deletion against minimum cost, scaling invariance, the two-good nonunique fixture, label exchange, tie handling and the round-robin identity. |
| 4. Compare | `economies.csv` and `matched.csv` | Recompute ranks from raw rows. Show all denominators, unresolved ranks and matching coverage. |
| 5. Validate | `results.md`, seed manifest and machine-readable summaries | Freeze the design, run fresh draws and publish negative or unidentified results alongside positive ones. |

**First figure.** Plot each economy's median commodity distance horizontally and labour distance vertically, with a diagonal of equality. Facet by input count and growth regime. Distinguish draws with few eligible rivals and show the number with none. Points below the diagonal favour labour. Points near the origin indicate general agreement even when labour ranks first.

**First milestone.** Complete the full-resource table for the existing 200 joint-production draws at $k=2$ and $k=12$, at simple reproduction. The immediate decision is whether enough indispensable commodities survive to make any conditional ranking meaningful.

### Companion material

- `sparse-von-neumann.md` and `sparse-von-neumann.zip` contain the previous generator, numerical diagnostics, growth bounds and two-good fixture.
- `random-feasible-economies.zip` contains the fixed-technique comparison and Austrian extracts.
- `labour-centrality-research-programme.md` sets out the wider investigation of reproduction, mobility and price adjustment.

The statistical design and acceptance criteria above are proposed work. Only the explicitly identified pilot results have already been measured.
