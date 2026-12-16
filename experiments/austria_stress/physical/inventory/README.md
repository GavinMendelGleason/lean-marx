# Austrian paper and printing physical inventory

A monthly-period physical inventory for Austrian paper, pulp and printing. Every
quantity is either resolved from a stored Eurostat JSON-stat extract or carries
an explicit, registered scenario range with a unit and rationale. Material and
energy balances are checked by standalone scripts. No monetary data or currency
conversion is stored or performed.

Directory layout:

| Path | Contents |
|---|---|
| `data/eurostat_for_pp_AT_2025_THS_T.json` | Stored `FOR_PP` extract, unchanged bytes |
| `data/eurostat_nrg_bal_c_AT_2025_FC_IND_PPP_E_TJ.json` | Stored `NRG_BAL_C` extract, unchanged bytes |
| `data/manifest.json` | Extract registry: paths, URLs, citations, fetch dates, SHA-256, units, dimensions, conversions |
| `data/inventory.json` | Grades, activities, parameters, scenario labels and scenario definitions |
| `schema/inventory.schema.json` | JSON Schema draft 2020-12 for `data/inventory.json` |
| `inventory.py` | Offline loader, `PhysicalSystem` builder and balance report |
| `tests/test_inventory.py` | Manifest, schema, provenance, unit, extract recomputation and API checks |
| `tests/test_balances.py` | Sourced, grade, energy, activity, monthly and scenario balance checks |
| `tests/test_monthly_interface_contract.py` | Derived monthly quantities, loaded manifest context and grade nonnegativity checks |

## Sources

Both extracts are annual 2025 Austria (`AT`) JSON-stat responses fetched on
`2026-12-16`. The stored files are never fetched during loading or testing.

### `for_pp`

- Dataset: Eurostat `FOR_PP`, "Pulp, paper and paperboard".
- Citation: `Eurostat, FOR_PP (Pulp, paper and paperboard), extraction AT 2025, DOI 10.2908/FOR_PP, data updated 2026-11-20.`
- Fetch date: `2026-12-16`.
- Stored path: `data/eurostat_for_pp_AT_2025_THS_T.json`.
- SHA-256: `e005af529991408f2c35dd1a5bca7c827152ee086806f74719a2b03c2e907f70`.
- Unit: `THS_T` (thousand tonnes), `freq=A`, `geo=AT`, `time=2025`.
- Dissemination API query (all stored dimension codes explicitly filtered):

  ```text
  https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/FOR_PP?format=JSON&lang=EN&freq=A&unit=THS_T&prod_wd=PL,PL_MC_SCH,PL_CH,PL_CH_SA,PL_CH_SAB,PL_CH_SI,PL_DS,PLO,PLO_NW,PLO_RC,RCP,PP,PP_GR,PP_GR_NP,PP_GR_MC,PP_GR_NW,PP_GR_CO,PP_HS,PP_PK,PP_PK_CS,PP_PK_CB,PP_PK_WR,PP_PK_O,PP_O&stk_flow=PRD,IMP,IMP_XEU,EXP,EXP_XEU&geo=AT&time=2025
  ```

- Dimensions: `freq` (`A`), `unit` (`THS_T`), `prod_wd` (24 codes, including
  `PP` and its four paper-grade children), `stk_flow` (`PRD`, `IMP`, `IMP_XEU`,
  `EXP`, `EXP_XEU`), `geo` (`AT`), `time` (`2025`). All present statuses are
  `p` (provisional). Eleven leaf production (`PRD`) cells are absent:
  `PL_MC_SCH`, `PL_CH_SA`, `PL_CH_SAB`, `PL_CH_SI`, `PLO_NW`, `PP_GR_NP`,
  `PP_GR_MC`, `PP_GR_NW`, `PP_PK_CB`, `PP_PK_WR`, `PP_PK_O`. The parent
  aggregation `PP_GR + PP_HS + PP_PK + PP_O = PP` is complete for `PRD`, `IMP`
  and `EXP`, and no absent leaf is re-created as a sourced row.

