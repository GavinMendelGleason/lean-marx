# Austria supplier-identity timing scorecard

Offline, deterministic evaluation of the three nested price models frozen in
[`../panel/DESIGN.md`](../panel/DESIGN.md). The scorecard reads the stored
22-division × 120-month Austrian producer-price panel and the 2019 Statistics
Austria table-32 supplier weights through `../panel/panel.py` and
`../../common/`. It fits the models on the initial and fresh fit
windows, scores the 2022–23 episode and the fresh evaluation window, reports
paired errors, sensitivity checks, named paper and metals terms, the
within-customer shuffle, and the decision verdict.

This is a repository experiment, not an official Statistics Austria or Eurostat
product or endorsement.

## Directory layout

- `scorecard.py` — offline module and CLI implementing the frozen design:
  valid-row selection, fits, scoring, paired tables, sensitivity, named terms,
  shuffle, decision rule, counterexamples, and deterministic writers.
- `results/` — stored results:
  - `results/scorecard.json` — complete machine-readable scorecard, including
    design definitions, valid-row counts, fits, MAE summaries, paired rows and
    aggregates, sensitivity, named terms, shuffle results, decision numbers,
    and counterexamples. Authoritative for counts and full-precision values.
  - `results/scorecard.md` — generated human-readable scorecard with display
    tables, verdict, and counterexamples.
  - `results/valid_rows_by_origin.csv` — `window, origin, target_month,
    valid_rows` for all four windows (201 rows).
  - `results/valid_row_counts.csv` — `window, total_valid_rows, origin_count`.
  - `results/mae_summary.csv` — `window, model, mae, origin_count, row_count`
    for `fresh_eval` and `episode_2022_23_eval`.
  - `results/yearly_mae.csv` — `year, model, mae, origin_count`.
  - `results/paired_rows_fresh.csv` and `results/paired_rows_episode.csv` —
    `origin, division, target_month, y, pred0, pred1, pred2, err0, err1,
    err2, D_jt` (441 fresh rows; 504 episode rows).
  - `results/paired_by_origin_month.csv` and
    `results/paired_by_sector.csv` — `window, key, mean_D, mae1, mae2, n_rows`.
  - `results/sensitivity_drop_sector.csv` — `dropped_sector, model, mae,
    origin_count, row_count` (63 rows: 21 sectors × 3 models).
  - `results/sensitivity_drop_quarter.csv` — `dropped_quarter, model, mae,
    origin_count, row_count` (21 rows: 7 quarters × 3 models).
  - `results/named_terms.csv` — `window, pair, origin, supplier_division,
    customer_division, weight, supplier_growth, leave_customer_out_mean,
    network_term_component` (90 rows: two pairs × 45 origins).
  - `results/shuffle_mae.csv` — `draw, real_model2_mae,
    shuffled_model2_mae` (1,000 draws).
- `tests/` — five standalone offline scripts:
  `test_regeneration.py`, `test_shuffle.py`, `test_evaluation_rows.py`,
  `test_scoring_and_terms.py`, `test_decision_rule.py`.
- `.gitignore` — excludes `__pycache__/` and `*.pyc`.
- `README.md` — this document.

## Mapping to `DESIGN.md`

| Scorecard element | `DESIGN.md` | Implementation and stored output |
| --- | --- | --- |
| Monthly panel, 21 manufacturing divisions, utility `D35`, 2016-01–2025-12 | §1 | `../panel/panel.py` `load_panel()` on `../panel/data/sts_inppd_m.json`; panel SHA-256 `45fe84a4f21eb19f32781039c24900726b030a696a5dbd29dc24ce2333facab0` recorded in `scorecard.json` |
| Target `y_{j,t} = 100 ln(P_{j,t+3}/P_{j,t})` and predictors from observations at or before `t` | §1, §2 | `scorecard.py` `_build_row()`; every row checked against `panel.origin_slice()`; stored in `paired_rows_*.csv` and `paired_rows_fresh`/`paired_rows_episode` in JSON |
| Valid-row predicate and calendar-month arithmetic `t-3`, `t+3` | §2 | `is_valid_row()`; `panel.month_shift()`; results in `valid_rows_by_origin.csv`, `valid_row_counts.csv`, and JSON |
| Supplier set `S_j` (20 other manufacturing divisions), own row excluded, `D35` never in `S_j` | §3 | `suppliers_for()`, `panel.load_supplier_terms()`; terms include `m_j`, `d_j`, and weights `A_{ij}` |
| Growth `g_{i,t}`, equal-weight leave-customer-out mean `\bar g_{-j,t}`, network term `z_{j,t}`, pooled term `m_j \bar g_{-j,t}`, utility share `d_j` | §3 | `_build_row()`; predictors stored via paired rows and named terms |
| Model 0: own growth, leave-customer-out mean, utility growth, `d_j * utility_growth`, division intercepts | §4 | `SLOPE_ORDER[0]`, `fit_model()`; slopes and intercepts in `fits.initial` and `fits.fresh` |
| Model 1: Model 0 plus pooled supplier term | §4 | `SLOPE_ORDER[1]`, `fit_model()` |
| Model 2: Model 1 plus network term `z_{j,t}` | §4 | `SLOPE_ORDER[2]`, `fit_model()` |
| Initial fit targets through `2021-12` | §5 | `fit_through_2021_12` (origins `2016-04`–`2021-09`); `fits.initial` |
| Fresh fit targets through `2023-12` and fresh evaluation origins `2024-01`–`2025-09` without refitting | §5 | `fit_through_2023_12` (origins `2016-04`–`2023-09`); `fresh_eval` (origins `2024-01`–`2025-09`, targets `2024-04`–`2025-12`); `fits.fresh` |
| 2022–23 episode: initial fit, targets `2022-01`–`2023-12` (origins `2021-10`–`2023-09`), reported separately | §5 | `episode_2022_23_eval`, `mae_summary.csv`, paired episode tables; excluded from decision rule |
| Absolute error, equal-division-then-origin primary MAE, paired error `D_{j,t} = e^{(1)} - e^{(2)}` | §6 | `primary_mae()`, `make_paired_rows()`, `summarize_mae()`, `paired_by_origin_month()`, `paired_by_sector()` |
| Drop-one-sector and drop-one-quarter sensitivity without reweighting | §6 | `sensitivity_drop_sector()` and `sensitivity_drop_quarter()` on fresh evaluation only |
| Within-customer supplier-weight shuffle, seed 3519, 1,000 draws | §7 | `run_shuffle()`; `shuffle_mae.csv` and `shuffle` in JSON |
| Three decision conditions and verdict | §8 | `apply_decision_rule()`; `decision` in JSON and verdict section in `scorecard.md` |
| Paper/metals named terms as components of `z_{j,t}` | §3, §6 | `named_terms()`; `named_terms.csv`; not additional regression columns |

