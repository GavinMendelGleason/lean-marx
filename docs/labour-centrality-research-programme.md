# Why might prices track labour?

## A research programme on production, workforce reproduction and financial viability

**LeanMarx · Research design · 18 December 2026**

**Central question.** Can a society in which producers set their own prices nevertheless generate relative prices close to embodied labour time? Under what conditions does the same explanation favour electricity, another resource, or a weighted combination of skills?

**First decision.** Establish whether the reproduction of different kinds of labour yields a common measure close to an hour of ordinary work. In parallel, calculate how much of the observed price fit follows mechanically from having to cover a large expense. Only then ask whether competition draws prices back towards that measure.

The programme has three possible successes. Each would justify a different claim in a paper.

| Claim | Decisive evidence | What remains open |
|---|---|---|
| A. Labour is a physical opportunity cost. | A theorem identifies when embodied hours support the feasible production frontier. | Whether firms price along that direction. |
| B. Relative prices typically lie close to embodied hours. | Labour beats comparable resource measures across independently specified economies and held-out observations. | Whether the economy corrects deviations. |
| C. Labour regulates price adjustment. | Predetermined changes in labour requirements or mobility predict subsequent relative price movements beyond competing explanations. | Which institutions transmit the adjustment and over what horizon. |

The primary rival is **ordinary cost recovery**. If the results follow from imposing a sufficiently large bill for any input, that is an informative explanation of price proximity. A labour-specific theory must also explain why the bill is large, why pay per hour is sufficiently similar, or why labour reallocates differently from other inputs.

## 1. Starting evidence and the open problem

Cockshott and Cottrell compare labour with alternative value bases. Kliman asks how much apparent agreement follows from the common scale of industry output. Zachariah's 2006 argument suggests that combining suppliers smooths differences in surplus relative to pay, with a further assumption about hourly wages. Zachariah and Cockshott derive a valuation from the reproduction of a redeployable workforce. The research question here concerns the missing connection between such a valuation and money prices.

### What the Austrian pilot established

The working paper reports a coefficient of variation across 60 Austrian industries of **0.553** for domestic embodied hours per euro, **1.248** for electricity and **1.478** for net domestic energy used up. These are cross-sectional measurements using the 2019 accounts. The pilot below asks a different question with a different loss function.

Hold the domestic technology fixed. Express each industry's output in units worth one euro in the base year, so the observed price vector is all ones. Normalise every candidate valuation to the same full household basket. Find the smallest possible maximum change in any of the 63 relative prices that allows electricity to tie or beat hours on the 60 scored industries.

| Restriction on producer accounts | Smallest maximum change |
|---|---:|
| Nonnegative prices and basket normalisation | 16.66% |
| Also cover domestic intermediate inputs | 16.66% |
| Add the largest feasible uniform hourly charge | 16.97% |
| Use industry compensation including imputed own labour instead | 17.31% |
| Freeze all components except positive adjusted operating surplus | 39.78% |
| Allow the same total to move, allocated proportionally to each industry's post-payroll remainder | 34.97% |

Three observations determine the design.

1. **The uniform-wage guarantee fails.** A common hourly charge would have to absorb 89.05% of the basket cost to guarantee labour's lead against every possible allocation of remaining claims. The largest common charge consistent with observed prices and nonnegative remainders absorbs 20.95%. Agriculture binds at €12.55 per hour. This is a restriction on a hypothetical common charge. The sector-specific imputed payroll share is 44.45%.
2. **The observed distribution of surplus looks ordinary under one benchmark.** In 326 of 1,000 reallocations of the movable fractions of post-payroll claims, the minimum price change was at least as large as observed. The exercise preserves the total movable amount. It supplies a sensitivity comparison without a population sampling model.
3. **The choice of industries matters.** Restoring utilities alone raises the imputed-payroll result from 17.31% to 135.12%. Scoring all 63 raises it to 128.37% relative to the original 60. The main panel omits utilities, refining and household employers. All 63 remain in every production calculation. Report both panels and a loss less sensitive to extreme observations.

The household basket covers domestic purchases by households generally. It does not measure the cost of reproducing an employed worker. The positive-surplus calculation holds observed losses fixed. Neither calculation measures the long-run solvency of individual firms.

