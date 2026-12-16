# Austria energy-stress pilot reproduction

This directory reconstructs the Austria energy-stress pilot in Python from stored
public extracts. It implements sections 1–3 of the accompanying research note
(`docs/austria-stress-experiment.md`): the 2019 input-output exposure network,
the price and volume rank scores for direct, common-mix, one-tier and all-tier
exposure, the leave-one-out sensitivity ranges, the annual price windows and the
food and printing diagnostics.

The exercise is descriptive and retrospective. It freezes the 2019 domestic
product-by-product input structure and compares model exposure rankings with
observed domestic producer price changes (2022 annual mean over 2021) and
calendar-adjusted production volume changes (2023 annual mean over 2021). It
makes no causal claim, no forecast and no claim about what was known in 2021.
The later experiments live in sibling directories, each with its own README:
`timing/panel/` (frozen design `DESIGN.md` and the 2016–2025 monthly panel),
`timing/scorecard/` (the supplier-identity scorecard and decision-rule verdict),
`physical/inventory/` (paper and printing data inventory) and
`physical/capacity/` (capacity scenarios and fulfilment curves).

## Layout

- `common/` — shared reader library for downstream monthly-panel work:
  `__init__.py` exports the public API, `io_tables.py` reads the Statistics
  Austria xlsx tables, `crosswalk.py` maps manufacturing divisions to product
  indices, and `eurostat.py` parses JSON-stat 2.0 extracts and computes the
  twelve-month annual mean. No file here imports the pilot.
- `pilot/pilot.py` — reproducible pilot computation and deterministic report
  with published-number comparison.
- `pilot/verify.py` — independent verification that does not import
  `pilot.py`; recomputes all-tier sensitivities by an iterative path sum and
  from the official table-34 inverse coefficients.
- `pilot/extracts/` — stored local extracts plus `manifest.json`.
- `pilot/extracts/statistik_austria/E_tab32.xlsx` and `E_tab34.xlsx` — official
  Statistics Austria 2019 workbooks, byte-identical to the cited archive.
- `pilot/extracts/eurostat/sts_inppd_m.json` and `sts_inpr_m.json` — raw
  Eurostat dissemination JSON-stat 2.0 responses as received.
- `common/tests/test_crosswalk.py`, `common/tests/test_twelve_month_rule.py`
  and `pilot/tests/test_manifest.py`, `pilot/tests/test_pilot_output.py`,
  `pilot/tests/test_common_mix.py`, `pilot/tests/test_verify.py` — standalone
  script tests.

Analysis, verification and tests read stored local extracts only. They never
touch the network or an LLM, and they add no downloader or fetch command.

## Stored extracts and provenance

Every stored file is recorded in `pilot/extracts/manifest.json`
(`schema_version` 1). Each entry carries `path`, `source_url`,
`fetch_date_utc`, `sha256` (lowercase hex of the stored bytes) and
`response_format`; the Statistics Austria entries also carry
`source_archive_url`, `archive_sha256` and `archive_member`. The Statistics
Austria workbooks were fetched at `2026-12-16T14:40:01Z` and the Eurostat
extracts at `2026-12-16T17:22:15Z`.

Statistics Austria archive:
`https://www.statistik.at/fileadmin/user_upload/Online_Input-Output-Tabelle.zip`,
archive SHA-256
`cdcd9469d0275e3d81d6193f26ce89b8f54de1d895dd5954df4b47758c71e4fe`.

- `pilot/extracts/statistik_austria/E_tab32.xlsx`, archive member
  `Online_Input-Output-Tabellen/E_tab32.xlsx`, stored SHA-256
  `bb3001723e65a8b4d52d4a6ddd9f263c90c844fb9309c303ca0541c7f9b8e399`.
- `pilot/extracts/statistik_austria/E_tab34.xlsx`, archive member
  `Online_Input-Output-Tabellen/E_tab34.xlsx`, stored SHA-256
  `7208dda8e50281749cc89cdab74860e4d9a52db7704b3dc57a5a8ef2c468670f`.