## Fixed interpretation choices and ambiguities

The following readings resolve choices left open by `DESIGN.md`; they are
applied by `scorecard.py` and reflected in the stored results.

1. **Data and terms through `panel.py`.** The complete 22 × 120 stored panel is
   loaded with `panel.load_panel()`, supplier weights, `m_j`, and `d_j` with
   `panel.load_supplier_terms()`, and calendar arithmetic with
   `panel.month_shift()`. For all 21 manufacturing divisions and `D35`,
   `g_{i,t} = 100 ln(P_{i,t}/P_{i,t-3})`. For each customer `j`,
   `S_j = MANUFACTURING_DIVISIONS \ {j}` in fixed order, `\bar g_{-j,t}` is the
   equal-weight mean over the 20 suppliers, `m_j = sum_{i in S_j} A_{ij}`,
   `z_{j,t} = sum_{i in S_j} A_{ij}(g_{i,t} - \bar g_{-j,t})`, and
   `d_j = A_{35,j}`. Each built row is checked for equality with
   `panel.origin_slice()`; `D35` is never in `S_j`, `m_j`, or `z_{j,t}`, and
   the customer's own row is excluded from all supplier terms.

2. **Valid rows and window dates.** A row `(j,t)` is valid iff every required
   observation is present, finite, and strictly positive (logs require
   positive prices): `P_{j,t-3}`, `P_{j,t}`, `P_{j,t+3}`; `P_{i,t-3}` and
   `P_{i,t}` for every `i in S_j`; and `P_{D35,t-3}`, `P_{D35,t}`. Missing,
   non-finite, or non-positive observations are excluded for every model and
   draw; nothing is interpolated. Origin and target months use calendar-month
   shifts `t-3` and `t+3`, never day counting. Windows:
   - `fit_through_2021_12`: targets `t+3 <= 2021-12`, origins `2016-04`–`2021-09`.
   - `episode_2022_23_eval`: targets `2022-01`–`2023-12`, origins `2021-10`–`2023-09`, using the initial fit and never part of the decision rule.
   - `fit_through_2023_12`: targets `t+3 <= 2023-12`, origins `2016-04`–`2023-09`.
   - `fresh_eval`: origins `2024-01`–`2025-09`, targets `2024-04`–`2025-12`, using the fresh fit without refitting. Origins `2023-10`–`2023-12` are not scored, so targets `2024-01`–`2024-03` are not evaluated.
   Counts are computed by the predicate, not assumed; with the stored complete
   panel every calendar-valid row in these windows is valid.

3. **OLS implementation.** Pooled OLS with 21 division intercepts and common
   slopes, no regularization, no weights, and no added lags. It is solved by
   exact within-division demeaning (Frisch–Waugh–Lovell): rows are ordered by
   origin ascending then `MANUFACTURING_DIVISIONS` order; fit-sample division
   means are subtracted from `y` and each slope column; slopes are solved with
   `numpy.linalg.lstsq(..., rcond=None)` with a full-rank check equal to the
   number of slope columns; and intercepts are recovered as
   `alpha_j = mean_j(y) - slopes · mean_j(X)`. This is equivalent to including
   21 division intercepts. Model 0 slope order is `own_growth`,
   `leave_customer_out_mean`, `utility_growth`, `utility_interaction`; Model 1
   adds `pooled_supplier_term`; Model 2 adds `network_term`. Fits depend only
   on fit-sample rows and never on evaluation targets.

4. **Scoring.** Absolute error is `e = |prediction - y|`. Primary MAE averages
   absolute errors equally across divisions within each origin month (`J_t`
   valid divisions at origin `t`), then averages those origin means equally
   across origins in the scored set; only origins with at least one valid row
   enter the outer average (none are empty here). Paired error
   `D_{j,t} = e^{(1)}_{j,t} - e^{(2)}_{j,t}` is positive when Model 2 has the
   lower absolute error. Full paired rows and mean `D` by forecast origin month
   and customer sector are reported. The 2022–23 episode uses the initial fit
   and is reported separately with its own paired tables, MAE summary, and named
   terms; it is not part of the decision rule and has no sensitivity or shuffle
   output.

5. **Sensitivity (fresh evaluation only).** Drop-one-sector removes each of the
   21 customer divisions in turn and recomputes the same
   equal-division-then-origin MAE over the remaining 20 divisions and all fresh
   origins for Models 0/1/2. Drop-one-quarter drops each calendar quarter of
   the **forecast origin** `t` among fresh origins (`2024Q1`, `2024Q2`,
   `2024Q3`, `2024Q4`, `2025Q1`, `2025Q2`, `2025Q3`) and recomputes the same
   MAE over the remaining origins for Models 0/1/2. No reweighting is applied.

6. **Named paper and metals terms.** The paper term for printing is supplier
   `C17`'s component of customer `C18`'s network term:
   `A_{C17,C18}(g_{C17,t} - \bar g_{-C18,t})`. The metals term for fabricated
   metals is `A_{C24,C25}(g_{C24,t} - \bar g_{-C25,t})`. These are named
   components of `z_{j,t}`, reported by origin for fresh evaluation and the
   2022–23 episode with weight, supplier growth, leave-customer-out mean, and
   component value; they are not extra regression terms in Models 0/1/2.

7. **Within-customer shuffle draw semantics.** The shuffle is diagnostic only.
   One generator `rng = random.Random(3519)` is created before any draw. For
   each draw `b = 1..1000` in order, the draw starts from the original
   manufacturing weight table (all 20 off-diagonal weights per customer; a
   previous draw is never carried forward). For each customer `j` in fixed
   `MANUFACTURING_DIVISIONS` order, the 20-element list of `A_{ij}` for
   `i in S_j` ordered by `MANUFACTURING_DIVISIONS` is shuffled with
   `rng.shuffle(list)` and assigned back to the 20 non-self supplier positions
   in that same fixed order; there are no other random calls. This preserves
   each customer's column total (hence `m_j`) and weight multiset, excludes
   self/diagonal purchases, does not preserve supplier row totals, leaves
   `d_j` and non-network terms unchanged, fixes each draw's table across time,
   refits Model 2 per draw on the fresh fit rows, and scores the identical fresh
   evaluation rows. All 1,000 shuffled MAEs and the real Model 2 MAE are stored.