### `nrg_bal_c`

- Dataset: Eurostat `NRG_BAL_C`, "Complete energy balances".
- Citation: `Eurostat, NRG_BAL_C (Complete energy balances), nrg_bal FC_IND_PPP_E, extraction AT 2025, DOI 10.2908/NRG_BAL_C, data updated 2026-12-10.`
- Fetch date: `2026-12-16`.
- Stored path: `data/eurostat_nrg_bal_c_AT_2025_FC_IND_PPP_E_TJ.json`.
- SHA-256: `f6916f1dcb6549172f57f17d5063f8dc514ed40d551fc025ad14608895fa54d8`.
- Unit: `TJ`, `freq=A`, `nrg_bal=FC_IND_PPP_E`, `siec` (73 codes including
  `TOTAL`), `geo=AT`, `time=2025`.
- Dissemination API query:

  ```text
  https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/NRG_BAL_C?format=JSON&lang=EN&freq=A&nrg_bal=FC_IND_PPP_E&siec=TOTAL,C0000X0350-0370,C0110,C0121,C0129,C0210,C0220,C0311,C0312,C0320,C0330,C0340,C0350-0370,C0350,C0360,C0371,C0379,P1000,P1100,P1200,S2000,G3000,O4000XBIO,O4100_TOT,O4200,O4300,O4400X4410,O4500,O4610,O4620,O4630,O4640,O4651,O4652XR5210B,O4653,O4661XR5230B,O4669,O4671XR5220B,O4680,O4691,O4692,O4693,O4694,O4695,O4699,RA000,RA100,RA200,RA300,RA410,RA420,RA500,RA600,R5110-5150_W6000RI,R5160,R5210P,R5210B,R5220P,R5220B,R5230P,R5230B,R5290,R5300,W6100,W6210,W6220,W6100_6220,N900H,E7000,H8000,BIOE,FE,HYD&unit=TJ&geo=AT&time=2025
  ```

- The sector cell `FC_IND_PPP_E / TOTAL` is `64002.257 TJ` for 2025. Nine leaf
  SIEC cells carry status `m` and have no numeric value (`O4300`,
  `O4400X4410`, `O4500`, `RA100`, `RA300`, `RA420`, `RA500`, `RA600`,
  `N900H`); the leaf sum treats absent cells as zero and equals `64002.256 TJ`,
  within `0.01 TJ` of `TOTAL`.

### Fetch and hash procedure

1. Query the Eurostat dissemination API URL above and save the response body
   directly as the listed stored path.
2. Confirm `sha256sum <path>` equals the manifest `sha256` for that extract.
3. Confirm the extract dimensions in `data/manifest.json` match the stored
   JSON-stat dimension category order. The loader verifies the manifest hash
   before parsing any stored value.

## Schema

`data/inventory.json` is validated against `schema/inventory.schema.json`
(draft 2020-12) with `additionalProperties: false` throughout. Top-level keys
are `schema_version` (`1`), `period` (`"month"`), `reference_year` (`2025`),
`geography` (`"AT"`), `grades`, `activities`, `parameters`, `scenario_labels`
and `scenarios`.

Every numeric quantity is an object with:

- exactly one closed-vocabulary `unit`;
- exactly one of `source` or `scenario`;
- `source`: `extract` (`for_pp` or `nrg_bal_c`), `dataset`, `filters` (all six
  JSON-stat dimensions), `source_unit` (`THS_T` or `TJ`), `scale` and
  `month_divisor` (`1` or `12`);
- `scenario`: registered `label`, `range` with `low <= base <= high`, and
  non-empty `rationale`. A derived scenario row may also carry `derived_from`,
  a non-empty list of quantity paths it adjusts.

Quantity rows never carry hand-copied numeric values for sourced cells: the
loader resolves them from the stored JSON-stat flat index in the extract
recorded by the manifest, applying `scale` and `month_divisor`, and raises
`MissingCellError` on an absent cell. The flat index is computed from the
extract dimension order and sizes.

