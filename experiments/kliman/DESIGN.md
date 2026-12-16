# Austrian diagnostic — frozen design (E1–E3)

This document fixes the accounting boundary, samples, cost conventions, strata and
permutation controls for the Austrian diagnostic before any score is computed. It
contains no computed scores or results. Later work reads the stored extracts under
`experiments/kliman/data/extracts/statistik_austria/`, validates them through
`experiments/kliman/data/tables.py`, and writes the frozen validation evidence to
`experiments/kliman/data/validation_report.json`. Any change of vintage, sample,
cost convention, strata rule, seed or statistic is a new design and must be
recorded before scoring.

This is a retrospective extension of a previously examined dataset. The design
is a diagnostic of Austrian monetary input–output data, not a replication of
Kliman's US definitions, data period, exclusions or specifications. Reserve later
vintages and other countries for independent confirmation.

## 1. Provenance and vintage

Source: Statistics Austria, 2019 input–output archive,
`https://www.statistik.at/fileadmin/user_upload/Online_Input-Output-Tabelle.zip`.

- Archive URL: `https://www.statistik.at/fileadmin/user_upload/Online_Input-Output-Tabelle.zip`
- Archive SHA-256: `cdcd9469d0275e3d81d6193f26ce89b8f54de1d895dd5954df4b47758c71e4fe`
- Members stored, all under `Online_Input-Output-Tabellen/` in the archive:
  - `E_tab27.xlsx`, SHA-256 `c716f530898700ba8b1284006f86ee374fe4c120d1d25cb8acf98d008bdf8646`
  - `E_tab29.xlsx`, SHA-256 `9855b10b8016e142786485dc2d4ed7e5bb5e4720be0b7a18c3f4312a660a9115`
  - `E_tab32.xlsx`, SHA-256 `bb3001723e65a8b4d52d4a6ddd9f263c90c844fb9309c303ca0541c7f9b8e399`
  - `E_tab34.xlsx`, SHA-256 `7208dda8e50281749cc89cdab74860e4d9a52db7704b3dc57a5a8ef2c468670f`

The four extracts are stored byte-for-byte under
`experiments/kliman/data/extracts/statistik_austria/` and recorded in
`experiments/kliman/data/extracts/manifest.json` with source URL, archive URL, archive
member and file SHA-256. All parsing and validation reruns read only the stored
extracts and perform no network access. Any later change of vintage is a new
design with its own recorded hashes.

## 2. Tables, accounting and units

Tables are read from the English extracts with rows and columns counted by
spreadsheet row/column index. CPA product codes are read as strings, trimmed of
surrounding whitespace, and preserve leading zeroes (for example `01`, `02`).
Both axes are matched by trimmed CPA string, and all 74 product codes are verified
across tables 27, 29, 32 and 34, including the combined group `11-12` and the
combined group `19`.

- **Table 27 — Employment (Products).** Total hours worked in 1000 h. Product rows
  8–81 (74 rows), CPA code in column 1, header rows 6–7. Columns: 9 self-employed,
  10 employees, 11 total. Row 82 is the total.
- **Table 29 — Input-output table at basic prices, domestic output.** Header row 4
  states current prices, in 1000 €. Product rows 8–81, CPA code in column 1,
  product columns 3–76, total rows 82–94. Row 82 is total (domestic intermediate
  consumption at basic prices, the sum of product rows); row 83 imports cif use;
  row 84 taxes on products; row 85 subsidies on products (stored negative); row 86
  total intermediate consumption/final uses at purchasers' prices; row 87 wages and
  salaries; row 88 employers' social contributions; row 89 other taxes on
  production; row 90 other subsidies on production (stored negative); row 91
  consumption of fixed capital; row 92 operating surplus net; row 93 value added
  at basic prices; row 94 output at basic prices.
- **Tables 32 and 34.** 74×74 coefficient block on rows 8–81 and columns 3–76,
  CPA codes in row 6. Table 32 is the domestic product coefficient matrix
  `A[i,j]`: domestic product `i` input per euro of product `j`. Table 34 is the
  official inverse coefficient matrix. Table 34 is used only as an independent
  check of the computed inverse.