8. **Decision rule and no rounding.** The rule applies only to fresh evaluation
   origins `2024-01`–`2025-09`, using full double-precision values with no
   rounding before thresholds, and is applied whatever the result. Condition 1:
   `(MAE1 - MAE2) / MAE1 >= 0.05` (inclusive). Condition 2: count of draws with
   `shuffled_MAE > real_MAE2` is `>= 950`; equality does not count as beaten.
   Condition 3: `MAE2_2024 < MAE1_2024` and `MAE2_2025 < MAE1_2025` strictly,
   each year's MAE using the same equal-division-then-origin formula restricted
   to that year's fresh origins (`2024-01`–`2024-12` and `2025-01`–`2025-09`).
   Verdict is `advance_to_model_2` iff all three pass, otherwise
   `keep_model_1`; all three condition numbers and boolean passes are always
   stored. Counterexamples are always computed and stored: every fresh
   `(j,t)` row with `D_{j,t} < 0` (with origin, division, target month, errors,
   and `D`); every shuffle draw with `shuffled_MAE <= real_MAE2` when condition
   2 fails (count, draw indices, and values); year-specific MAE pairs when
   condition 3 fails; and the MAE1/MAE2/relative-improvement numbers when
   condition 1 fails. On failure they are published below; on pass the scores
   and verdict are still reported and the negative-`D` list remains visible.

9. **Stored files and byte-exact regeneration.** `scorecard.py` is the
   deterministic offline CLI: with no flags it regenerates and writes all 14
   stored files under `results/`; `--check` regenerates in memory and compares
   byte-for-byte against stored files without writing, exiting nonzero on any
   mismatch; `--output-dir PATH` writes the same byte-exact file set elsewhere.
   JSON is `json.dumps(..., indent=2, sort_keys=True, allow_nan=False,
   ensure_ascii=True) + "\n"`. CSV uses `csv.writer` with `lineterminator="\n"`,
   header plus stable row order, and `repr(float)` for floats. Markdown is
   generated from the same values with display rounding only. Computed values
   come from deterministic row ordering and NumPy operations with no timestamps
   or environment-dependent fields. Counts in `scorecard.json` are
   authoritative; CSVs mirror them; regeneration compares every file
   byte-for-byte.

10. **Offline and no bytecode.** `scorecard.py` and the five tests use only
    offline Python standard library, NumPy from the dev shell, and the tracked
    local modules. There are no network, LLM, or Lean calls, and tests set
    `sys.dont_write_bytecode = True`; `.gitignore` excludes `__pycache__/` and
    `*.pyc`.

## Observed results

Unless a value is quoted at full double precision (the verdict numbers and
selected counterexample extremes), numeric table entries are rounded for
display to 6 decimal places. Full double-precision values are stored in
`results/scorecard.json` and `results/*.csv`.

### Valid-row counts

| window | total_valid_rows | origin_count | origin range | target range |
| --- | ---: | ---: | --- | --- |
| `fit_through_2021_12` | 1386 | 66 | 2016-04–2021-09 | 2016-07–2021-12 |
| `fit_through_2023_12` | 1890 | 90 | 2016-04–2023-09 | 2016-07–2023-12 |
| `episode_2022_23_eval` | 504 | 24 | 2021-10–2023-09 | 2022-01–2023-12 |
| `fresh_eval` | 441 | 21 | 2024-01–2025-09 | 2024-04–2025-12 |

Every origin in all four windows has 21 valid rows (one for each manufacturing
division); `results/valid_rows_by_origin.csv` lists all 201 origin rows with
their target months.

### Fitted slopes

The initial fit (`fit_through_2021_12`) uses 1,386 rows and the fresh fit
(`fit_through_2023_12`) uses 1,890 rows. Ranks are 4, 5, and 6 for Models 0, 1,
and 2 respectively in both fits.

| slope | initial model 0 | initial model 1 | initial model 2 | fresh model 0 | fresh model 1 | fresh model 2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `own_growth` | 0.511857 | 0.507905 | 0.509400 | 0.438321 | 0.435274 | 0.434809 |
| `leave_customer_out_mean` | 0.117518 | 0.202170 | 0.207608 | -0.066854 | 0.036205 | 0.038473 |
| `utility_growth` | -0.105985 | -0.103000 | -0.100320 | 0.033453 | 0.035985 | 0.036269 |
| `utility_interaction` | 14.409103 | 14.206861 | 14.171444 | 3.267883 | 3.096817 | 3.120881 |
| `pooled_supplier_term` |  | -1.299101 | -0.685564 |  | -1.625253 | -1.511637 |
| `network_term` |  |  | -0.612060 |  |  | -0.254117 |

### Fresh evaluation

Primary MAE (equal divisions within origin, then equal origins):

| window | model | mae | origin_count | row_count |
| --- | ---: | ---: | ---: | ---: |
| `fresh_eval` | 0 | 0.787330 | 21 | 441 |
| `fresh_eval` | 1 | 0.785976 | 21 | 441 |
| `fresh_eval` | 2 | 0.785056 | 21 | 441 |

Yearly primary MAE:

| year | model | mae | origin_count |
| --- | ---: | ---: | ---: |
| 2024 | 0 | 0.854106 | 12 |
| 2024 | 1 | 0.850896 | 12 |
| 2024 | 2 | 0.850375 | 12 |
| 2025 | 0 | 0.698295 | 9 |
| 2025 | 1 | 0.699415 | 9 |
| 2025 | 2 | 0.697965 | 9 |

Paired pooled-minus-network error by forecast origin month (fresh evaluation):