Closed unit vocabulary: `t`, `t/year`, `t/month`, `t/t`, `TJ`, `TJ/year`,
`TJ/month`, `TJ/t`, `days`, `share`, `dimensionless`. No currency or price unit
and no monetary field exists in the schema or data.

`scenario_labels` registers every label with its unit, rationale, and
`adjusts_sourced_quantity` flag. `scenarios` maps each named scenario to
scenario-label selections: `low`, `base`, `high`, or a fixed numeric factor
inside the label's range (used by energy-cut scenarios). `baseline` maps every
registered label to `base`.

## Grades, activities and parameters

Grades are the seven complete Eurostat product codes plus a scenario-only
printed-products product:

| Grade id | Meaning | Sourced flows |
|---|---|---|
| `PL` | Wood pulp | `production`, `imports`, `exports` from `FOR_PP` `PRD`/`IMP`/`EXP` |
| `PLO` | Other pulp | same |
| `RCP` | Recovered paper | same |
| `PP_GR` | Graphic papers | same |
| `PP_HS` | Household and sanitary paper | same |
| `PP_PK` | Packaging paper and board | same |
| `PP_O` | Other paper and board | same |
| `printed_products` | Printed products | scenario-only (`flows: null`); output/demand from `printing_baseline_output` |

All sourced grade flows use filters
`freq=A, unit=THS_T, prod_wd=<code>, stk_flow=<PRD|IMP|EXP>, geo=AT, time=2025`
with `scale=1000` (thousand tonnes to tonnes) and `month_divisor=1`, giving
`t/year`. `IMP_XEU` and `EXP_XEU` are not inventory rows.

Activities are ordered as follows; `output_per_activity_unit` is `1 t/t` for
all activities (one activity unit equals one tonne of product output):

| Activity | Output product | Primary | Notes |
|---|---|---|---|
| `pulp_wood` | `PL` | yes | no inputs or loss |
| `pulp_other` | `PLO` | yes | no inputs or loss |
| `recover_paper` | `RCP` | yes | no inputs or loss |
| `paper_graphic` | `PP_GR` | no | fibre recipe plus loss |
| `paper_household` | `PP_HS` | no | fibre recipe plus loss |
| `paper_packaging` | `PP_PK` | no | fibre recipe plus loss |
| `paper_other` | `PP_O` | no | fibre recipe plus loss |
| `printing` | `printed_products` | no | consumes `PP_GR` with spoilage |

Parameters in `data/inventory.json`:

- `inventory_coverage_days`: per sourced grade, `low/base/high = 30/45/60`
  days of domestic monthly use, label `inventory_coverage`.
- `imports_arriving_share`: per sourced grade, `0.8/1.0/1.2` share of monthly
  average imports arriving in the month, label `import_availability`.
- `export_commitment_share`: per sourced grade, `0.7/1.0/1.0` share of monthly
  average exports committed in the month, label `export_commitment`.
- `delivery_commitments_share`: per sourced grade, `0.6/0.8/1.0` share of
  domestic monthly use already committed, label `delivery_commitments`.
- `loss_waste_share`: per papermaking activity, `0.02/base/0.08` share of
  output lost (base 4% graphic, 3% household, 5% packaging, 4% other), label
  `conversion_loss`.
- `recipe_shares`: per papermaking activity, input shares of `PL`, `PLO`,
  `RCP` with `low <= base <= high` per row and base shares summing to one;
  label `fibre_recipe`.
- `printing_paper_input`: `1.02/1.05/1.10 t/t` tonnes of `PP_GR` per tonne of
  printed products, label `printing_input`.
- `printing_baseline_output`: `15000/20000/25000 t/month` printed-products
  output and final demand, label `printing_output`.
- `energy_allocation_shares`: per activity, base shares summing to one;
  label `energy_allocation`.
