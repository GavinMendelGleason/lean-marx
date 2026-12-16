# Austria production-network timing panel

This directory holds the frozen timing-test design and the stored 2016–2025 monthly Austrian producer-price panel. Models, scoring, and supplier-weight shuffles are **not** implemented here; this directory only provides the design document, the stored data extract with its provenance, the coverage table, an offline panel reader, and offline checks.

## Directory layout

- `DESIGN.md` — frozen design: target, supplier terms, nested models, splits, scoring, supplier-weight shuffle, and decision rule.
- `data/sts_inppd_m.json` — stored Eurostat JSON-stat extract.
- `data/manifest.json` — source URL, fetch date, SHA-256, response metadata, and publication/revision limits.
- `panel.py` — offline panel reader and frozen origin-slice builder.
- `coverage.py` — recomputes `coverage.csv` from the 2019 Statistics Austria table 32.
- `coverage.csv` — 21-row panel coverage table by customer division.
- `acquire.py` — manual provenance acquisition step; not part of the tests.
- `tests/` — four standalone offline check scripts.

## Design summary

The authoritative specification is `DESIGN.md`. Key definitions:

- **Target:** \(y_{j,t} = 100 \ln(P_{j,t+3}/P_{j,t})\), the three-month log price growth in percentage points for customer division \(j\) at forecast origin month \(t\).
- **Supplier growth:** \(g_{i,t} = 100 \ln(P_{i,t}/P_{i,t-3})\).
- **Supplier set:** for each customer division \(j\), \(S_j\) is the 20 other matched manufacturing divisions; the customer's own row is excluded. Division `D35` is a separate common utility driver and is never in \(S_j\).
- **Weights and supplier terms:** from 2019 Statistics Austria table 32 through the common IOTAB loader/crosswalk, \(A_{ij}\) is domestic product \(i\) input per euro of output product \(j\), \(m_j = \sum_{i \in S_j} A_{ij}\), \(\bar g_{-j,t}\) is the equal-weight leave-customer-out mean supplier growth, and \(z_{j,t} = \sum_{i \in S_j} A_{ij}(g_{i,t} - \bar g_{-j,t})\) is the network term. The direct domestic utility share is \(d_j = A_{35,j}\).
- **Three nested models:** pooled OLS with one intercept per division and one common slope per non-intercept term. Model 0 includes own growth, leave-customer-out mean growth, utility growth, and its interaction with \(d_j\); Model 1 adds \(m_j \bar g_{-j,t}\); Model 2 adds \(z_{j,t}\).
- **Splits:** the initial fit uses all valid rows with target month ending on or before `2021-12`. The separate 2022–23 episode uses that same fit and scores targets `2022-01` through `2023-12`. The fresh fit uses targets ending on or before `2023-12`, and the fresh evaluation origins are `2024-01` through `2025-09` (targets `2024-04` through `2025-12`).
- **Scoring:** primary MAE averages absolute errors equally across divisions within each origin month, then equally across origins. Paired error is Model 1 absolute error minus Model 2 absolute error per division-origin pair, with sector-drop and quarter-drop sensitivity checks.
- **Supplier-weight shuffle:** seed `3519`, 1,000 draws, one generator sequentially shuffled per customer over the 20 off-diagonal supplier weights; diagnostic only.
- **Decision rule:** advance to Model 2 only if real Model 2 primary MAE improves on Model 1 by at least 5% relative, beats at least 950 of the 1,000 shuffled alternatives strictly, and is strictly lower than Model 1 separately in 2024 and in 2025 fresh evaluation origins.

## Stored data provenance