| origin | mean_D | mae1 | mae2 | n_rows |
| --- | ---: | ---: | ---: | ---: |
| 2024-01 | 0.004562 | 1.257321 | 1.252758 | 21 |
| 2024-02 | 0.002611 | 1.344265 | 1.341654 | 21 |
| 2024-03 | -0.000498 | 1.323949 | 1.324447 | 21 |
| 2024-04 | -0.001496 | 0.737793 | 0.739288 | 21 |
| 2024-05 | 0.002086 | 0.644352 | 0.642265 | 21 |
| 2024-06 | -0.001962 | 0.579378 | 0.581340 | 21 |
| 2024-07 | -0.000516 | 0.791163 | 0.791679 | 21 |
| 2024-08 | -0.000247 | 0.845135 | 0.845382 | 21 |
| 2024-09 | 0.000477 | 0.608642 | 0.608165 | 21 |
| 2024-10 | 0.000425 | 0.659654 | 0.659229 | 21 |
| 2024-11 | -0.000182 | 0.631557 | 0.631739 | 21 |
| 2024-12 | 0.000989 | 0.787545 | 0.786556 | 21 |
| 2025-01 | 0.002155 | 0.689835 | 0.687680 | 21 |
| 2025-02 | 0.001694 | 0.809635 | 0.807941 | 21 |
| 2025-03 | -0.002794 | 0.664164 | 0.666957 | 21 |
| 2025-04 | 0.002095 | 0.739727 | 0.737632 | 21 |
| 2025-05 | 0.005442 | 0.522530 | 0.517088 | 21 |
| 2025-06 | 0.003942 | 0.658622 | 0.654680 | 21 |
| 2025-07 | -0.007452 | 0.795675 | 0.803128 | 21 |
| 2025-08 | 0.004125 | 0.769193 | 0.765067 | 21 |
| 2025-09 | 0.003844 | 0.645353 | 0.641509 | 21 |

Paired pooled-minus-network error by customer sector (fresh evaluation):

| sector | mean_D | mae1 | mae2 | n_rows |
| --- | ---: | ---: | ---: | ---: |
| C10 | -0.002099 | 0.677475 | 0.679574 | 21 |
| C13 | 0.004355 | 0.540094 | 0.535739 | 21 |
| C14 | 0.000615 | 0.772083 | 0.771468 | 21 |
| C15 | 0.000567 | 0.824979 | 0.824412 | 21 |
| C16 | -0.000563 | 0.700990 | 0.701553 | 21 |
| C17 | -0.002113 | 1.225940 | 1.228053 | 21 |
| C18 | 0.005679 | 0.784888 | 0.779209 | 21 |
| C20 | -0.001567 | 1.276085 | 1.277651 | 21 |
| C21 | 0.001406 | 0.985066 | 0.983660 | 21 |
| C22 | -0.000897 | 0.717885 | 0.718782 | 21 |
| C23 | -0.003101 | 0.628122 | 0.631223 | 21 |
| C24 | -0.003045 | 1.598459 | 1.601504 | 21 |
| C25 | 0.000941 | 0.471206 | 0.470265 | 21 |
| C26 | 0.000747 | 0.270430 | 0.269683 | 21 |
| C27 | -0.003780 | 0.333814 | 0.337594 | 21 |
| C28 | 0.000750 | 0.472455 | 0.471704 | 21 |
| C29 | 0.000728 | 0.288933 | 0.288205 | 21 |
| C30 | 0.007256 | 0.427650 | 0.420393 | 21 |
| C31 | 0.001450 | 0.382045 | 0.380595 | 21 |
| C32 | 0.010613 | 2.351265 | 2.340652 | 21 |
| C33 | 0.001357 | 0.775622 | 0.774266 | 21 |

### Drop-one-sector sensitivity (fresh evaluation)

Each dropped sector leaves 20 divisions × 21 origins = 420 rows.

| dropped_sector | model 0 MAE | model 1 MAE | model 2 MAE |
| --- | ---: | ---: | ---: |
| C10 | 0.792294 | 0.791401 | 0.790331 |
| C13 | 0.799692 | 0.798270 | 0.797522 |
| C14 | 0.788366 | 0.786670 | 0.785736 |
| C15 | 0.785480 | 0.784025 | 0.783089 |
| C16 | 0.792031 | 0.790225 | 0.789232 |
| C17 | 0.764679 | 0.763977 | 0.762907 |
| C18 | 0.787331 | 0.786030 | 0.785349 |
| C20 | 0.762332 | 0.761470 | 0.760427 |
| C21 | 0.777393 | 0.776021 | 0.775126 |
| C22 | 0.790686 | 0.789380 | 0.788370 |
| C23 | 0.793990 | 0.793868 | 0.792748 |
| C24 | 0.746229 | 0.745351 | 0.744234 |
| C25 | 0.803399 | 0.801714 | 0.800796 |
| C26 | 0.812813 | 0.811753 | 0.810825 |
| C27 | 0.810389 | 0.808584 | 0.807430 |
| C28 | 0.803492 | 0.801652 | 0.800724 |
| C29 | 0.812411 | 0.810828 | 0.809899 |
| C30 | 0.806438 | 0.803892 | 0.803290 |
| C31 | 0.808224 | 0.806172 | 0.805280 |
| C32 | 0.708872 | 0.707711 | 0.707277 |
| C33 | 0.787387 | 0.786493 | 0.785596 |

Model 2 MAE is lower than Model 1 MAE for all 21 dropped sectors. The
Model 1 minus Model 2 difference ranges from `0.0004344383428540599` (dropping
C32) to `0.0011540787216637316` (dropping C27). Across dropped sectors, the
lowest MAE for every model occurs when dropping C32 and the highest when
dropping C26 (Model 2: 0.707277 to 0.810825).

### Drop-one-quarter sensitivity (fresh evaluation)

Each dropped origin quarter leaves 18 origins × 21 divisions = 378 rows.

| dropped_quarter | model 0 MAE | model 1 MAE | model 2 MAE |
| --- | ---: | ---: | ---: |
| 2024Q1 | 0.699340 | 0.698886 | 0.698185 |
| 2024Q2 | 0.808687 | 0.807998 | 0.806849 |
| 2024Q3 | 0.794341 | 0.792253 | 0.791164 |
| 2024Q4 | 0.802433 | 0.801485 | 0.800481 |
| 2025Q1 | 0.798466 | 0.796770 | 0.795756 |
| 2025Q2 | 0.811701 | 0.810256 | 0.809821 |
| 2025Q3 | 0.796340 | 0.794181 | 0.793138 |

Model 2 MAE is lower than Model 1 MAE for all seven dropped origin quarters.
The Model 1 minus Model 2 difference ranges from `0.00043459388698319223`
(dropping 2025Q2) to `0.0011485234709076586` (dropping 2024Q2). Model 1 MAE
ranges from 0.698886 (dropping 2024Q1) to 0.810256 (dropping 2025Q2); Model 2
MAE ranges from 0.698185 to 0.809821 over the same quarters.

