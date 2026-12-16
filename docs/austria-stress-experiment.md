# Austria’s production network under energy stress

**Experiment 1 and research plan · 16 December 2026**  
Companion to the [Lean Marx production geometry work](https://github.com/GavinMendelGleason/lean-marx/tree/e9a2a3e787d091a850eb4e88735719d12b781910). This pilot runs independently in Python. No repository changes are required.

## Decision

**Keep the supplier network for the next price experiment. Use direct exposure as the benchmark for production losses.** In Austrian manufacturing, the 2019 network improved the ranking of domestic producer price rises in 2022. Almost all that improvement was available even when every product bought from an identical mix of suppliers. Following suppliers beyond the first tier changed exposure magnitudes but left all 21 ranks unchanged.

That leaves a testable question. When paper prices rise unusually fast, do the Austrian industries that buy a lot of paper subsequently raise prices more than comparable industries that buy other inputs? The next experiment asks this across many supplier–customer pairs. Its comparison holds purchasing intensity fixed.

## 1. What we actually ran

Start with the pre-shock input structure. Freeze it. Ask which manufacturing divisions should have been most exposed if the cost of Austrian electricity, gas, steam and air conditioning rose. Compare this ordering with observed outcomes. This is a retrospective historical exercise. The 2019 archive was released later and the monthly series can be revised. No claim is made about what a forecaster knew in 2021.

| Design choice | Implementation |
|---|---|
| Input structure | Statistics Austria 2019, table 32, domestic inputs at basic prices, 74 products |
| Stress | Set the price change of product 35 to one unit. Treat it as external throughout propagation. Its domestic producer price index actually rose 49.35% between the 2021 and 2022 annual means. |
| Primary outcome | Percentage change of Austrian domestic producer prices, 2022 annual mean over 2021 |
| Secondary outcome | Negative of percentage change of calendar-adjusted production volume, 2023 annual mean over 2021. A sector growing slowly ranks above one growing rapidly. |
| Population | 21 matched manufacturing divisions. Equal weight for each division. Use the same sample for both outcomes. |
| Comparison | Spearman rank correlation. A score of 1 means perfect agreement in ordering. The main statistic is the full score minus the direct score. |
| Checks | Three earlier annual windows, a wider shock window, a later price window and omission of each outcome division in turn. Pooled suppliers and one tier were added after seeing the primary result. |

**Crosswalk.** Products in the Austrian table are matched to industries by the corresponding two-digit code. A paper manufacturer can produce other products, so this is a proxy. Use C10, C13–C18 and C20–C33. The Austrian table combines beverages and tobacco as 11–12. Exclude that group instead of guessing weights. Exclude C19 because refining has its own petroleum exposure. Retain all these products as possible intermediates. Each annual mean needs all twelve months. There is no interpolation.

## 2. How the stress moves

Read a column as a recipe for one euro of output. For example, the food column reports 1.648 cents of direct domestic utility purchases per euro. Producing the food manufacturer's other inputs involves further utility purchases. We can sum those requirements.

| Object | Type and units | Meaning |
|---|---|---|
| $A$ | $74\times74$ nonnegative matrix, euro per euro | $A_{ij}$ is domestic product $i$ used per euro of product $j$. |
| $e$ | One product index | Product 35, the shocked utility group |
| $N$ | Set of 73 indices | All other products, including services |
| $B=A_{N,N}$ | $73\times73$ matrix | Purchases among those products |
| $d_j=A_{ej}$ | One entry of a 73-vector | Direct domestic utility share |
| $h$ | 73-vector of cost sensitivities | Modelled unit cost change per unit proportional utility price shock, assuming fixed recipes and full pass-through |

An immediate supplier $i$ adds $B_{ij}d_i$ to the first round of indirect exposure of customer $j$. Adding every round gives

$$
h=d+B^\top d+(B^\top)^2 d+\cdots,\qquad
(I-B^\top)h=d.
$$

The transpose takes a supplier cost shock to its customers. We remove product 35 from the recursion because its price is fixed by the experiment. Otherwise the same shock could feed back into its own price. Imported inputs carry no further shock here. A rank test is insensitive to the size of a common positive shock.

**Numerical and formal check.** Let $L=(I-A)^{-1}$. The normalized row $L_{ej}/L_{ee}$ for $j\in N$ satisfies the same recurrence by $L=I+LA$. The maximum absolute discrepancy from Austria's published table 34 was below $7\times10^{-11}$. The spectral radius of $A$ was 0.616. The independent verification script also sums the paths iteratively. `normalizedRow_matrix` in `LeanMarx/Production/NormalizedRow.lean` proves this normalized-row identity assuming the inverse witnesses and a nonzero diagonal entry. That identity is independent of the empirical pass-through assumption.

## 3. Results

| Exposure used to order sectors | Domestic price rise, 2022 vs 2021 | Volume loss, 2023 vs 2021 |
|---|---:|---:|
| Direct utility share $d$ | 0.622 | **0.591** |
| Common supplier mix | 0.688 | 0.566 |
| Direct plus one supplier tier $d+B^\top d$ | **0.697** | 0.553 |
| All domestic tiers $h$ | **0.697** | 0.553 |

The common-mix calculation preserves each column's total domestic purchases outside utilities. Form $s_j=\sum_i B_{ij}$ and $q_i=\sum_j B_{ij}/\sum_{k,j}B_{kj}$. Substitute $q s^\top$ for $B$ and solve again. This synthetic table preserves row and column sums of the coefficients. The sums are **unweighted by sector size**. Every customer now buys the same proportions. The remaining advantage of actual links is only **0.009** in price rank correlation. This comparison is descriptive and was added as a diagnostic.

**How fragile is the result?** The full-minus-direct price difference was +0.075. Removing any one manufacturing division from scoring gave +0.036 to +0.089. The volume difference was −0.038 and stayed negative in every omission. These ranges are sensitivity checks. Sectors share shocks and suppliers, so the 21 omissions are dependent.

| Annual price comparison | Direct | All tiers | Difference |
|---|---:|---:|---:|
| 2017 vs 2016 | 0.000 | 0.005 | +0.005 |
| 2018 vs 2017 | 0.356 | 0.404 | +0.048 |
| 2019 vs 2018 | −0.330 | −0.225 | +0.105 |
| 2022 vs 2020 | 0.682 | 0.743 | +0.061 |
| 2023 vs 2022 | −0.383 | −0.344 | +0.039 |

A larger improvement occurred in 2019 while both models ranked sectors poorly. The earlier windows use the same 2019 structure even for years preceding it. They check specificity only. A positive difference alone cannot identify transmission of the energy shock.

### Two examples worth inspecting

| Division | Direct share | All-tier sensitivity | Direct rank → full rank | Observed price rise and rank |
|---|---:|---:|---:|---:|
| Food C10 | 1.65% | 2.71% | 7 → 5 | 14.70%, 4th |
| Printing C18 | 1.45% | 2.21% | 10 → 7 | 2.82%, 14th |

Agriculture accounts for 48.6% of food's indirect exposure when decomposed by immediate supplier. For printing, 55.6% comes through paper. The network moved food closer to its observed position and printing further away. Paper prices rose 28.52% in 2022. Examine whether printing repriced later, absorbed costs or bought different inputs. Annual aggregates alone cannot decide between those explanations.

For food, multiplying the 49.35% utility price rise by the full coefficient 0.02705 gives about **1.34 percentage points** of modelled cost pressure. Observed food producer prices rose 14.70%. The model ranks sectors reasonably while accounting mechanically for only a small fraction of that particular increase. Other inputs, contracts, imports, markups and demand all matter. The calculation cannot isolate a causal contribution.

## 4. Next experiment — does the identity of the supplier help?

**Freeze this specification before extracting the 2024–25 evaluation panel.** This is a proposed follow-up. It uses supplier prices to test timing. The 2022 cross-section above used a single utility shock.

1. **Build the panel.** Use the same 21 manufacturing divisions for both suppliers and customers. Pull monthly domestic producer indices from 2016 through 2025. Keep utilities as a separate common driver. Preserve publication dates and revisions where available. Snapshot all inputs and report each sector's fraction of domestic intermediate spending represented by the panel.
2. **Construct the target.** At month $t$ predict the next three months of domestic producer price growth for customer $j$, measured by $100\log(P_{j,t+3}/P_{jt})$. Use information through $t$ only. This is a historical timing test until releases are aligned to actual availability.
3. **Construct the comparison.** Let $g_{it}=100\log(P_{it}/P_{i,t-3})$. Delete the customer's own row from its supplier basket. Define $m_j=\sum_{i\ne j} A_{ij}$ over matched suppliers and $\bar g_{-j,t}$ as their equal-weight mean. A pooled supplier term is $m_j\bar g_{-j,t}$. The extra signal from actual links is

$$
z_{jt}=\sum_{i\ne j} A_{ij}(g_{it}-\bar g_{-j,t}).
$$

4. **Fit three nested models.** Use pooled least squares with division intercepts. Start with own three-month growth, the leave-customer-out mean, utility price growth and its interaction with $d_j$. Add the pooled supplier term. Finally add $z_{jt}$ with one common coefficient across customers. Exclude own purchases from both supplier terms to keep price persistence separate. Report the paper term for printing and the metals term for fabricated metal products. Agriculture is outside this panel, so food requires a separate agricultural price series for a complete diagnostic.
5. **Lock the split.** Fit on targets ending through December 2021. Report the already explored 2022–23 episode separately. For the fresh check fit once on targets ending through December 2023, then score origins January 2024 through September 2025 with no refitting. Use identical observed rows across competitors. Do not select lags on the evaluation data.
6. **Score the incremental gain.** Report mean absolute error in percentage points, equally weighting divisions within each origin and then averaging over origins. Report the paired pooled-minus-network error by month and sector. Check sensitivity to dropping each sector and each calendar quarter. Overlapping three-month outcomes share information. The short evaluation period limits inference.
7. **Try to falsify the link story.** With seed 3519, shuffle the non-self supplier weights within each customer 1,000 times, preserving column totals and weight distributions. Keep each shuffled table fixed over time and refit the last model for each draw. Compare its error with the real network. This benchmark destroys supplier identities and does not preserve supplier totals. The shuffle is a diagnostic. Its percentile has no exact significance interpretation.
8. **Decision rule.** Advance to a deeper price model only if the real network reduces mean absolute error by at least 5% relative to the pooled model, beats at least 95% of the shuffled alternatives and improves in both evaluation years by forecast origin. These are proposed engineering thresholds. If it fails, keep the simpler price model and publish the counterexamples. A quiet evaluation period may limit conclusions about crisis behaviour.

## 5. Separate experiment for physical choke points

A monetary input matrix measures spending. A cheap input can be indispensable. A high expenditure share can also describe a readily substitutable input. Neither ranking alone establishes a binding constraint.

**Start with paper and printing.** Define a period of one month. Obtain paper supply by grade, inventories, imports that can actually arrive within that month, delivery commitments, energy per tonne, available capacity and substitution possibilities. Record ranges for unknown quantities. Where these are unavailable, label the exercise a scenario. Do not silently convert euros into tonnes.

For a fixed demand basket $f$, let $x$ contain activity levels, $M$ the net physical output per activity, $u$ usable stocks and imports, $R$ resource requirements and $b$ resource limits. Solve

$$
\max_{x\ge0,\ \lambda\ge0}\lambda
\quad\text{subject to}\quad
Mx+u\ge\lambda f,\qquad Rx\le b .
$$

Report the attainable fraction of baseline orders, the change under 5%, 10% and 20% cuts in usable energy or paper supply, and the smallest relaxation that restores baseline fulfilment. Check the marginal value of extra capacity against a finite difference. At a kink report both one-sided changes. Vary inventory coverage and import replacement separately. Count a resource as a robust choke point only if its loss reduces fulfilment across plausible alternatives. Validate against observed physical quantities before making a claim about Austria.

Here the shadow price measures additional feasible basket units per extra unit of a resource. It differs from an observed producer price and from the cost sensitivity $h_j$. Add scarce kinds of labour as separate rows of $R$ when hours by occupation are available. Training requires a time-indexed stock of qualified workers and trainer time. Defer equity-return testing until there is a defensible link between products and listed firms, including their imported inputs and hedging.

## 6. Work order and deliverables

| Step | Work product | Completion check |
|---|---|---|
| 1 · Reproduce | Bundled scripts and CSV files, ready now | Independent path sum, source inverse and outcome checks pass |
| 2 · Prepare the timing test | Versioned monthly panel, coverage table, frozen design | No future prices used as predictors. Verify that every holdout target ends by December 2025. |
| 3 · Test supplier identity | Three-model scorecard, shuffled benchmark and case studies | Apply the decision rule even if the network loses. Keep the 2022 case separate. |
| 4 · Investigate physical constraints in parallel | Paper and printing data inventory, units and ranges | Each capacity has a source or an explicit scenario range. Check material balances. |
| 5 · Run capacity scenarios | Fulfilment curves and bottleneck switches | Validate the baseline and compare shadow prices with finite changes. |

Status in this repository: step 1 is reconstructed from public sources in `experiments/austria_stress/pilot/` (all 50 published figures match); step 2 is `experiments/austria_stress/timing/panel/`, whose design was committed before any post-2023 price observation was stored; step 3 is `experiments/austria_stress/timing/scorecard/`, where the decision rule keeps Model 1 — the network term cuts fresh-period MAE by 0.12% rather than 5% and beats 828 rather than 950 of 1,000 shuffles, although it improves in both 2024 and 2025; steps 4 and 5 are `experiments/austria_stress/physical/inventory/` and `experiments/austria_stress/physical/capacity/`, where printing capacity is the only robust choke point.

The most valuable next data purchase would depend on the result of step 3. First seek public observations of import dependence, industrial energy use and inventories. Pay for finer supplier or contract data only where the missing distinction would change a model decision.

## Data and reproduction

- [Statistics Austria input–output statistics](https://www.statistik.at/en/statistics/national-economy-and-public-finance/national-accounts/input-output-statistics) and the [2019 ZIP archive](https://www.statistik.at/fileadmin/user_upload/Online_Input-Output-Tabelle.zip), English tables 32 and 34. Domestic product-by-product coefficients and official inverse.
- [Eurostat domestic producer prices](https://ec.europa.eu/eurostat/databrowser/product/view/STS_INPPD_M), `sts_inppd_m`, Austria, PRC_PRR_DOM, NSA, I21.
- [Eurostat industrial production](https://ec.europa.eu/eurostat/databrowser/product/view/STS_INPR_M), `sts_inpr_m`, Austria, PRD, CA, I21. Volumes cover total production while the price series covers domestic sales.
- The accompanying `austria-stress-pilot.zip` contains the frozen extracts, inputs and outputs, original download URLs and SHA-256 hashes, scripts and run instructions. Run `python3 pilot.py` and `python3 verify.py` from the extracted directory with dependencies installed. That archive is not in this repository; `experiments/austria_stress/pilot/` rebuilds the pilot from the public sources above.

All correlations, scenarios and rankings are calculations for this pilot from the cited sources. They are descriptive and have no official endorsement.