- **Source URL:** `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_inppd_m?format=JSON&lang=en&geo=AT&sinceTimePeriod=2016-01&untilTimePeriod=2025-12&nace_r2=C10&nace_r2=C13&nace_r2=C14&nace_r2=C15&nace_r2=C16&nace_r2=C17&nace_r2=C18&nace_r2=C20&nace_r2=C21&nace_r2=C22&nace_r2=C23&nace_r2=C24&nace_r2=C25&nace_r2=C26&nace_r2=C27&nace_r2=C28&nace_r2=C29&nace_r2=C30&nace_r2=C31&nace_r2=C32&nace_r2=C33&nace_r2=D35&indic_bt=PRC_PRR_DOM&s_adj=NSA&unit=I21`
- **Filters:** `PRC_PRR_DOM`, `NSA`, `I21`, `AT`.
- **Periods:** `2016-01` through `2025-12` (120 months).
- **Cross-section:** 21 matched manufacturing divisions (`C10`, `C13`, `C14`, `C15`, `C16`, `C17`, `C18`, `C20`, `C21`, `C22`, `C23`, `C24`, `C25`, `C26`, `C27`, `C28`, `C29`, `C30`, `C31`, `C32`, `C33`) plus utility division `D35`: 22 series × 120 months, all finite, with no interpolation.
- **Fetch date (UTC):** `2026-12-16T17:38:33Z`.
- **Stored file:** `data/sts_inppd_m.json`, 41,109 bytes.
- **SHA-256:** `45fe84a4f21eb19f32781039c24900726b030a696a5dbd29dc24ce2333facab0`.
- **Response metadata exposed:** response format JSON-stat 2.0; `updated` `2026-12-16T11:00:00+0100`; `version` `2.0`; `class` `dataset`; label `Producer prices in industry, domestic market - monthly data`; `source` `ESTAT`; dataset `id` and `size` (`[1, 1, 22, 1, 1, 1, 120]`); `status_present` `false`; extension dataset id `STS_INPPD_M` version `1.0`; datastructure id `STS_INPPD_M` version `201.0`; and annotations with dissemination/update timestamps (`DISSEMINATION_TIMESTAMP_DATA`, `DISSEMINATION_TIMESTAMP_GLOBAL`, `DISSEMINATION_TIMESTAMP_PLANNED`, `UPDATE_DATA` at `2026-12-16T11:00:00+0100`, `UPDATE_STRUCTURE` at `2026-12-05T11:00:00+0100`), DOI `10.2908/STS_INPPD_M`, `CREATED` `2010-03-17T21:41:25+0100`, and observation-period/count information (`OBS_PERIOD_OVERALL_OLDEST` `1975-01`, `OBS_PERIOD_OVERALL_LATEST` `2026-11`, `OBS_COUNT` `7317419`).
- **Not exposed by the response:** per-observation publication dates, a release calendar, and vintage/revision history. The stored values are the latest vintage at the fetch date; this is a historical timing test using observation months, not publication-aligned availability.

## Coverage table

`coverage.csv` has 21 rows, one per customer division. For each customer division \(j\), coverage is computed from the 2019 Statistics Austria table 32 via the common IOTAB loader and crosswalk:

- Denominator: column sum over all 74 domestic product rows, \(A_{ij}\).
- Numerator (manufacturing covered spending): sum over the 21 matched manufacturing product rows, including the customer's own row.
- Utility spending: the product `35` row.
- Panel covered spending: manufacturing covered spending plus utility spending.
- `manufacturing_share = manufacturing_covered_spending / domestic_intermediate_spending`.
- `utility_share = utility_spending / domestic_intermediate_spending`.
- `panel_share = panel_covered_spending / domestic_intermediate_spending`.

The customer's own row is included in coverage because its price is in the panel, while supplier terms in `DESIGN.md` exclude the own row. Uncovered domestic spending is mostly services and other products outside the 22-series manufacturing/utility price panel.

`panel_share` ranges from `0.22308265515379097` (`C15`) to `0.7012320087280599` (`C29`). Percentages below are rounded from `panel_share` in `coverage.csv`:

| Division | panel_share (%) |
| --- | ---: |
| C10 | 30.44 |
| C13 | 56.52 |
| C14 | 40.60 |
| C15 | 22.31 |
| C16 | 48.47 |
| C17 | 44.81 |
| C18 | 52.47 |
| C20 | 55.05 |
| C21 | 47.09 |
| C22 | 42.25 |
| C23 | 34.84 |
| C24 | 56.11 |
| C25 | 60.90 |
| C26 | 54.66 |
| C27 | 59.23 |
| C28 | 50.16 |
| C29 | 70.12 |
| C30 | 67.34 |
| C31 | 48.90 |
| C32 | 44.24 |
| C33 | 44.32 |