**Implication.** The Austrian accounts rule out a strong sufficiency claim for the simple common-wage model under this metric. They leave open a statistical tendency, a skill-weighted account and a dynamic mechanism.

## 2. A model with explicit units

Start with one fixed technique per good, supplier industries in rows, all vectors interpreted as columns. Let $n$ count goods and $k$ count types of labour. The repository reserves $B$ for the make matrix and $M$ for net output. Here $C$ denotes workforce reproduction and $A_c$ the technology after including it.

| Symbol | Type | Interpretation |
|---|---|---|
| $A$ | $\mathbb R_+^{n\times n}$ | $A_{ij}$ units of input $i$ per unit of good $j$ |
| $x,d$ | $\mathbb R_+^n$ | Gross production and net order, in physical units per period |
| $\ell,e$ | $\mathbb R_+^n$ | Direct hours and physical energy per unit of output |
| $L,G$ | $\mathbb R^{n\times n}$ | $L=(I-A)^{-1}$ and $G=L^\top$ |
| $F$ | $\mathbb R_+^{n\times k}$ | $F_{ig}$ hours of type $g$ per unit of good $i$ |
| $C$ | $\mathbb R_+^{n\times k}$ | $C_{ig}$ units of good $i$ required per available working hour of type $g$ |
| $p$ | $\mathbb R_+^n$ | Currency per unit of each good |
| $w$ | $\mathbb R_+^k$ | Employer cost per hour of each type |
| $s$ | $\mathbb R_+^n$ | Remaining direct claims per unit, when all are nonnegative |
| $q$ | $\mathbb R_+^n$ | A fixed reference basket defining the monetary unit, $q^\top p=1$ |

### 2.1 Production before money

Assume $\rho(A)<1$. Then $L\ge0$. Every $x\ge0$ satisfying $(I-A)x\ge d$ satisfies $x\ge Ld$, and $Ld$ attains the bound. For any additive direct requirement $a\ge0$ the minimum total is $(Ga)^\top d$.

A transferable workforce of $T$ hours therefore permits precisely the orders satisfying

$$
v^\top d\le T,\qquad v=G\ell .
$$

At a strictly positive point on that binding frontier, $v$ gives the normal direction. If energy supply also binds, $u=Ge$ contributes another normal. With separate labour pools, the constraints are $F^\top Ld\le T_{\rm types}$. The labour embodied in an order is then a vector. Relative scarcity can change its valuation across orders.

**Boundary of the theorem.** Universal use of labour alone cannot distinguish it from another additive input. Once techniques can be substituted or joint production is allowed, revisit the minimum-cost programme and test whether a single supporting valuation exists across orders.

### 2.2 Reproducing one transferable workforce

Let $b\ge0$ be a commodity bundle per working hour, including an explicit allocation of lifetime training and maintenance costs. Producing $x$ requires $\ell^\top x$ hours, so replacing those services requires $b\ell^\top x$ goods. In this closed model, $d$ now denotes net output **after** reserving the workforce bundle. Avoid counting the same consumption again in $d$.

$$
A_c=A+b\ell^\top,\qquad \theta=b^\top v .
$$

The dimensionless scalar $\theta$ counts the hours required to reproduce one hour. Below one the closed system can support arbitrary nonnegative additional orders. At one there is no room for an additional order requiring positive embodied labour. Above one the stipulated workforce cannot sustain a positive scale of work from its own output.

For $\theta<1$ the inverse is

$$
(I-A_c)^{-1}=L+\frac{Lb\,v^\top}{1-\theta}.
$$

**A testable consequence.** Two orders requiring the same embodied hours generate the same extra gross-production vector for workforce replacement, even if their ordinary intermediate demands differ. At fixed $A,\ell$ and a fixed basket composition scaled towards the critical point, this term dominates for a fixed order of positive labour content. Whether the economy is near that limit is an empirical question.

### 2.3 Reproducing different kinds of labour

Now let $\ell=F\mathbf1_k$. Define

$$
A_c=A+CF^\top,\qquad K=F^\top LC\in\mathbb R_+^{k\times k}.
$$

Read column $g$ of $K$ by following three steps. Take the basket needed for one hour of type $g$. Expand its entire supply chain with $L$. Count hours of each type with $F^\top$. Thus $K_{hg}$ measures hours of type $h$ needed to reproduce an hour of type $g$.