### 2022–23 episode (initial fit, reported separately)

| window | model | mae | origin_count | row_count |
| --- | ---: | ---: | ---: | ---: |
| `episode_2022_23_eval` | 0 | 1.769978 | 24 | 504 |
| `episode_2022_23_eval` | 1 | 1.771744 | 24 | 504 |
| `episode_2022_23_eval` | 2 | 1.769254 | 24 | 504 |

Paired pooled-minus-network error by forecast origin month (episode):

| origin | mean_D | mae1 | mae2 | n_rows |
| --- | ---: | ---: | ---: | ---: |
| 2021-10 | 0.052476 | 1.661287 | 1.608811 | 21 |
| 2021-11 | 0.080549 | 2.524420 | 2.443870 | 21 |
| 2021-12 | 0.105158 | 2.669398 | 2.564240 | 21 |
| 2022-01 | 0.010753 | 1.536316 | 1.525562 | 21 |
| 2022-02 | 0.018818 | 1.215252 | 1.196434 | 21 |
| 2022-03 | 0.015240 | 1.133785 | 1.118545 | 21 |
| 2022-04 | 0.016115 | 1.457783 | 1.441668 | 21 |
| 2022-05 | -0.008433 | 1.602340 | 1.610773 | 21 |
| 2022-06 | -0.032820 | 1.371427 | 1.404247 | 21 |
| 2022-07 | 0.007444 | 1.675376 | 1.667932 | 21 |
| 2022-08 | -0.011427 | 2.669434 | 2.680861 | 21 |
| 2022-09 | -0.009361 | 3.061544 | 3.070904 | 21 |
| 2022-10 | 0.038833 | 3.065345 | 3.026512 | 21 |
| 2022-11 | 0.042323 | 2.427736 | 2.385413 | 21 |
| 2022-12 | 0.021605 | 2.477808 | 2.456203 | 21 |
| 2023-01 | -0.119014 | 1.871585 | 1.990598 | 21 |
| 2023-02 | -0.090159 | 1.720787 | 1.810946 | 21 |
| 2023-03 | -0.112883 | 1.642414 | 1.755297 | 21 |
| 2023-04 | 0.003907 | 1.391680 | 1.387773 | 21 |
| 2023-05 | 0.004864 | 1.384953 | 1.380089 | 21 |
| 2023-06 | 0.012350 | 1.187747 | 1.175397 | 21 |
| 2023-07 | 0.012312 | 1.441400 | 1.429088 | 21 |
| 2023-08 | -0.005154 | 0.703042 | 0.708196 | 21 |
| 2023-09 | 0.006254 | 0.628992 | 0.622738 | 21 |

Paired pooled-minus-network error by customer sector (episode):

| sector | mean_D | mae1 | mae2 | n_rows |
| --- | ---: | ---: | ---: | ---: |
| C10 | -0.011832 | 1.464362 | 1.476194 | 24 |
| C13 | 0.014504 | 1.362378 | 1.347875 | 24 |
| C14 | 0.022915 | 1.953220 | 1.930305 | 24 |
| C15 | -0.013747 | 1.223264 | 1.237011 | 24 |
| C16 | -0.026812 | 1.442108 | 1.468920 | 24 |
| C17 | -0.017946 | 4.688199 | 4.706145 | 24 |
| C18 | 0.014249 | 0.885546 | 0.871297 | 24 |
| C20 | -0.007681 | 3.959781 | 3.967462 | 24 |
| C21 | -0.005415 | 1.275382 | 1.280798 | 24 |
| C22 | 0.004400 | 1.226711 | 1.222311 | 24 |
| C23 | -0.021793 | 3.487433 | 3.509226 | 24 |
| C24 | -0.037526 | 3.804796 | 3.842322 | 24 |
| C25 | -0.067800 | 1.166622 | 1.234422 | 24 |
| C26 | 0.002735 | 0.944602 | 0.941867 | 24 |
| C27 | 0.013145 | 1.102079 | 1.088934 | 24 |
| C28 | 0.029479 | 1.472358 | 1.442879 | 24 |
| C29 | -0.004959 | 1.129031 | 1.133990 | 24 |
| C30 | 0.050007 | 0.639003 | 0.588996 | 24 |
| C31 | 0.059412 | 0.946253 | 0.886841 | 24 |
| C32 | 0.025098 | 1.589954 | 1.564856 | 24 |
| C33 | 0.031848 | 1.443536 | 1.411688 | 24 |

The episode has 269 of its 504 paired rows with `D_jt < 0` and mean `D` of
`0.002489558471374292`; all episode rows are in `paired_rows_episode.csv` and
`scorecard.json`. It is not used by the decision rule.

### Named paper and metals terms

Weights are `A_{C17,C18} = 0.0848537406` for `C17->C18` and
`A_{C24,C25} = 0.0598152567` for `C24->C25`; the tables display them rounded to
6 decimal places like the other table values. Each row is
`weight * (supplier_growth - leave_customer_out_mean)`, a component of
`z_{j,t}`, not an additional regression column.

Fresh evaluation named terms:

| pair | origin | weight | supplier_growth | leave_customer_out_mean | network_term_component |
| --- | --- | ---: | ---: | ---: | ---: |
| C17->C18 | 2024-01 | 0.084854 | -2.184961 | 0.426358 | -0.221580 |
| C17->C18 | 2024-02 | 0.084854 | 0.169062 | 0.972274 | -0.068156 |
| C17->C18 | 2024-03 | 0.084854 | 2.214741 | 1.298783 | 0.077722 |
| C17->C18 | 2024-04 | 0.084854 | 0.761747 | 0.933224 | -0.014550 |
| C17->C18 | 2024-05 | 0.084854 | 0.924765 | 0.809752 | 0.009759 |
| C17->C18 | 2024-06 | 0.084854 | 1.005876 | 0.710181 | 0.025091 |
| C17->C18 | 2024-07 | 0.084854 | 1.090158 | 0.388452 | 0.059542 |
| C17->C18 | 2024-08 | 0.084854 | 0.584065 | 0.023584 | 0.047559 |
| C17->C18 | 2024-09 | 0.084854 | -0.166945 | -0.063055 | -0.008815 |
| C17->C18 | 2024-10 | 0.084854 | -0.334169 | 0.048484 | -0.032470 |
| C17->C18 | 2024-11 | 0.084854 | 0.249273 | 0.194474 | 0.004650 |
| C17->C18 | 2024-12 | 0.084854 | -0.083577 | 0.059957 | -0.012179 |
| C17->C18 | 2025-01 | 0.084854 | 0.999176 | 0.384557 | 0.052153 |
| C17->C18 | 2025-02 | 0.084854 | 0.082953 | 0.532494 | -0.038145 |
| C17->C18 | 2025-03 | 0.084854 | 1.576142 | 0.869129 | 0.059993 |
| C17->C18 | 2025-04 | 0.084854 | 0.330852 | 0.485675 | -0.013137 |
| C17->C18 | 2025-05 | 0.084854 | 0.661159 | 0.582813 | 0.006648 |
| C17->C18 | 2025-06 | 0.084854 | -0.992564 | 0.287289 | -0.108600 |
| C17->C18 | 2025-07 | 0.084854 | -2.001735 | 0.330937 | -0.197936 |
| C17->C18 | 2025-08 | 0.084854 | -2.502216 | 0.027769 | -0.214679 |
| C17->C18 | 2025-09 | 0.084854 | -2.952555 | 0.020983 | -0.252316 |
| C24->C25 | 2024-01 | 0.059815 | -1.181448 | 0.440201 | -0.096999 |
| C24->C25 | 2024-02 | 0.059815 | -0.591968 | 0.964121 | -0.093078 |
| C24->C25 | 2024-03 | 0.059815 | -0.508045 | 1.328570 | -0.109858 |
| C24->C25 | 2024-04 | 0.059815 | 1.516457 | 0.958297 | 0.033386 |
| C24->C25 | 2024-05 | 0.059815 | 1.932021 | 0.839499 | 0.065349 |
| C24->C25 | 2024-06 | 0.059815 | 2.266148 | 0.724488 | 0.092215 |
| C24->C25 | 2024-07 | 0.059815 | 0.417189 | 0.402465 | 0.000881 |
| C24->C25 | 2024-08 | 0.059815 | -0.835427 | 0.000804 | -0.050019 |
| C24->C25 | 2024-09 | 0.059815 | -1.168628 | -0.086430 | -0.064732 |
| C24->C25 | 2024-10 | 0.059815 | -1.256824 | 0.055539 | -0.078499 |
| C24->C25 | 2024-11 | 0.059815 | -1.351372 | 0.279605 | -0.097557 |
| C24->C25 | 2024-12 | 0.059815 | -0.420699 | 0.136432 | -0.033325 |
| C24->C25 | 2025-01 | 0.059815 | -1.102173 | 0.435173 | -0.091957 |
| C24->C25 | 2025-02 | 0.059815 | -0.768250 | 0.537152 | -0.078083 |
| C24->C25 | 2025-03 | 0.059815 | -1.614995 | 0.837198 | -0.146679 |
| C24->C25 | 2025-04 | 0.059815 | -0.770222 | 0.440027 | -0.072391 |
| C24->C25 | 2025-05 | 0.059815 | -0.860591 | 0.542395 | -0.083920 |
| C24->C25 | 2025-06 | 0.059815 | -1.815874 | 0.288079 | -0.125848 |
| C24->C25 | 2025-07 | 0.059815 | -2.259001 | 0.359709 | -0.156639 |
| C24->C25 | 2025-08 | 0.059815 | -0.955283 | -0.004103 | -0.056895 |
| C24->C25 | 2025-09 | 0.059815 | -0.437255 | 0.035703 | -0.028290 |

2022–23 episode named terms:

| pair | origin | weight | supplier_growth | leave_customer_out_mean | network_term_component |
| --- | --- | ---: | ---: | ---: | ---: |
| C17->C18 | 2021-10 | 0.084854 | 5.693392 | 1.336273 | 0.369718 |
| C17->C18 | 2021-11 | 0.084854 | 8.984070 | 1.510829 | 0.634132 |
| C17->C18 | 2021-12 | 0.084854 | 9.794045 | 1.826891 | 0.676043 |
| C17->C18 | 2022-01 | 0.084854 | 8.939403 | 2.779377 | 0.522701 |
| C17->C18 | 2022-02 | 0.084854 | 6.288038 | 2.949813 | 0.283261 |
| C17->C18 | 2022-03 | 0.084854 | 6.995859 | 3.141758 | 0.327035 |
| C17->C18 | 2022-04 | 0.084854 | 9.800368 | 2.992054 | 0.577711 |
| C17->C18 | 2022-05 | 0.084854 | 10.424401 | 3.035611 | 0.626966 |
| C17->C18 | 2022-06 | 0.084854 | 10.036495 | 2.756551 | 0.617730 |
| C17->C18 | 2022-07 | 0.084854 | 5.014548 | 1.617481 | 0.288254 |
| C17->C18 | 2022-08 | 0.084854 | 1.990877 | 1.063726 | 0.078672 |
| C17->C18 | 2022-09 | 0.084854 | 2.191247 | 0.766002 | 0.120937 |
| C17->C18 | 2022-10 | 0.084854 | 4.055108 | 0.625080 | 0.291051 |
| C17->C18 | 2022-11 | 0.084854 | 2.323072 | 0.457461 | 0.158304 |
| C17->C18 | 2022-12 | 0.084854 | 0.223964 | 0.628754 | -0.034348 |
| C17->C18 | 2023-01 | 0.084854 | -4.205710 | 2.103702 | -0.535377 |
| C17->C18 | 2023-02 | 0.084854 | -4.005069 | 2.174423 | -0.524353 |
| C17->C18 | 2023-03 | 0.084854 | -4.343540 | 2.224993 | -0.557365 |
| C17->C18 | 2023-04 | 0.084854 | -3.527973 | 0.432364 | -0.336049 |
| C17->C18 | 2023-05 | 0.084854 | -3.611067 | 0.334944 | -0.334834 |
| C17->C18 | 2023-06 | 0.084854 | -3.406270 | -0.131290 | -0.277894 |
| C17->C18 | 2023-07 | 0.084854 | -5.289695 | -0.510296 | -0.405550 |
| C17->C18 | 2023-08 | 0.084854 | -2.673306 | -0.684431 | -0.168764 |
| C17->C18 | 2023-09 | 0.084854 | -2.860841 | -0.573633 | -0.194078 |
| C24->C25 | 2021-10 | 0.059815 | 4.924358 | 1.253889 | 0.219550 |
| C24->C25 | 2021-11 | 0.059815 | 7.511445 | 1.507824 | 0.359108 |
| C24->C25 | 2021-12 | 0.059815 | 7.377445 | 1.823505 | 0.332210 |
| C24->C25 | 2022-01 | 0.059815 | 10.490710 | 2.688614 | 0.466684 |
| C24->C25 | 2022-02 | 0.059815 | 8.679339 | 2.790259 | 0.352257 |
| C24->C25 | 2022-03 | 0.059815 | 9.822322 | 2.924731 | 0.412581 |
| C24->C25 | 2022-04 | 0.059815 | 7.469089 | 2.815341 | 0.278365 |
| C24->C25 | 2022-05 | 0.059815 | 6.797984 | 2.915492 | 0.232232 |
| C24->C25 | 2022-06 | 0.059815 | 5.282514 | 2.631538 | 0.158569 |
| C24->C25 | 2022-07 | 0.059815 | 4.082199 | 1.538028 | 0.152180 |
| C24->C25 | 2022-08 | 0.059815 | 1.703114 | 0.988603 | 0.042739 |
| C24->C25 | 2022-09 | 0.059815 | -0.074599 | 0.740413 | -0.048750 |
| C24->C25 | 2022-10 | 0.059815 | -4.157986 | 0.644096 | -0.287238 |
| C24->C25 | 2022-11 | 0.059815 | -4.351774 | 0.584785 | -0.295282 |
| C24->C25 | 2022-12 | 0.059815 | -3.570451 | 0.690102 | -0.254846 |
| C24->C25 | 2023-01 | 0.059815 | -2.923285 | 2.143931 | -0.303097 |
| C24->C25 | 2023-02 | 0.059815 | -2.406014 | 2.100390 | -0.269552 |
| C24->C25 | 2023-03 | 0.059815 | -1.637463 | 2.222659 | -0.230894 |
| C24->C25 | 2023-04 | 0.059815 | -1.256890 | 0.441879 | -0.101612 |
| C24->C25 | 2023-05 | 0.059815 | -1.026460 | 0.372211 | -0.083662 |
| C24->C25 | 2023-06 | 0.059815 | -2.145494 | -0.090528 | -0.122918 |
| C24->C25 | 2023-07 | 0.059815 | -4.942278 | -0.487739 | -0.266449 |
| C24->C25 | 2023-08 | 0.059815 | -4.629328 | -0.644750 | -0.238339 |
| C24->C25 | 2023-09 | 0.059815 | -3.598099 | -0.579491 | -0.180559 |