Hours in table 27 are reported in 1000 h and money in table 29 in 1000 €. Both are
converted to base units before any ratio: money is multiplied by 1000 to euros and
hours are multiplied by 1000 to hours. The thousands scaling is checked and
recorded in `validation_report.json` (products with positive output and hours, and
the scale of the totals), so that `ell = h/P` is hours per euro and `H`, `V`, `C`
are in euro quantities.

### Quantities

For each of the 74 products:

- `P` — basic-price gross output in euros, table 29 row 94 multiplied by 1000.
- `h` — direct total hours worked including self-employed, table 27 column 11
  multiplied by 1000.
- `ell = h / P` — direct hours per euro of gross output.
- `A` — table 32 domestic product coefficient matrix.
- `L = (I - A)^{-1}` — Leontief inverse.
- `G = L^T = ((I - A)^T)^{-1}` — supplier-oriented Leontief inverse.
  `L` is computed once and compared elementwise against table 34; the maximum
  absolute elementwise difference must be below `1e-7`. The maximum absolute
  error is reported in `validation_report.json`.
- `v = G ell` — embodied direct hours per euro of gross output, with entry `j`
  measuring the direct-plus-indirect hours embodied in a unit of product `j`.
- `H = P * v` — embodied domestic hours associated with the gross outputs, entry
  `j` equal to `P_j * v_j` (elementwise product).
- `V = alpha * H`, with the frozen scalar
  `alpha = sum_{i in primary 21} P_i / sum_{i in primary 21} H_i`.
  `alpha` is computed once on the primary 21-product sample and frozen as one
  scalar for both the primary panel and the all-eligible 74-product panel.

The gross sum of embodied hours counts intermediate activity repeatedly. `H` and
`V` are not national income estimates. Since `P/V = 1/(alpha v)` identically in
this construction, dispersion of `P/V` measures variation in domestic embodied
hours per euro: labour intensity already divides by observed output. Foreign
labour and the history of fixed capital are missing, and no independent physical
unit prices are predicted. The cost proxy and the simultaneous domestic Leontief
measure differ from Kliman's US definitions; the result is an Austrian
diagnostic.

## 3. Samples and exclusions

- **Primary scored sample:** the 21 CPA product groups `10`, `13`–`18` and
  `20`–`33`, the scored groups used in the earlier pilot. Every statistic on the
  primary panel uses this set of products, and `alpha` is computed on it.
- **Predeclared all-eligible panel:** all 74 products. It is reported alongside
  the primary panel as the second predeclared panel.
- **Upstream retention:** combined group `11-12` and combined group `19` remain
  in upstream calculations (`A`, `G`, `P`, `h`, `H`, `V`, cost rows and strata).
  They are not removed from any 74-product matrix or propagation. Any exclusion
  of a product or product group from a scored set is recorded in this document and
  in `validation_report.json` with its reason.
- **Observations:** the unit of observation is a CPA product, not a firm or an
  establishment. Final-demand columns and imports are not observations.
- **Zero self-employed hours:** 21 of the 74 products report zero self-employed
  hours in table 27 column 9. These are recorded in `validation_report.json` as
  zero numerators with a zero imputation contribution. They are not exclusions
  and not denominators.
- **Zero entries:** zero values in the source tables are recorded; no arbitrary
  positive constant is added anywhere to make logarithms work.

## 4. Cost proxy and recomputations

All cost components are read from table 29 for each of the 74 products, in euros
after the thousands conversion, using the product's own column.

- **Primary cost proxy `C0`:**
  `C0 = row86 + rows87 + rows88 + row91`, i.e. total intermediate consumption at
  purchasers' prices (row 86) + wages and salaries (row 87) + employers' social
  contributions (row 88) + consumption of fixed capital (row 91). Employee
  compensation is rows 87 + 88.