**Proposed formal results.** For $A,C,F\ge0$ and productive $A$, show that $A_c$ is productive exactly when $\rho(K)<1$. In that region prove

$$
(I-A_c)^{-1}=L+LC(I-K)^{-1}F^\top L .
$$

The inverse identity follows by multiplication. For the productivity equivalence, prove the reverse direction using $(I-K)^{-1}=I+F^\top(I-A_c)^{-1}C$ and the nonnegative-inverse criterion. Separate the elementary inverse identities from the spectral theorem in Lean.

**Which vector is relevant?** If the leading root is simple and isolated, let $Kr=\rho r$ and $a^\top K=\rho a^\top$, with $a^\top r=1$. Scale $C$ by $t$ towards $1/\rho$ from below, with $\rho>0$. The potentially unbounded term in the gross-production inverse is

$$
\frac{t}{1-t\rho}\,(LCr)\,(GFa)^\top.
$$

The right eigenvector describes the mix of labour services in the reproduction cycle. The **left** eigenvector supplies the skill weights for a net order. The commodity valuation to compare with unweighted hours is $GFa$, whereas ordinary hours are $GF\mathbf1_k$. Report their distance directly. A large spectral gap by itself cannot establish agreement.

#### A two-good test that every implementation must pass

Take $A=0$, $F=I_2$ and

$$
C=\frac1{10}
\begin{pmatrix}1&3\\1&3\end{pmatrix}.
$$

One hour of the second type takes three times as much of each commodity to reproduce. Here $K=C$ has rank one, with eigenvalues $0.4$ and $0$. Its right direction is $(1,1)^\top$ and its left direction is $(1,3)^\top$. Ordinary embodied hours are $(1,1)^\top$. A single reproduction mode can therefore give a **threefold** valuation difference between goods requiring equal hours.

Replace both columns by $(0.2,0.2)^\top$. Rank and eigenvalues stay unchanged, but now both directions agree with ordinary hours. This pair isolates the question of alignment from the question of dimension. Neither example prescribes a money price.

## 3. From physical requirements to money prices

### 3.1 State the link to wages explicitly

Financial coverage in the simplest model means

$$
p=A^\top p+Fw+s,\qquad s\ge0 .
$$

Exact remuneration of the reproduction bundle would impose $w=C^\top p$. This additional institutional assumption gives $p=A_c^\top p+s$. If employer cost includes taxes or benefits, or households rely on public provision, transfers or a second earner, write those flows separately. Employer cost and take-home purchasing power are different observations.

Under exact remuneration and productive closure,

$$
p=Gs+GF(I-K^\top)^{-1}C^\top Gs .
$$

This is a route from the skill model to a **conditional** price prediction. With $C$ scaled by $t$ as in §2.3, a fixed residual vector with $r^\top C^\top Gs>0$ excites the leading mode. After basket normalisation, prices approach the direction $GFa$. Quantify how accurate this approximation is at the measured scale. Large effects confined to the edge of viability would weaken its relevance to Austria.

Use either explicit wage costs with $A$ or the corresponding closed technology $A_c$. Adding the same wages again after closure double counts reproduction.

### 3.2 Characterise every admissible price

For a fixed direct cost floor $f\ge0$ let $p=A^\top p+f+s$, $s\ge0$. Fix $q^\top p=1$ and assume $z=Lq$ is strictly positive in every component. Set $V_j=G_{\cdot j}/z_j$. Then

$$
p=Gf+\sum_j m_j V_j,\qquad m_j=z_js_j\ge0,\qquad
\sum_j m_j=1-z^\top f .
$$

The representation is exact in both directions. If $z^\top f>1$ no admissible price exists. If some $z_j=0$, a charge on that supplier may escape basket normalisation, so check boundedness before applying this formula.

For a common hourly cost $\omega$, take $f=\omega\ell$, $H=v/(q^\top v)$ and $\tau=\omega q^\top v$. The normalised price region is

$$
\mathcal P_\tau=\tau H+(1-\tau)\operatorname{conv}\{V_1,\ldots,V_n\},
\qquad 0\le\tau\le1 .
$$

The monetary share $\tau$ equals the physical reproduction coefficient $\theta$ when the real wage bundle is $b=\omega q$ in the chosen units. They can otherwise differ. Exactly the same contraction applies to another common-priced primary input. A household expenditure basket used to fix units cannot establish the biological or social requirements of a labour force.