### Within-customer shuffle (seed 3519, 1,000 draws)

- Seed: `3519`; draws: `1000`; real Model 2 fresh MAE:
  `0.7850564261296029`.
- Shuffled MAEs strictly greater than the real Model 2 MAE: `828` of `1000`.
- Not beaten (`shuffled_MAE <= real_MAE2`): `172` draws; all 172 are strictly
  lower (there are no ties).
- Shuffled MAE minimum: `0.7759767877524594` (draw 241); maximum:
  `0.8071427016526452` (draw 354); mean over the 1,000 draws:
  `0.7867911263764068`.
- All 1,000 draw values are in `results/shuffle_mae.csv`, and
  `scorecard.json` stores `shuffle.shuffled_model2_maes` and `shuffle.beats_count`.

### Decision rule and verdict

The rule is applied to the fresh evaluation origins `2024-01`–`2025-09` with
full double-precision values, without rounding before thresholds:

| condition | required | observed | pass |
| --- | --- | --- | --- |
| 1. Relative improvement | `(MAE1 - MAE2) / MAE1 >= 0.05` | `0.001169427040013105` | **false** |
| 2. Shuffle benchmark | at least `950` of `1000` draws strictly beat real Model 2 | `828` | **false** |
| 3. Both years | Model 2 MAE strictly lower than Model 1 in 2024 and in 2025 | see below | **true** |

- Condition 1 numbers: `MAE1 = 0.7859755672106887`,
  `MAE2 = 0.7850564261296029`,
  `relative_improvement = 0.001169427040013105`.
- Condition 3 numbers: `2024 MAE1 = 0.8508960845487564`,
  `2024 MAE2 = 0.8503752017670189` (pass `true`);
  `2025 MAE1 = 0.6994148774265985`,
  `2025 MAE2 = 0.6979647252797148` (pass `true`).
- `all_conditions_pass = false`; **verdict: `keep_model_1`**.

### Published counterexamples on failure

Conditions 1 and 2 fail, so the failing conditions and their counterexamples are
published here. Condition 3 passes and its year-specific pairs are still
stored in `counterexamples.year_specific_mae_pairs`.

**Negative-`D` fresh rows (Model 1 has lower absolute error than Model 2).**
There are `206` fresh rows with `D_jt < 0` among the `441` paired fresh rows
(`counterexamples.negative_D_row_count`). Their mean `D_jt` is
`-0.008695244248491881`; across all 441 fresh rows the mean `D_jt` is
`0.0009191410810858891` (positive favors Model 2). Negative rows occur in all
21 fresh origins (between 7 and 13 rows per origin) and all 21 customer
sectors (between 2 and 16 rows per sector). The eight sectors with negative
sector mean `D` (`paired_by_sector.csv`) are C10, C16, C17, C20, C22, C23, C24,
and C27; the eight origin months with negative month mean `D`
(`paired_by_origin_month.csv`) are 2024-03, 2024-04, 2024-06, 2024-07, 2024-08,
2024-11, 2025-03, and 2025-07.

Representative counterexample rows from `paired_rows_fresh.csv` (and
`counterexamples.negative_D_rows` in `scorecard.json`), rounded to 6 decimals:

| origin | division | target_month | y | err0 | err1 | err2 | D_jt |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2025-07 | C25 | 2025-10 | 0.000000 | 0.350685 | 0.355999 | 0.411094 | -0.055095 |
| 2025-03 | C25 | 2025-06 | 0.264434 | 0.015039 | 0.008540 | 0.060444 | -0.051905 |
| 2025-07 | C18 | 2025-10 | -0.092894 | 0.407514 | 0.424404 | 0.472530 | -0.048126 |
| 2024-11 | C25 | 2025-02 | 0.000000 | 0.012122 | 0.001706 | 0.043963 | -0.042257 |
| 2024-10 | C25 | 2025-01 | -0.264667 | 0.436015 | 0.453645 | 0.487725 | -0.034080 |
| 2024-08 | C29 | 2024-11 | 0.182983 | 0.088385 | 0.079878 | 0.079927 | -0.000048 |