- `energy_total`: sourced `FC_IND_PPP_E / TOTAL` cell, `TJ/year`, filters
  `freq=A, nrg_bal=FC_IND_PPP_E, siec=TOTAL, unit=TJ, geo=AT, time=2025`,
  `scale=1`, `month_divisor=1`.
- `capacity`: per activity, `t/month`, base at least current monthly output,
  label `capacity`.
- `energy_available_share`: `0.8/1.0/1.2` with baseline `1.0`, label
  `energy_availability`.
- `substitution`: entries `graphic_rcp_to_pl` (paper_graphic, `RCP` to `PL`,
  `0/0/0.10`) and `packaging_rcp_to_pl` (paper_packaging, `RCP` to `PL`,
  `0/0/0.08`), label `substitution`, each bounded by recipe availability and
  carrying `derived_from` references to its recipe rows.

## Units and conversions

- `THS_T` values convert to tonnes by factor `1000`.
- `TJ` values remain `TJ` by factor `1`.
- Annual flows/energy become uniform monthly flows by divisor `12`
  (`year -> month`).
- A calendar month for stock and coverage is 30 days:
  `inventory_drawdown = coverage_days * domestic_use_month / 30`.
- Every other physical unit is one of the closed vocabulary above. No
  conversion from euro or any other currency to physical quantity exists in
  the data, loader or tests, and no monetary quantity is accepted.

## Balance equations

Let `P_g, I_g, E_g` be sourced annual tonnes by grade, `D_g = P_g + I_g - E_g`,
and `D_g_month = D_g / 12`. Monthly quantities are `t/month`; energy is
`TJ/month`; intensities are `TJ/t`; coverage is `days`; shares are
dimensionless.

1. **Sourced annual grade balance.** For each sourced grade,
   `P_g + I_g - E_g = D_g >= 0`. For `F` in `{P, I, E}`,
   `sum_{g in {PP_GR,PP_HS,PP_PK,PP_O}} F_g = F_PP` within relative tolerance
   `1e-6`, using the stored `FOR_PP` cells multiplied by `1000`.

2. **Sourced energy balance.** The sum of leaf SIEC fuel cells (excluding
   aggregate codes `TOTAL`, `C0000X0350-0370`, `P1000`, `O4000XBIO`, `RA000`,
   `W6100_6220`, `BIOE`, `FE`) equals `TOTAL` within `0.01 TJ`. The sourced
   `energy_total` row resolves through its exact manifest filters to the same
   `TOTAL` cell. All energy rows use `TJ/year`.

3. **Activity mass conservation.** For primary activities, `M[output, a] = 1`
   and all other column entries and loss are zero. For papermaking activities,
   after any substitution the fibre shares still sum to one, loss is
   `waste_share_a`, and input coefficients are
   `recipe_share_g * (1 + waste_share_a) / output_per_unit`; the output
   coefficient is `+1`. Thus `sum_g M[g, a] + loss_a = 0` in `t/t` within
   `1e-9`. For printing, `M[PP_GR, printing] = -printing_paper_input`,
   `M[printed_products, printing] = +1`, and `loss = printing_paper_input - 1`,
   so the column sum plus loss is zero within `1e-9`.

4. **Monthly supply-use balance.** Under baseline activities
   `x_a` equal to sourced `P_a/12` for pulp and paper activities and to
   `printing_baseline_output` for printing, for each sourced grade:
   `P_g/12 + imports_arriving_g + inventory_drawdown_g - exports_month_g -
   delivery_commitments_g - intermediate_use_g - final_demand_g >= -tol`, where
   `imports_arriving_g = imports_arriving_share_g * I_g/12`,
   `inventory_drawdown_g = coverage_days_g * D_g_month / 30`,
   `exports_month_g = export_commitment_share_g * E_g/12`,
   `delivery_commitments_g = delivery_commitments_share_g * D_g_month`,
   `intermediate_use_g = sum_a (-min(M[g,a], 0)) * x_a`, and
   `final_demand_g = f_g`. For `printed_products`,
   `production = printing_baseline_output`, other supply terms are zero, and
   `final_demand = printing_baseline_output`, giving zero residual. All
   scenarios are checked for a nonnegative residual within tolerance `1e-6`.