**Lean distinction.** The existing labour-minimisation dual imposes $(I-A)^\top p\le\ell$. The monetary coverage condition imposes $(I-A)^\top p\ge f$. Give them separate definitions and explicit units.

### 3.3 Find when the ranking is guaranteed

For a rival valuation $E=Ge/(q^\top Ge)$ and fixed scoring weights $\pi_i\ge0$ summing to one, define

$$
D(p)=\sum_i\pi_i\left[(p_i-E_i)^2-(p_i-H_i)^2\right].
$$

Positive $D$ favours hours. The quadratic terms in $p$ cancel, so the worst case over the simplex occurs at a vertex. Write $a_0=\min_j D(V_j)$ and $c_0=D(H)$. For $a_0<0<c_0$ the exact share required for a weak guarantee is

$$
\tau_*=\frac{-a_0}{c_0-a_0}.
$$

Prove the vertex formula first, including ties and degenerate cases. Separately compute the maximum admissible common charge at observed prices. When the guarantee fails, return a witness price and the claims that support it. For each witness distinguish the smallest maximum price change from the smallest redistribution of claims. A tiny reallocation can create an enormous price spike in a small industry.

### 3.4 Decompose the deviation from ordinary hours

For strictly positive embodied hours $v_i$ and a fixed reference hourly cost $\bar w>0$,

$$
\frac{p_i}{v_i}-\bar w
=
\frac{[GF(w-\bar w\mathbf1_k)]_i}{v_i}
+
\frac{[Gs]_i}{v_i}.
$$

The first term measures the effect of workforce composition and pay differentials. Split the second into imported costs, taxes net of subsidies, capital consumption, financing where measured, and remaining surplus using mutually exclusive accounts. Signed components are permissible in this identity. The simplex theorem requires a nonnegative remainder after the chosen floor.

Report variances **and covariances**. A large skill premium may offset a small operating surplus. For comparisons with the earlier investment study retain its separate log measure $\epsilon_i=\log(p_i/v_i)-\log\operatorname{median}_j(p_j/v_j)$. The additive identity above is in levels. No estimate of the return on additional capital follows from it alone.

## 4. First experiment to run

**Question.** Does a common reproduction structure make ordinary hours a better guide to relative prices than another comparably distributed input receiving the same aggregate claim?

Start with an entirely synthetic test. Reveal the Austrian calibration only after the simulation rules have been frozen. The Austrian 2019 outcomes are already known and remain exploratory.

### 4.1 Paired design

1. **Verify the two exact examples.** Recover both left and right directions, their associated commodity measures, the inverse formula and the price normalisation. Permuting skill labels must leave commodity predictions unchanged.
2. **Generate productive technologies.** Use 30 goods, four skill types and 1,000 independent base economies per network family. Use seed 20261218 and record the random generator and software versions. For each input column draw its sum uniformly on $[0.15,0.75]$, then distribute it with Dirichlet weights of parameter one over either all suppliers or five sampled suppliers. This ensures productivity in the chosen units. Add a clustered family as a sensitivity check.
3. **Generate hours and a rival before prices.** Draw positive direct hours from a lognormal distribution with log mean zero and log standard deviation one. Assign each industry's hours across skills with a symmetric Dirichlet draw of parameter one. Form a placebo resource by permuting direct hours across goods. For the exchangeability control randomise which of the two vectors is called labour. Generate any accounting price used for that control independently of this label.
4. **Change the reproduction structure within each economy.** Compare identical columns of $C$, proportional columns with multipliers $(1,1,1,3)$, and independently drawn consumption mixes of equal total size in base units. Use a uniform basket composition in the first two cases and Dirichlet compositions in the third. Scale the entire matrix to $\rho(K)\in\{0.25,0.60,0.90,0.98\}$. This grid tests sensitivity to proximity to the boundary. It is not a calibration of Austrian reproduction.
5. **Generate prices in two separate ways.** In the physical closure model draw positive direct residuals independently of labour, solve $p=(I-A_c^\top)^{-1}s$, then normalise prices and claims together. In the fixed-share model use the simplex in §3.2. Give each candidate input the same share in turn, use identical draws of the remaining basket contributions, and compare the two resulting economies. Use shares 0.20, 0.45 and 0.70 and symmetric Dirichlet concentrations 0.25, 1 and 10 for the normalised residual contributions. Use the same strictly positive reference basket throughout each pair.
6. **Run an exact symmetry check.** Replace labour with its placebo everywhere in the reproduction rule and repeat with the same skill fractions and target spectral radius. If whichever input receives the privileged role wins equally often, the experiment has measured the imposed institution. The economic explanation must then account for why labour occupies that role.
7. **Separate resource production from resource use.** Add a produced electricity sector, then an external fuel constraint. Compare delivered electricity throughput, primary energy and the external charge in separate runs. Charging for electricity as both an intermediate purchase and a primary expense would rig the comparison.