- **Recomputation (a), net production taxes added:**
  `C_tax = C0 + row89 + row90`, where row 89 is other taxes on production and
  row 90 is other subsidies on production stored negative; the sum is net
  production taxes and is added as reported, not sign-flipped.
- **Recomputation (b), self-employed hours imputed:**
  `C_imp = C0 + impute_comp`, with
  `impute_comp = ((row87 + row88) / employee_hours) * self_employed_hours` for
  each product, where `employee_hours` is table 27 column 10 and
  `self_employed_hours` is table 27 column 9 (both in the same converted hours
  units). This uses compensation per employee hour in the same product. A product
  with zero self-employed hours has a zero imputation contribution; its
  employee-hour denominator is still checked and recorded for all products, and
  the zero self-employed hours do not remove that denominator check.

Net production taxes (rows 89 + 90) and mixed income/operating surplus (row 92)
are reported separately for every product and are not silently absorbed into a
proxy. The primary proxy is fixed ex ante as `C0`; no proxy is selected by
correlation with any other variable. The two recomputations are reported for every
sample and every statistic that uses a cost convention.

### Denominators and unavailable cases

Every denominator used in the design is checked and recorded:

- `P` (gross output, euro), used in `ell = h/P`, `P/V`, `alpha`, and the cost
  ratios;
- `h` (total hours), where used as a divisor;
- employee hours (table 27 column 10), used in `impute_comp`;
- the cost denominators `C0`, `C_tax` and `C_imp`, used in cost ratios and
  `x = log(V/C)` and adjusted scores.

If a required denominator is nonpositive or unavailable for a product or cost
convention, that product/convention observation is marked unavailable and recorded
in `validation_report.json` with the denominator, product and reason. It is not
imputed, not replaced by a default, not offset by an epsilon or small positive
constant, and no log is taken of it. A statistic that requires an unavailable
denominator is reported as undefined for the affected sample/convention. The
record of all nonpositive or unavailable denominators tested on the stored vintage
is published in `validation_report.json`; in the stored vintage all 74 products
have positive `P`, positive `h`, positive employee hours, and positive values
under all three cost conventions, and all 21 zero self-employed hours are recorded
as mentioned in §3.

## 5. Fixed strata

Strata are formed from the domestic intermediate input share in table 29:

`s_j = table29 row82_j / table29 row94_j` for each of the 74 products `j`,
where row 82 is total domestic intermediate consumption at basic prices and row 94
is output at basic prices.

- Sort the 74 products ascending by the pair `(s_j, trimmed CPA string)`, so the
  ascending CPA string breaks any tie in `s_j` deterministically.
- Assign rank `r = 0, 1, ..., 73` in that sorted order.
- Assign stratum `1 + floor(4 * r / 74)` (integer floor), giving four fixed
  quartile strata with sizes 19, 18, 19 and 18.
- No share ties occur in the stored vintage; the CPA tie-break rule is frozen
  regardless.
- Combined `11-12` and refining `19` remain in the upstream tables and receive
  strata with the other products.
- The full 74-row assignment (product CPA code, share, rank, stratum) is published
  in `validation_report.json` before any scoring.

E3 primary shuffles within these fixed strata. The assignments are frozen and are
not recomputed from scores or from any outcome.

## 6. E2 statistics and control A

For each sample (primary 21 and all-eligible 74) and each cost convention (`C0`,
`C_tax`, `C_imp`), write for each scored product:
`x = log(V/C)`, `y = log(P/C)`, `e = log(P/V) = y - x`; for any vector `z` on the
scored sample let `z° = z - mean(z) 1` (mean over the scored products),
`S(z) = sum_i (z_i°)²`, `B(x, y) = sum_i x_i° y_i°`, and
`rho(x, y) = B(x, y) / sqrt(S(x) S(y))`, defined only when `S(x) S(y) > 0` (never
divide by zero on constant data). Let `sd(z) = sqrt(S(z)/n)` be the population
standard deviation with denominator `n` (the number of scored products), and
`D(P, V) = sd(e)`. The published statistics list is:

- raw level correlation of `P` with `V`;
- raw log correlation of `log P` with `log V`;
- adjusted level correlation of `P` with `V/C`;
- adjusted log correlation of `log P` with `log(V/C)`, i.e. `rho(x, y)`;
- `D = sd(e) = sd(log(P/V))` (the population standard deviation of log price to
  value), with its squared form `D^2` where used;
- maximum relative deviation `max_i |P_i/V_i - 1|`;
- `S(x)`, `S(y)`, `S(e)` as defined above, defined only where their series are
  varying (a constant series has `S = 0` and a statistic dividing by it is
  undefined rather than patched);
- the K2 bound: when `S(e) < S(x)`, `S(y) > 0` and
  `rho(x, y) >= sqrt(1 - S(e)/S(x)) > 0`, the relation holds with equality iff
  `B(y, e) = 0`; exactly zero correlation with both series varying requires
  `S(e) = S(x) + S(y)`; constant data never divides by zero;
- constant-series and numerical near-degeneracy flags for each series and
  statistic;
- the regression of `log P` on `log V` and `log C` with an intercept, with a rank
  check of the design matrix and any collinearity named explicitly; the ratio or
  adjusted-margin regression is reported separately, not mixed into the same
  regression.

Undefined statistics are reported as undefined with the reason; no epsilon or
constant is added to make logs or variances work. All sample membership and every
exclusion is listed alongside the statistics.

### Control A

Hold `P` and `C` fixed. Let `y = log(P/C)` (the adjusted margin) and
`x = log(V/C)` (the adjusted value per cost). Across the scored sectors of the
given sample, permute `x` by a uniform random permutation `sigma` of the scored
positions, form `V*_i = C_i * exp(x_{sigma(i)})`, and recompute the raw and
adjusted statistics of the published list. The permutation preserves the observed
distribution of value per cost and the observed cost scale, and destroys the
pairing of the two adjusted margins. It need not preserve production feasibility.

Exact permutation check, for the unweighted population variance across the fixed
sample:

- `E_sigma D(P, V*)^2 = Var(x) + Var(y)`
- `E_sigma D(P, V*)^2 - D(P, V)^2 = 2 Cov(x, y)`

Under this control, a lower squared log dispersion and a higher adjusted
correlation rank the permutations identically when both variances are positive;
they are therefore reported as one test and not double-counted as two findings.

Parameters: `9999` draws, NumPy `PCG64`, seed `3519`, with the supplier and scored
product ordering frozen. The draw indices are saved or their hash is published so
the permutation sequence can be verified.

## 7. E3 control B and decision rule

Hold `G` and `P` fixed. The observed direct hours per euro vector is `ell = h/P`
across the 74 supplier positions. Each draw `b` is a permutation of `ell` across
those 74 supplier positions: for the primary comparison, independently within
each fixed stratum of §5; for the unrestricted sensitivity, over all 74 positions.
Permutations of `ell` preserve the multiset of direct hours per euro. Propagate
`b` through the fixed full 74×74 `G`:

- primary propagated statistic `D_b = sd(log(G b))` on the fixed scoring set;
- observed statistic `D_ell = sd(log(G ell))` on the same scoring set;
- direct dispersion `sd(log(b))` where defined;
- `H(u, v) = log( max_i (u_i/v_i) / min_i (u_i/v_i) )` with natural logarithm,
  defined for positive `u, v`, evaluated as `H(G b, G c)` for the convergence
  quantity towards the positive reference `c = 1` in the monetary basis (declared
  in advance; `c` is the vector of all ones and is not tuned).

The downstream quantity `H(G b, G c)` measures convergence towards the propagated
reference, a different object from `D_b`, and is reported separately.

- **Primary comparison:** within-stratum shuffles using the published fixed
  quartile strata of §5, permuting within each stratum independently. Include
  unrestricted 74-way permutations as a sensitivity check. Supply-chain position,
  imports and labour intensity can remain confounded within strata even after
  stratifying.