5. **Energy allocation closure.** Activity energy intensities are derived as
   `intensity_a = share_a * (energy_total / 12) / baseline_output_month_a`
   (`TJ/t`, with `baseline_output_month_a` from sourced production divided by
   twelve or from `printing_baseline_output` at printing). Shares sum to one
   within `1e-9`, and at every scenario
   `sum_a intensity_a * baseline_output_month_a = energy_total / 12` within
   relative tolerance `1e-9`. The energy limit is
   `b[energy_tj] = energy_available_share * energy_total / 12`.

6. **Substitution conservation.** Applying any substitution entry moves
   `share_of_fibre` from `from_input` to `to_input`. The adjusted recipe still
   sums to one within `1e-9`, every share stays in `[0, 1]`, and the affected
   activity column sum of `M` is unchanged.

The loader's `check_balances` returns rows with fields `id`, `description`,
`lhs`, `rhs`, `residual`, `tolerance` and `passed` for equations 1–6 plus
bounds, shape, dtype, finiteness, resource-name, capacity-identity and
output-coefficient invariants.

## Scenarios

All names are required by the schema. Labels not listed for a scenario retain
their `base` value.

| Scenario | Selection |
|---|---|
| `baseline` | Every registered label selects `base` |
| `inventory_low` | `inventory_coverage = low` |
| `inventory_high` | `inventory_coverage = high` |
| `imports_low` | `import_availability = low` |
| `imports_high` | `import_availability = high` |
| `delivery_high` | `delivery_commitments = high` |
| `capacity_low` | `capacity = low` |
| `energy_cut_5` | `energy_availability = 0.95` (fixed factor inside `0.8..1.2`) |
| `energy_cut_10` | `energy_availability = 0.9` |
| `energy_cut_20` | `energy_availability = 0.8` |
| `substitution_high` | `substitution = high` |

Fixed numeric factors are permitted only inside the label's registered range;
`select_scenario` raises `ValueError` for an unknown scenario, an unknown
selection token, or an out-of-range fixed factor.

## Loader API (`inventory.py`)

Module constants: `INVENTORY_PATH`, `MANIFEST_PATH`, `SCENARIO_NAMES`. Public
names (`__all__`): `MissingCellError`, `PhysicalSystem`, `load_inventory`,
`scenario_names`, `select_scenario`, `build_system`, `check_balances`, plus the
three path/name constants above. The loader imports only standard-library
modules and NumPy; it performs no network access and has no currency handling.

- `load_inventory(path=None) -> dict`: verifies each stored extract's SHA-256
  against `data/manifest.json`, parses the extract and inventory, validates the
  inventory structurally against `schema/inventory.schema.json`, validates
  provenance, scenario labels, ranges, recipe/energy base sums, substitution
  bounds and scenario selections, and returns a dict-compatible inventory
  mapping equal to the raw JSON. A path to a copied `data/inventory.json` uses
  a sibling `manifest.json` when present, and the validated manifest context
  (manifest entries, resolved extract paths and parsed extracts) is bound to
  the returned mapping as a private attribute. `select_scenario`,
  `build_system`, `check_balances` and internal validation reuse that bound
  context, so a custom data directory continues to resolve its own manifest
  metadata and extracts after loading, including after `copy.deepcopy`. Plain
  dictionaries without a bound context fall back to the repository
  `MANIFEST_PATH`.
- `scenario_names(inventory) -> list[str]`: ordered scenario names, including
  `"baseline"` first.