For the baseline use the uniform reference basket and equal scoring weights, normalising candidate profiles separately within every economy. Draw one common vector of lognormal residuals per economy with the same log parameters as hours, independently of other draws. In sensitivity runs vary concentration, network density and correlation between technology and labour. Record failures and condition numbers. Regenerate no draw solely because it gives an inconvenient result.

### 4.2 Measures and decisions

| Measure | Interpretation |
|---|---|
| Paired difference in $D$ between reproduction regimes | Change in the relative fit of hours when workforce structure changes |
| Weighted RMS distance between normalised $GFa$ and $GF\mathbf1_k$ | Whether a skill valuation reduces to ordinary hours |
| Distance of prices to $GFa$, hours, integrated payroll and matched controls | Which quantity explains proximity |
| Spectral radius, subdominant modulus, singular values and finite-scale approximation error | Whether one mode is actually informative at the observed scale |
| Worst-case gap, minimum reversal band and fraction of draws with $D>0$ | Logical guarantee, local robustness and generator-dependent frequency |
| Mean absolute centred log error on positive common support | Sensitivity to outliers and the choice of units |

Use the **base economy** as the uncertainty unit. Report paired estimates, medians, 5th and 95th percentiles and 95% bootstrap intervals resampling complete economies within each family. Record ties explicitly. A Monte Carlo interval describes the generator. It supplies no sampling interval for Austria.

**Decision rules**

- If the exchangeable control favours either label systematically, stop and inspect the generator and scoring code.
- If the weighted measure succeeds while ordinary hours fail, advance a theory of differentiated labour. Report which weights are needed and whether they can be independently measured.
- If synthetic labour and its matched rival perform symmetrically after exchanging their roles, retain the general cost-coverage result and focus further work on mobility and institutions.
- If an advantage appears only at $\rho(K)=0.98$, require independent evidence of comparable proximity to criticality before using it as an Austrian explanation.
- Advance the strongest labour-specific claim only after the effect survives matched controls, alternative losses and held-out real data. Publish informative counterexamples even if the main conjecture fails.

## 5. Austrian research programme

### 5.1 Identify the missing quantities

Begin with three to six occupational groups that can be consistently observed across industries. Choose the grouping before inspecting relative price fit. Aggregated input-output tables cannot identify $F$ and $C$ separately.

| Required observation | Proposed source or construction | Main risk |
|---|---|---|
| Hours by occupation and industry | Investigate Austrian labour force survey tabulations, reconcile with national accounts hours | Survey sparsity, second jobs and self-employment |
| Compensation by occupation | Earnings data, collective agreements and employer contributions | Confusing bargaining outcomes with skill requirements |
| Consumption by worker household | Household budget microdata or published cross-tabs, mapped from consumption categories to products | Household sharing, transfers, wealth and imports |
| Education and replacement cost | Training inputs, public expenditure, completion rates and expected lifetime working hours | Counting training twice or assuming every observed expenditure is necessary |
| Transfers between tasks | Matched worker transitions, retraining durations and vacancy data | Selection into occupations and unobserved skill differences |
| Price and quantity responses | Matched producer price series, output volumes, employment and capacity indicators | Product composition, quality change and common shocks |
| Financial viability | Sector accounts first, then firm accounts, credit constraints, entry and exit if available | Sector averages hide losses, cross-subsidies and selection |

Verify years, licensing, resolution and correspondence tables before promising a panel. Publish a data-availability matrix identifying observed cells, inferred cells and missing cells. If microdata are inaccessible, report a range over admissible occupational allocations. Do not recover skill weights from prices and then cite their price fit as independent confirmation.