Eurostat extracts (`format=JSON`, `lang=en`, `geo=AT`,
`sinceTimePeriod=2016-01`, `untilTimePeriod=2023-12`, `nace_r2` filtered to C10, C13–C18, C20–C33 and D35;
the responses cover 2016-01..2023-12, 96 months, with no status flags; the extracts stop at 2023-12 so the later
monthly timing experiment is designed before any post-2023 price observation is stored):

- `pilot/extracts/eurostat/sts_inppd_m.json`, query URL
  `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_inppd_m?format=JSON&lang=en&geo=AT&sinceTimePeriod=2016-01&untilTimePeriod=2023-12&nace_r2=C10&nace_r2=C13&nace_r2=C14&nace_r2=C15&nace_r2=C16&nace_r2=C17&nace_r2=C18&nace_r2=C20&nace_r2=C21&nace_r2=C22&nace_r2=C23&nace_r2=C24&nace_r2=C25&nace_r2=C26&nace_r2=C27&nace_r2=C28&nace_r2=C29&nace_r2=C30&nace_r2=C31&nace_r2=C32&nace_r2=C33&nace_r2=D35&indic_bt=PRC_PRR_DOM&s_adj=NSA&unit=I21`,
  response format `JSON-stat 2.0`, stored SHA-256
  `7ae9b2321587c461f150a5c3d1024787c5d9697c5766ea8348cb54eec79b9862`.
- `pilot/extracts/eurostat/sts_inpr_m.json`, query URL
  `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_inpr_m?format=JSON&lang=en&geo=AT&sinceTimePeriod=2016-01&untilTimePeriod=2023-12&nace_r2=C10&nace_r2=C13&nace_r2=C14&nace_r2=C15&nace_r2=C16&nace_r2=C17&nace_r2=C18&nace_r2=C20&nace_r2=C21&nace_r2=C22&nace_r2=C23&nace_r2=C24&nace_r2=C25&nace_r2=C26&nace_r2=C27&nace_r2=C28&nace_r2=C29&nace_r2=C30&nace_r2=C31&nace_r2=C32&nace_r2=C33&nace_r2=D35&indic_bt=PRD&s_adj=CA&unit=I21`,
  response format `JSON-stat 2.0`, stored SHA-256
  `d5b927e00697249d228f4b4417502e4f9646f1476727ebc051cebfb5201ef9b9`.

The Eurostat reader omits absent, `null`, status-flagged and non-numeric cells
without interpolation. An annual mean requires all twelve monthly keys
`YYYY-01`..`YYYY-12` with finite numeric values; otherwise a `ValueError` names
the year and the missing months. No euro-to-tonne conversion is performed.

## Method summary

Read each column of the 2019 table-32 domestic coefficient matrix as the recipe
for one euro of output. Product 35 (electricity, gas, steam and air conditioning)
is the shock; the other 73 products form `N`.

- `A` — 74×74 product-by-product domestic coefficient matrix, entry `A[i, j]`
  equal to domestic product `i` input per euro of product `j`.
- `e` — product 35, at index 28 of the stored product order.
- `N` — the 73 remaining products, including services. `B = A[N, N]`,
  `d_j = A[e, j]`.
- Direct exposure — `d`.
- One-tier exposure — `d + Bᵀ d`.
- All-tier exposure — `h` solving `(I − Bᵀ) h = d`, i.e. the path sum
  `d + Bᵀ d + (Bᵀ)² d + …`.
- Common-mix synthetic matrix — with `s_j = Σ_i B_ij`, `r_i = Σ_j B_ij`,
  `T = Σ_{k,j} B_kj` and `q_i = r_i / T`, form `B' = q sᵀ`. `B'` preserves the
  unweighted row and column sums of `B`; solving the same recursion on `B'`
  gives the common-mix exposure. The comparison is descriptive and was added as
  a diagnostic.
- Manufacturing crosswalk — 21 equal-weight divisions: C10, C13–C18 and
  C20–C33. C11–C12 (combined in the table) and C19 (refining) are excluded
  rather than guessed; all 74 products remain available as intermediates.