- `select_scenario(inventory, name="baseline") -> dict`: resolves every
  quantity for the named scenario. Keys are row paths such as
  `grades.PL.flows.production`, `activities.printing.output_per_activity_unit`,
  `parameters.inventory_coverage_days.PL`,
  `parameters.recipe_shares.paper_graphic.RCP`,
  `parameters.substitution.graphic_rcp_to_pl.share_of_fibre`, derived
  `energy_intensity.<activity>`, and for every sourced grade the derived
  monthly entries `monthly.<grade>.production`, `monthly.<grade>.imports`,
  `monthly.<grade>.exports`, `monthly.<grade>.domestic_use`,
  `monthly.<grade>.inventory_drawdown`,
  `monthly.<grade>.imports_arriving`, `monthly.<grade>.exports_committed`,
  `monthly.<grade>.delivery_commitments` and
  `monthly.<grade>.usable_supply`. Each value is
  `{"value": float, "unit": str, "provenance": dict}`. Source provenance
  records extract, dataset, filters, source unit/scale/divisor, citation, URL,
  fetch date and SHA-256; scenario provenance records label, selection, range
  and rationale; derived intensity provenance records type `derived`, label
  `energy_allocation` and derived-from paths; each derived monthly entry
  records type `derived`, unit `t/month`, a rationale and `derived_from`
  naming the exact resolved keys it uses.
- `build_system(inventory, scenario="baseline") -> PhysicalSystem`: returns a
  dataclass with fields in this order:
  - `scenario: str`, `period: str` (`"month"`),
  - `products: tuple[str, ...]` in grade order `(PL, PLO, RCP, PP_GR, PP_HS,
    PP_PK, PP_O, printed_products)`,
  - `activities: tuple[str, ...]` in activity order,
  - `resources: tuple[str, ...]` equal to `("energy_tj",)` followed by
    `capacity:<activity>` for the eight activities,
  - `M: numpy.ndarray` shape `(8, 8)`, `float64`, net physical output in
    `t output / t activity`; positive entries are outputs, negative entries
    are intermediate inputs, so `M @ x` is net product output in `t/month` for
    activity levels `x` in `t/month`,
  - `u: numpy.ndarray` shape `(8,)`, `float64`, usable supply within one month
    in `t/month`: `imports_arriving + inventory_drawdown - exports_month -
    delivery_commitments`; for `printed_products` this is `0.0`,
  - `R: numpy.ndarray` shape `(9, 8)`, `float64`; row 0 is energy requirement
    in `TJ/t` per activity, and rows 1–8 are the capacity identity (1 in the
    matching activity column, 0 elsewhere),
  - `b: numpy.ndarray` shape `(9,)`, `float64`; `b[0]` is monthly energy limit
    in `TJ/month` and `b[1+i]` is capacity for activity `i` in `t/month`,
  - `f: numpy.ndarray` shape `(8,)`, `float64`, baseline monthly demand basket
    in `t/month`: `0` for `PL`, `PLO`, `RCP`; `D_g/12` for `PP_HS`, `PP_PK`,
    `PP_O`; `D_PP_GR/12 - printing_paper_input * printing_baseline_output` for
    `PP_GR`; and `printing_baseline_output` for `printed_products`.
- `check_balances(inventory=None, scenario="baseline") -> list[dict]`: executes
  equations 1–6 and shape/unit invariants and returns the balance rows, using
  the inventory's bound manifest context when present. With `inventory=None` it
  loads the default inventory. Grade domestic-use nonnegativity is reported as
  `grade_domestic_nonnegative.<grade>` with `lhs = P + I - E`, `rhs = 0` and
  inequality semantics (passing when `lhs >= -tolerance`); no self-cancelling
  grade equality row is emitted. Printed products are reported through two
  distinct-operand interface rows: `printed_interface.final_demand` compares
  `system.f[printed_products]` with the scenario
  `printing_baseline_output` parameter, and
  `printed_interface.usable_supply` compares
  `system.u[printed_products]` with zero.
- `MissingCellError`: raised when a requested JSON-stat cell is absent from a
  stored extract.

The capacity linear programme can consume the returned system as
`max_{x >= 0, lambda >= 0} lambda` subject to `M x + u >= lambda f` and
`R x <= b`.

## Physical interface and data-path map