Build three versions of $C$ from a common baseline basket, observed expenditure by worker group, and a needs-based bundle including amortised training. Treat spending by high earners as a possible consequence of higher pay. Include imported requirements explicitly or label the object domestic labour. Track publicly provided services separately from wages. With a fixed $F$ compare all three versions before adding flexibility.

### 5.2 Model transferability rather than assuming it

A common consumption bundle, a common wage and an ability to change occupations are three distinct hypotheses. The matrix $K$ describes replacement requirements. It contains no observations of worker movement.

Represent skills as nodes in a directed graph. A transition $g\to h$ takes time, consumes training resources, and may have limited capacity. Starting with an observed workforce, calculate the minimum resources needed to fill an additional order at one quarter, one year and five years. Compare three cases.

- **Fixed pools.** Each occupation has its own available hours.
- **Observed transitions.** Conversion is limited by measured flows, delays and training requirements.
- **Frictionless pooling.** All hours are interchangeable at one-for-one efficiency.

Verify that expanding the allowed transition set cannot increase the minimum cost of a fixed feasible order with an unchanged objective. Under frictionless pooling and identical hours, recover the common labour budget. Test the hypothesis that longer horizons reduce dispersion in the shadow costs of comparable skills. Persistently distinct costs would favour a multi-dimensional account.

### 5.3 Test financial adjustment over time

Freeze a baseline technology before evaluating subsequent prices. Construct separate predictions from embodied hours, integrated pay, energy exposure, ordinary costs plus margins, and required returns on capital advanced with turnover. Include a lagged-price benchmark. Score on common products and horizons using information available at the forecast date.

A first dynamic study would use independently dated wage settlements and energy shocks. Map pre-event exposure through the supply network. Ask whether more exposed industries adjust prices, hours, hiring or margins sooner, and whether labour mobility predicts the differences after controlling for direct and integrated payroll exposure.

For a complementary test, estimate the association between initial $\epsilon$ and subsequent changes in relative prices, productivity and capacity **separately**. A falling price-to-hours ratio could reflect cheaper output, rising labour requirements or a changing product mix. Use independent price indices where possible, pre-event trends, placebo dates, demand controls and alternative baseline periods. Explicitly test for mechanical mean reversion when a baseline price enters both sides of the regression. Report predictive associations unless the identifying assumptions for a causal interpretation hold.

Allow temporary losses. In a firm-level extension track cash receipts, wage commitments, input purchases, debt service, available credit and initial liquidity over multiple periods. Model the division of distributable income between consumption and investment, with an explicit delay from investment to added capacity. Compare adjustment with and without entry, exit and reinvestment. Keep marginal investment returns separate from average sector profitability.

## 6. Implementation and deliverables

### Lean work

The starting point is the inspected LeanMarx checkout at base commit `1f8bee5`. Existing results in `LeanMarx/Production/Leontief.lean` include `leontief_optimal_plan` and `leontiefCost_eq_dot`. Review the existing `Production/Kliman/` results on scale, resource mixing, permutation and productive witnesses before introducing new declarations.

The following files are proposed under `LeanMarx/Production/`.

| Order | Module | Acceptance criterion |
|---|---|---|
| T1 | `Reproduction.lean` | Prove the one-type inverse and equal-hours replacement identity with explicit nonnegative inverse hypotheses. |
| T2 | `ViablePrices.lean` | Prove both directions of the normalised price representation, the common-charge contraction and the zero-slack boundary. |
| T3 | `PriceComparison.lean` | Prove cancellation in the difference of squared losses, the finite vertex bound and the sharp threshold with its hypotheses. |
| T4 | `LabourTypes.lean` | Prove both rectangular inverse identities and the two exact examples. Prove reduction to one type when all reproduction columns agree. |
| T5 | `ReproductionSpectrum.lean` | Establish the productivity equivalence under a stated spectral criterion. Treat the asymptotic mode statement as a separate task with explicit hypotheses. |
| T6 | `SkillMobility.lean` | Prove feasible-set inclusion under relaxed transitions and recover the pooled special case under one-for-one conversion. |

Use the repository's nonnegative two-sided inverse witnesses before introducing spectral machinery. Follow `AGENTS.md`, import each new module in `LeanMarx.lean`, extend the notation guide, build with `nix develop -c lake build` and inspect `#print axioms` for every public theorem. No proof placeholders. The new results in this document are mathematical arguments and proof targets. Lean verification remains to be done.