The most negative row is C25 at origin 2025-07 (target 2025-10):
`y = 0.0`, `err1 = 0.35599859980669457`, `err2 = 0.41109406174102725`,
`D_jt = -0.05509546193433268`. The least negative row is C29 at origin
2024-08 (target 2024-11): `y = 0.18298266770761573`,
`err1 = 0.07987833670657851`, `err2 = 0.07992666015787203`,
`D_jt = -4.832345129351934e-05`. All 206 rows are in
`paired_rows_fresh.csv` (they are the 206 rows with `D_jt < 0`), in
`scorecard.json` under `counterexamples.negative_D_rows`, and listed in
`results/scorecard.md`; month and sector summaries are in
`paired_by_origin_month.csv` and `paired_by_sector.csv`.

**Non-beaten shuffle draws.** There are `172` draws with
`shuffled_model2_mae <= real_model2_mae` (all strictly lower; no ties), of
which `172 = 1000 - 828`. The count is
`counterexamples.non_beaten_shuffle_draw_count` and the full list with draw
indices and values is `counterexamples.non_beaten_shuffle_draws` in
`scorecard.json`; the same draws are the rows of `shuffle_mae.csv` with
`shuffled_model2_mae <= 0.7850564261296029`. First draw in the list: draw 12
with `0.7839264242567135`; last: draw 993 with `0.7844842271654435`. Lowest
shuffled MAE: draw 241 with `0.7759767877524594`; highest non-beaten draw:
draw 728 with `0.7850462621741088`. Representative non-beaten draws (first
five plus extremes):

| draw | shuffled_model2_mae |
| ---: | ---: |
| 12 | 0.783926 |
| 13 | 0.783495 |
| 19 | 0.783751 |
| 23 | 0.778555 |
| 46 | 0.784169 |
| 241 | 0.775977 |
| 728 | 0.785046 |
| 993 | 0.784484 |

The relative-improvement counterexample object
(`counterexamples.relative_improvement` with `mae1`, `mae2`,
`relative_improvement`) and year-specific pairs
(`counterexamples.year_specific_mae_pairs`) are also stored in
`scorecard.json`, and all counterexamples are rendered in `results/scorecard.md`
and `results/scorecard.json`.

## Descriptive and inference caveats

- **Observation timing is historical, not release-aligned.** The stored series
  is a latest-vintage extract; predictor availability is defined by observation
  month `t`, not by publication date, and the extract exposes no per-observation
  publication dates or vintage history. This is a historical timing test, not a
  real-time nowcasting simulation.
- **Overlapping outcomes share information.** Targets are three-month growth
  from consecutive origin months, so adjacent evaluation rows overlap and
  errors, year-specific MAEs, and shuffle draws are not independent samples.
- **Short evaluation window.** Fresh evaluation covers 21 origins (12 in 2024
  and 9 in 2025), 441 rows, and a relatively quiet price period; this limits
  statistical and crisis-period inference.
- **Shuffle is diagnostic only.** The within-customer permutation destroys
  supplier identities while preserving column totals and weight multisets; no
  exact significance interpretation or p-value is attached to the 1,000-draw
  comparison.
- **Thresholds are engineering choices.** The 5% relative-improvement threshold,
  the 950-of-1,000 strict-beat requirement, and the strict yearly comparisons
  are decision-rule thresholds, not statistically calibrated significance
  levels. A quiet evaluation period may limit crisis claims.
- **Episode is descriptive and separate.** The 2022–23 episode uses the
  initial fit and is reported separately; it does not enter the decision rule,
  sensitivity checks, or shuffle.
- **No interpolation.** Missing or non-positive observations are excluded, not
  filled or interpolated.
- **Scope and tooling.** The scorecard and tests run offline with no network,
  no LLM, and no Lean calls; results come solely from the stored panel, stored
  table-32 weights, and deterministic Python/NumPy computation. No official
  Statistics Austria or Eurostat endorsement is implied.

## Reproduction and checks

Run from the repository root. The commands use the dev-shell Python with a
clean environment (`nix develop -i -k HOME -c python ...`); inputs are the
tracked files under `../panel/`, `../../common/`, and
`../../pilot/extracts/statistik_austria/E_tab32.xlsx`.

Regenerate all 14 stored result files deterministically:

```sh
nix develop -i -k HOME -c python experiments/austria_stress/timing/scorecard/scorecard.py
```

Regenerate in memory and check byte-for-byte against stored files without
writing (nonzero exit on any mismatch):

```sh
nix develop -i -k HOME -c python experiments/austria_stress/timing/scorecard/scorecard.py --check
```

Write the same byte-exact file set to another directory:

```sh
nix develop -i -k HOME -c python experiments/austria_stress/timing/scorecard/scorecard.py --output-dir /tmp/scorecard-out
```

Run the five offline checks:

```sh
nix develop -i -k HOME -c python experiments/austria_stress/timing/scorecard/tests/test_regeneration.py
nix develop -i -k HOME -c python experiments/austria_stress/timing/scorecard/tests/test_shuffle.py
nix develop -i -k HOME -c python experiments/austria_stress/timing/scorecard/tests/test_evaluation_rows.py
nix develop -i -k HOME -c python experiments/austria_stress/timing/scorecard/tests/test_scoring_and_terms.py
nix develop -i -k HOME -c python experiments/austria_stress/timing/scorecard/tests/test_decision_rule.py
```

Observed on this tree (all exit status 0):

- `scorecard.py --check` — `ok: 14 result files byte-identical`.
- `test_regeneration.py` — `ok: 14 stored result files regenerated byte-identically, panel digest verified, --check accepts stored and rejects tampered`.
- `test_shuffle.py` — `ok: 1000-draw within-customer shuffle preserves column totals, weight multisets, excludes self purchases, matches seed-3519 reference and stored MAEs`.
- `test_evaluation_rows.py` — `ok: validity/windows match, nested OLS fits match independent reference and stored fits, evaluation rows identical across models and shuffle, no lookahead/refit`.
- `test_scoring_and_terms.py` — `ok: independent MAE, paired tables, yearly/episode scores, drop-sector/drop-quarter sensitivity and named paper/metals terms match production and stored results`.
- `test_decision_rule.py` — `ok: decision rule conditions, boundary cases and counterexamples match stored results and scorecard.md`.