Every requested outcome quantity resolves either directly from a stored
`data/inventory.json` row (sourced, or a registered scenario range) or from a
derived key emitted by `select_scenario`. The table maps each quantity to its
inventory path or `select_scenario` key, unit, provenance, and the `M, u, R,
b, f` arrays it feeds.

| Outcome quantity | `data/inventory.json` path | `select_scenario` key | Unit | Provenance |
|---|---|---|---|---|
| Supply by grade: production, imports, exports | `grades.<g>.flows.{production,imports,exports}` for the seven sourced grades | `grades.<g>.flows.{production,imports,exports}` | `t/year` | `source` (`FOR_PP`, `THS_T -> t`, SHA-256 in manifest) |
| Monthly grade production, imports, exports | derived from the sourced flow rows | `monthly.<g>.production`, `monthly.<g>.imports`, `monthly.<g>.exports` | `t/month` | `derived`, `derived_from` the matched sourced flow key |
| Domestic monthly use | derived from sourced `P, I, E` | `monthly.<g>.domestic_use` = `(P + I - E) / 12` | `t/month` | `derived`, `derived_from` the three sourced flow keys |
| Inventories (days of cover) | `parameters.inventory_coverage_days.<g>` | `parameters.inventory_coverage_days.<g>`; derived `monthly.<g>.inventory_drawdown` = `coverage_days * domestic_use / 30` | `days`; `t/month` | `scenario` label `inventory_coverage`; `derived` from coverage key and `monthly.<g>.domestic_use` |
| Imports arriving within a month | `parameters.imports_arriving_share.<g>` | `parameters.imports_arriving_share.<g>`; derived `monthly.<g>.imports_arriving` = `share * imports / 12` | `share`; `t/month` | `scenario` label `import_availability`; `derived` from share and sourced imports keys |
| Exports committed | `parameters.export_commitment_share.<g>` | `parameters.export_commitment_share.<g>`; derived `monthly.<g>.exports_committed` = `share * exports / 12` | `share`; `t/month` | `scenario` label `export_commitment`; `derived` from share and sourced exports keys |
| Delivery commitments | `parameters.delivery_commitments_share.<g>` | `parameters.delivery_commitments_share.<g>`; derived `monthly.<g>.delivery_commitments` = `share * domestic_use` | `share`; `t/month` | `scenario` label `delivery_commitments`; `derived` from share and `monthly.<g>.domestic_use` |
| Usable supply components | derived from the monthly components | `monthly.<g>.imports_arriving`, `monthly.<g>.inventory_drawdown`, `monthly.<g>.exports_committed`, `monthly.<g>.delivery_commitments` | `t/month` | `derived`, each naming its resolved inputs |
| Usable supply by grade | derived | `monthly.<g>.usable_supply` = `imports_arriving + inventory_drawdown - exports_committed - delivery_commitments`; equals `u[g]` | `t/month` | `derived`, `derived_from` the four monthly component keys |
| Printing output / final demand | `parameters.printing_baseline_output` | `parameters.printing_baseline_output`; equals `f[printed_products]` | `t/month` | `scenario` label `printing_output` |
| Energy per tonne | `parameters.energy_allocation_shares.<activity>`, `parameters.energy_total` | `energy_intensity.<activity>` = `share * (energy_total / 12) / baseline_output_month` | `TJ/t` | `derived` from shared energy and monthly output keys |
| Energy total and limit | `parameters.energy_total`, `parameters.energy_available_share` | `parameters.energy_total`, `parameters.energy_available_share`; `b[energy_tj]` = `share * energy_total / 12` | `TJ/year`, `share`; `TJ/month` | `source` (`NRG_BAL_C`, `TJ`) and `scenario` label `energy_availability` |
| Capacity | `parameters.capacity.<activity>` | `parameters.capacity.<activity>`; `b[capacity:<activity>]` | `t/month` | `scenario` label `capacity` |
| Substitution possibilities | `parameters.substitution.<id>.share_of_fibre` plus `parameters.recipe_shares.<activity>.<fibre>` | `parameters.substitution.<id>.share_of_fibre`, `parameters.recipe_shares.<activity>.<fibre>` | `share` | `scenario` label `substitution` / `fibre_recipe`; recipe-shift rules in equation 6 |