### Dependency order

| Stage | Depends on | Output and decision |
|---|---|---|
| A. Freeze the baseline | Existing pilot | Reproduce the Austrian tables and fix loss functions, panels and data versions. |
| B. Establish the mechanisms | Can start alongside A | T1–T4 and exact numerical fixtures. Check both the common and differentiated cases. |
| C. Run the synthetic experiment | B's equations and fixtures | A paired comparison by generator family. Decide which mechanism warrants calibration. Formal proofs can continue in parallel. |
| D. Audit Austrian data | Can start alongside A | A concordance, access assessment and identified ranges for $F,C$ and mobility. |
| E. Calibrate and validate | C and D | Compare ordinary hours, skill weights and cost controls on held-out data. |
| F. Test adjustment | E and an independently dated panel | Evidence on price changes, labour reallocation, investment and survival. |

### First deliverable for a repository contributor

Create `experiments/labour_reproduction/` alongside `experiments/labour_energy/`. Preserve the existing Kliman design and the 2019 inputs. Keep the synthetic generator and calibration separate.

- [ ] Write `DESIGN.md` recording primary comparisons, random seeds, tolerances, exclusions, uncertainty unit and decision rules.
- [ ] Implement the two-good examples with exact rational arithmetic. Verify the inverse and the price equations independently by direct solution.
- [ ] Add regression tests for one skill, equal columns, permuted skill labels, a zero-exposure supplier, a binding wage constraint and a nonproductive closure.
- [ ] Reproduce the Austrian pilot from the archived scripts. Report any deviations before extending it.
- [ ] Run the synthetic comparisons and retain one row per economy and treatment, including diagnostics and failures.
- [ ] Produce a short results note with three figures showing ordinary versus weighted hours, fit against the reproduction radius, and matched resource comparisons. Publish the results even if the preferred mechanism loses.

**First paper.** Establish the price-region theorem, show the counterexample to automatic reduction of skilled labour, report the matched synthetic experiments and revisit Austria. A second paper can investigate mobility and price adjustment once those quantities have been independently measured.

## 7. Materials and references

- Austrian viable-price pilot, companion archive `austria-viable-prices.zip`. Extract and run `python driver.py --check` followed by `python placement.py`. The latter reruns `geometry.py`. The archive includes input digests, the household basket, optimising witnesses and placement draws. Archive SHA-256 is `d156e875e259e7f570c744e131bf66cf846e8f48b71e7af24ab41b011f7e3b27`.
- *Why should prices track labour more closely than energy?* · Companion working paper `labour-energy-and-prices.md`, 18 December 2026. See especially §§2–5.
- [LeanMarx](https://github.com/GavinMendelGleason/lean-marx) · Production geometry, Leontief and Kliman developments.
- Cockshott, W. Paul, and Allin F. Cottrell (1997). [Labour time versus alternative value bases](https://doi.org/10.1093/oxfordjournals.cje.a013685). *Cambridge Journal of Economics* 21(4), 545–549.
- Kliman, Andrew J. (2002). [The law of value and laws of statistics](https://doi.org/10.1093/cje/26.3.299). *Cambridge Journal of Economics* 26(3), 299–311.
- Zachariah, Dave (2006). [Labour value and equalisation of profit rates](https://carecon.org.uk/QM/Papers/Zachariah_LabourValue.pdf). *Indian Development Review* 4, especially §2.3.
- Zachariah, David, and Paul Cockshott (2020). [Classical Labor Values: Properties of Economic Reproduction](https://doi.org/10.13169/worlrevipoliecon.11.3.0388). *World Review of Political Economy* 11(3), 388–414.
- Shaikh, Anwar (2016). [Competition and Inter-Industrial Relative Prices](https://doi.org/10.1093/acprof:oso/9780199390632.003.0009). *Capitalism: Competition, Conflict, Crises*, chapter 9.
- [Statistics Austria, Input-Output-Tabelle 2019](https://www.statistik.at/fileadmin/user_upload/Input-Output-Tabelle-2019.pdf), Eurostat [physical energy supply and use](https://ec.europa.eu/eurostat/databrowser/view/env_ac_pefasu/default/table) and [key energy flow indicators](https://ec.europa.eu/eurostat/databrowser/view/env_ac_pefa04/default/table).