- Outcomes — domestic producer price percentage change (PRC_PRR_DOM, NSA)
  2022 annual mean over 2021, and the negative of calendar-adjusted production
  volume percentage change (PRD, CA) 2023 annual mean over 2021. One division
  per score, equal weight, same sample for both outcomes.
- Scoring — Spearman rank correlation; the main statistic is the full-tier score
  minus the direct score. Leave-one-out omits each of the 21 scoring divisions
  in turn. Annual windows reuse the same 2019 structure.
- Numerical checks — the maximum absolute discrepancy between the normalized
  row `L_ej/L_ee` (`L = (I − A)⁻¹`, `j ∈ N`) and Statistics Austria's published
  table 34 must be below `7e-11`, and the spectral radius of `A` is reported.

## Commands

The repository dev shell in `flake.nix` provides Python with numpy, scipy and
openpyxl. Passing `-i -k HOME` isolates the invocation from the caller's
environment. Run every command from the repository root using tracked files
only:

```bash
nix develop -i -k HOME -c python experiments/austria_stress/pilot/pilot.py
nix develop -i -k HOME -c python experiments/austria_stress/pilot/verify.py
nix develop -i -k HOME -c python experiments/austria_stress/pilot/tests/test_manifest.py
nix develop -i -k HOME -c python experiments/austria_stress/pilot/tests/test_pilot_output.py
nix develop -i -k HOME -c python experiments/austria_stress/pilot/tests/test_common_mix.py
nix develop -i -k HOME -c python experiments/austria_stress/pilot/tests/test_verify.py
nix develop -i -k HOME -c python experiments/austria_stress/common/tests/test_crosswalk.py
nix develop -i -k HOME -c python experiments/austria_stress/common/tests/test_twelve_month_rule.py
```

`pilot.py` prints the exposure scores, leave-one-out table, annual windows,
food and printing diagnostics and published-number comparison, ending with:

```text
Published-number comparison: all 50 checks ok
```

`verify.py` prints the path-sum and official-inverse report, ending with:

```text
Overall status: PASS (7 checks)
Exit code: 0
```

The tests print one line and exit 0 on success:

```text
ok: four stored extracts match manifest sha256 provenance and openpyxl is available in the dev shell
ok: pilot report matches all 50 published checks and parsed internal relations
ok: common_mix_matrix preserves margins on synthetic and stored table 32 matrices and rejects invalid inputs
ok: verify report and independence copy pass
ok: both stored IOTAB tables parse to 74 product codes and oriented 74x74 coefficients, and the 21-division crosswalk excludes C11-C12 and C19
ok: both stored Eurostat extracts decode 22 rows of 96 month cells (2016-01..2023-12) with no later periods, complete 2016-2023 annual means, synthetic absent/null/status-flagged/non-numeric cells omitted, and a synthetic incomplete year rejected by ValueError
```

## Shared IOTAB loader interface

With the repository root on `sys.path` (as when running from the repository
root), downstream work imports the shared package without any pilot internals
or network access:

```python
from experiments.austria_stress.common import (
    load_product_table,
    ProductTable,
    MANUFACTURING_DIVISIONS,
    manufacturing_crosswalk,
    read_eurostat_extract,
    EurostatExtract,
    EurostatRow,
    annual_mean,
)
```

- `load_product_table(path) -> ProductTable` — reads one stored Statistics
  Austria xlsx workbook (table 32 or table 34 layout: header row 6, columns
  3..76, 74 products) from an explicit local path.
  `ProductTable.product_codes` is a tuple of 74 codes in table order with
  surrounding whitespace stripped; `ProductTable.coefficients` is a float64
  array of shape `(74, 74)` where `[i, j]` is domestic product `i` input per
  euro of product `j`. Product code `35` is at index 28.
- `MANUFACTURING_DIVISIONS` — tuple of the 21 division codes in fixed order:
  C10, C13, C14, C15, C16, C17, C18, C20 through C33.
- `manufacturing_crosswalk(product_codes) -> dict[str, int]` — maps each of the
  21 divisions to its 0-based product index in the loaded two-digit product
  labels (for example `"10"`); raises `ValueError` on a missing or duplicate
  match. Excluded divisions are absent while all products remain in the table.