`M`, `u`, `R`, `b` and `f` shapes and units (all `float64`):

- `M` shape `(8 products, 8 activities)`, `t output / t activity`; sourced
  grade supply feeds `u` and `f`, while recipes, printing input and
  substitution feed `M`.
- `u` shape `(8,)`, `t/month`; for each sourced grade
  `u[i] = monthly.<grade>.usable_supply` and for `printed_products`
  `u[i] = 0`.
- `R` shape `(9 resources, 8 activities)`; row `0` is `energy_intensity`
  (`TJ/t`), rows `1..8` are the capacity identity.
- `b` shape `(9,)`; `b[0]` is the monthly energy limit (`TJ/month`) and
  `b[1+i]` is capacity (`t/month`).
- `f` shape `(8,)`, `t/month`; zero for `PL`, `PLO`, `RCP`;
  `monthly.<g>.domestic_use` for `PP_HS`, `PP_PK`, `PP_O`;
  `monthly.PP_GR.domestic_use - printing_paper_input * printing_baseline_output`
  for `PP_GR`; and `printing_baseline_output` for `printed_products`.

The capacity linear programme is
`max_{x >= 0, lambda >= 0} lambda` subject to `M x + u >= lambda f`,
`R x <= b`, and `x >= 0`, where `x` is activity level in `t/month` and
`lambda` is the largest fraction of the baseline demand basket `f` that
activity levels can cover within the monthly energy and capacity limits.

## Limitations and interpretation

- **Annual proxy.** Both stored extracts are annual 2025 observations. One
  calendar month uses `annual / 12` as a uniform-flow proxy, not observed
  monthly seasonality. Intra-month quantities (inventory coverage, arriving
  imports, committed exports/deliveries, capacity, recipes, assignment shares,
  substitution and printing output) are explicitly labelled scenario ranges
  rather than observations.
- **Provisional and suppressed data.** `FOR_PP` statuses are provisional, and
  eleven leaf production cells listed above are absent; only complete parent
  and selected grade codes are used, and requesting an absent cell raises
  `MissingCellError`. `NRG_BAL_C` has nine absent leaf fuel cells treated as
  zero in the energy leaf check. The energy split across activities is not
  observed in the extract and is a labelled scenario share.
- **Uniform monthly flow proxy.** Every monthly grade production, import,
  export, domestic-use, arriving-import, drawdown, committed-export and
  delivery quantity divides an annual flow by twelve; no within-year
  seasonality or monthly storage dynamics are modelled.
- **Derived interface is linear in the scenario inputs.** Substitution of
  labelled scenario parameters is bounded by recipe availability and does not
  represent lags, contracts or price responses.
- **No euro-to-tonne conversion.** The extracts carry physical units only
  (`THS_T`, `TJ`). No table, field, unit or loader branch converts euros,
  currency, prices or expenditure into tonnes or energy; monetary inputs are
  outside this inventory entirely.
- **Scope.** Coverage is Austria 2025 paper, pulp and printing only. Labour,
  capital, transport and firm-level supplier identity are not represented.

## Checks

Execute from the repository root with the dev-shell Python:

```bash
nix develop -i -k HOME -c python experiments/austria_stress/physical/inventory/tests/test_inventory.py
nix develop -i -k HOME -c python experiments/austria_stress/physical/inventory/tests/test_balances.py
nix develop -i -k HOME -c python experiments/austria_stress/physical/inventory/tests/test_monthly_interface_contract.py
nix develop -i -k HOME -c python experiments/austria_stress/physical/inventory/inventory.py --scenario baseline --check
```

The test scripts are standalone `python` scripts using assertions and no test
framework. They read only the stored extracts and local JSON files and never use
the network.