- **Network diagnostic:** repeat the draws with `G = I` and `G = I + A^T` on the
  same draws, and compare the observed change in dispersion against the shuffled
  changes. For a propagation/coefficient matrix `G` in the monetary basis, with
  reference `c = 1` (the vector of ones), define the row-normalised matrix
  `W_ij = G_ij c_j / (G c)_i`; with `c = 1`, `W` is row-stochastic. Publish the
  overlap statistic `tau(W) = 1 - min_{i,k} sum_j min(W_ij, W_kj)`, the
  least-overlapping row pair `argmin_{i<k} sum_j min(W_ij, W_kj)`, and the
  distribution of pairwise row overlap `sum_j min(W_ij, W_kj)` over unordered
  row pairs `i < k`. When restricting `W` rows to scored outputs, retain all
  supplier columns so supplier propagation remains intact.
- **Real alternatives:** add energy and freight only when independent physical
  measures can be mapped to the same products and period. An industry's euro
  purchases of energy are a monetary input proxy and must be marked as such.
  Record zero entries, missing imports and coverage. Never add an arbitrary small
  constant to make logs work.
- **Reproduction:** `9999` draws for each control, NumPy `PCG64`, seed `3519` for
  control A and seed `3520` for control B. Freeze supplier ordering and save the
  draw indices or their hash. For smaller-is-closer `D`, the permutation p-value
  is `(1 + #{D* <= D_obs}) / 10000`. Define the median gap as the median of
  `D* - D_obs` over draws. Freeze reported quantiles as the 2.5%, 50% and 97.5%
  empirical quantiles with linear interpolation. The draw indices are saved or
  their SHA-256 is published, so the permutation sequence can be verified.
  Report the median gap, quantiles and leave-one-output-out sensitivity. Leave-one-output-out recomputes the scoring
  sample with one output omitted while keeping the upstream network intact. If a
  null draw has an undefined primary score, stop and diagnose the support before
  inference; do not drop the draw or substitute a value.
- **Interpretation warning:** treat percentile ranks as conditional diagnostics
  unless exchangeability is defended. Record all specifications, including
  adverse results, in the scorecard and report. The table below records the
  predeclared reading of each outcome; it does not license a causal claim.

| Finding | Defensible interpretation |
|---|---|
| Raw correlation survives A while the adjusted pairing is ordinary | Size and the observed distribution of margins can reproduce the headline result. |
| Labour is ordinary under B and many draws become close after propagation | The network is a plausible contributor to low dispersion. Quantify the extent. |
| Labour is unusual under B but ordinary under A | Its network position is informative even though matching cost-adjusted margins adds little. |
| Labour is unusual under both | Replicate with physical quantities, imported inputs and independent resource alternatives before inferring special status. |
| Conclusions switch with cost convention or one omitted product | Report the conditioning variable or influential sector and limit the claim. |

**Predeclared 5% trigger:** use the lower 5% tail under the primary control B
(within-stratum shuffles, primary cost convention and primary sample) as the
predeclared trigger for independent replication, and require the same direction
against the unrestricted 74-way median. The 5% rule is a project decision, not a
causal claim and not a mechanism test.

## 8. What the source inventory records

`experiments/kliman/data/validation_report.json` records, before any scoring:
the archive and member hashes; the 74-code match across tables 27, 29, 32 and 34
with leading-zero preservation and the `11-12`/`19` groups; the table-34 maximum
absolute inverse error (target below `1e-7`); the thousands scaling evidence for
hours and money; all nonpositive or unavailable denominators for `P`, `h`,
employee hours, `C0`, `C_tax` and `C_imp`; the zero self-employed hours list; the
primary and all-eligible sample membership and all exclusions; the published
74-row strata assignments; and the frozen `alpha` definition and the design
convention summary. It contains no scores, correlations, control results or
p-values.

No scoring, correlation, control computation, scorecard or result is produced by
E1. Scoring code and results follow only after this document and the stored,
validated extracts are in place.