- `read_eurostat_extract(path) -> EurostatExtract` — parses one stored Eurostat
  JSON-stat 2.0 response from an explicit local path using the standard library.
  `EurostatExtract.dimensions` lists dimension names in `id` order;
  `EurostatExtract.rows` holds one `EurostatRow` per combination of non-time
  dimensions. `EurostatRow.dimensions` maps dimension names to codes and
  `EurostatRow.values` maps period strings such as `"2016-01"` to floats,
  omitting absent, `null`, status-flagged and non-numeric cells without
  interpolation. Consumers select rows by iterating `EurostatExtract.rows` and
  matching `EurostatRow.dimensions` on non-time dimension codes.
  Both stored extracts decode to 22 rows of 96 month cells (`2016-01`..`2023-12`). The stored extracts contain all 22 × 96 cells with no status flags; the omission of absent, `null`, status-flagged and non-numeric cells is exercised against a synthetic JSON-stat fixture written to a temporary directory and removed on exit in `test_twelve_month_rule.py`.
- `annual_mean(values, year) -> float` — free function returning the arithmetic
  mean of the twelve monthly values `"YYYY-01"`..`"YYYY-12"` for a four-digit
  year, and only when all twelve are present and finite numeric; otherwise raises
  `ValueError` naming the year and missing months.
  `EurostatRow.annual_mean(year)` delegates to it with the row's values. There
  is no interpolation.

## Results

The report compares every number published in sections 2–3 of the research note
against the stored extracts. All 50 published-number checks pass at printed
precision.

| Exposure used to order sectors | Domestic price rise, 2022 vs 2021 | Volume loss, 2023 vs 2021 |
|---|---:|---:|
| Direct utility share `d` | 0.622 | 0.591 |
| Common supplier mix | 0.688 | 0.566 |
| Direct plus one supplier tier `d + Bᵀ d` | 0.697 | 0.553 |
| All domestic tiers `h` | 0.697 | 0.553 |

Full minus direct: price `+0.075`, volume `−0.038`. Remaining price-rank
advantage of actual links over the common-mix synthetic table: `0.009`.

Leave-one-out full-minus-direct differences over the 21 scoring divisions:
price `+0.036` to `+0.089`; volume `−0.068` to `−0.018`, negative in every
omission.

| Annual price comparison | Direct | All tiers | Difference |
|---|---:|---:|---:|
| 2017 vs 2016 | 0.000 | 0.005 | +0.005 |
| 2018 vs 2017 | 0.356 | 0.404 | +0.048 |
| 2019 vs 2018 | −0.330 | −0.225 | +0.105 |
| 2022 vs 2020 | 0.682 | 0.743 | +0.061 |
| 2023 vs 2022 | −0.383 | −0.344 | +0.039 |

| Division | Direct share | All-tier sensitivity | Direct rank → full rank | Observed price rise and rank |
|---|---:|---:|---:|---:|
| Food C10 | 1.65% | 2.71% | 7 → 5 | 14.70%, 4th |
| Printing C18 | 1.45% | 2.21% | 10 → 7 | 2.82%, 14th |

Immediate-supplier decomposition of indirect exposure: agriculture accounts for
48.6% of food's indirect exposure; paper accounts for 55.6% of printing's
indirect exposure. Observed 2022 price rises: utility D35 `49.35%`, paper C17
`28.52%`. Food C10 direct utility share is `1.648` cents per euro of output;
its all-tier coefficient is `0.02705` per euro, giving modelled cost pressure
`0.02705 × 49.35% ≈ 1.335` percentage points (about 1.34 percentage points).

Numerical checks: the maximum absolute discrepancy against Statistics Austria's
published table 34 is `6.941e-11` (below the `7e-11` threshold); the spectral
radius of `A` is `0.616` (full value `0.615826173442722`). The independent
verifier agrees with the official inverse: path-sum `h` for Food C10 is
`0.027053105127` against official-inverse `0.027053105113`, and for Printing
C18 is `0.022052611090` against `0.022052611123`. All seven verification checks
pass.