## Panel API (`panel.py`)

All functions read stored files only; they perform no model fitting.

- `load_manifest(path=MANIFEST_PATH)` — loads and validates the manifest schema.
- `verify_extract(manifest=None, data_path=DATA_PATH)` — verifies the stored extract bytes against the manifest SHA-256 and returns the bytes.
- `load_panel(manifest_path=MANIFEST_PATH, data_path=DATA_PATH)` — verifies and loads the complete 22-division × 120-month panel as a `MonthlyPanel`; rejects missing, extra, duplicate, non-finite, or wrong-division data.
- `MonthlyPanel.series(division)` and `MonthlyPanel.value(division, period)` — access a division's monthly series or one value.
- `month_shift(period, months)` — calendar-month arithmetic on `YYYY-MM` strings.
- `growth(panel, division, origin)` — three-month log price growth in percentage points.
- `load_supplier_terms(table32_path=TABLE32_PATH)` — reads table-32 supplier weights, `m_j`, and utility shares `d_j`.
- `origin_slice(panel, origin, division, terms=None)` — returns an `OriginSlice` with fields `origin`, `division`, `predictors`, `predictor_months`, `target_month`, and `target_value`. Predictors use only observations at `t-3` and `t`; the target uses `t+3`. Missing observations raise `ValueError`.

## Checks

The four scripts in `tests/` are standalone, offline, and use no network or LLM; they check only stored files and read-only repository history.

Run from the repository root:

```sh
nix develop -i -k HOME -c python experiments/austria_stress/timing/panel/tests/test_git_history_order.py
nix develop -i -k HOME -c python experiments/austria_stress/timing/panel/tests/test_panel_provenance.py
nix develop -i -k HOME -c python experiments/austria_stress/timing/panel/tests/test_coverage_table.py
nix develop -i -k HOME -c python experiments/austria_stress/timing/panel/tests/test_temporal_alignment.py
```

Observed results (all exit status 0):

- `test_git_history_order.py` — checks that the design commit `128dee9d02aaa188ebdf5b3cf6560652c1f7a275` precedes every commit introducing or changing post-2023 stored observations, and that the design commit introduced no post-2023 observations. Output: `ok: design commit 128dee9d02aaa188ebdf5b3cf6560652c1f7a275 precedes 1 post-2023 observation commit(s)`.
- `test_panel_provenance.py` — checks manifest provenance, exact source URL and filters, fetch date, SHA-256 and byte verification, response metadata, 22 × 120 finite cells, and rejection of a tampered stored copy. Output: `ok: manifest provenance, hash verification, response metadata and offline 22x120 panel verified`.
- `test_coverage_table.py` — checks `coverage.csv` against recomputation from table 32 for all 21 divisions, including own-row and utility coverage, and verifies deterministic regeneration. Output: `ok: coverage.csv matches table-32 recomputation for 21 divisions with own-row and utility coverage`.
- `test_temporal_alignment.py` — checks all 21 divisions across 114 origins (`2016-04` through `2025-09`): predictors use only observations at or before the origin, post-origin perturbation leaves predictors unchanged, targets use `t+3` and end by `2025-12`, and origin `2025-09` targets `2025-12`. Output: `ok: all 21 divisions across 114 origins have predictors using only <= origin and targets at t+3 ending by 2025-12`.

## Other commands

- Regenerate `coverage.csv` from table 32 (deterministic output): `nix develop -i -k HOME -c python experiments/austria_stress/timing/panel/coverage.py`
- `acquire.py` is a manual provenance acquisition step that fetches the Eurostat extract and writes the data and manifest; it refuses to run until `DESIGN.md` is committed in git history and is **not** part of the tests: `nix develop -i -k HOME -c python experiments/austria_stress/timing/panel/acquire.py`
