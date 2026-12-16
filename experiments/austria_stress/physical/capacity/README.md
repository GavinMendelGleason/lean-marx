# Paper and printing capacity scenarios

Offline scenario calculations on the monthly physical inventory in
`experiments/austria_stress/physical/inventory/`. Every number here is a
scenario result conditional on the labelled inventory ranges and cuts; it is
not an empirical claim about Austria.

## Linear programme

For an inventory `PhysicalSystem` with net-output matrix `M`, usable supply
`u`, resource matrix `R`, resource limits `b` and baseline demand basket `f`,
the solver computes the largest attainable fulfilment fraction `lambda`:

```text
max lambda   subject to   M x + u >= lambda f,   R x <= b,   x >= 0,   lambda >= 0.
```

`capacity.py` passes the problem to `scipy.optimize.linprog(method="highs")`
with decision variables `[x, lambda]`. The resource rows are `energy_tj` and
`capacity:<activity>` from the inventory; product rows are the eight products
(seven grades plus `printed_products`). A non-optimal solver exit raises
`SolverError` rather than reporting a fulfilment value.

## Scenarios

All systems are built read-only from the A5 inventory (`load_inventory`,
`build_system`, `select_scenario`) with copied NumPy arrays; the inventory
files and objects are never modified.

- **Registered inventory scenarios:** `baseline`, `inventory_low`,
  `inventory_high`, `imports_low`, `imports_high`, `delivery_high`,
  `energy_cut_5`, `energy_cut_10`, `energy_cut_20` and `substitution_high`,
  each built through the inventory's own scenario definitions. The three
  energy-cut scenarios reduce the monthly energy limit to `0.95`, `0.90` and
  `0.80` of the baseline limit; inventory and import variations use the
  registered coverage and arriving-import ranges.
- **Paper-supply cuts:** `paper_cut_5`, `paper_cut_10` and `paper_cut_20`
  start from the baseline system and replace usable supply for the four paper
  grades `PP_GR`, `PP_HS`, `PP_PK` and `PP_O`. For each grade `g` the gross
  supply before commitments is
  `gross_g = monthly.<g>.imports_arriving + monthly.<g>.inventory_drawdown`
  and commitments are
  `monthly.<g>.exports_committed + monthly.<g>.delivery_commitments`. The
  cut sets

  ```text
  u_cut[g] = (1 - c) * gross_g - commitments_g = u[g] - c * gross_g,
  ```

  keeping commitments fixed, so every cut strictly lowers supply for each
  paper grade with positive gross supply. Fibre grades, printed products,
  `M`, `R`, `b` and `f` are unchanged. Signed `u` is not scaled directly,
  because some paper grades have negative net usable supply and scaling a
  negative number by `(1 - c)` would loosen the constraint.

Scenario identifiers for the paper-supply cuts are separate from the registered
A5 scenarios and are labelled as cut curves, not as observations.

## Shadow prices and finite differences

For each resource row the report gives the LP shadow price `s_r` from the
inequality marginals, converted to a maximisation sensitivity as
`s_r = -marginal_r`, together with two one-sided finite differences of optimal
`lambda` with respect to the limit `b_r`:

```text
fd_plus  = (lambda(b + h e_r) - lambda(b)) / h,
fd_minus = (lambda(b) - lambda(b - h e_r)) / h,
h = 1e-5 * max(1, abs(b_r)).
```

Both sides are always present. With
`scale = max(1, abs(fd_plus), abs(fd_minus))`, a row is flagged `kink` when
the two slopes differ by more than `1e-4 * scale`; at a kink the dual can lie
anywhere in the subdifferential bracket, and `matches_bracket` records whether
the LP dual lies within the interval spanned by the two one-sided slopes
expanded on both sides by `1e-4 * scale`. Away from a kink the dual agrees with
both sides within `1e-4 * scale`.

## Smallest relaxation restoring full fulfilment

For each scenario whose `lambda` is below `1` within tolerance `1e-9`, the
solver finds the smallest additive relaxation restoring `lambda = 1` for each
row separately:

- each resource row `r`: minimise `delta_r >= 0` subject to
  `M x + u >= f`, `R x <= b + delta_r e_r`, `x >= 0`;
- each product supply row `g`: minimise `delta_g >= 0` subject to
  `M x + u + delta_g e_g >= f`, `R x <= b`, `x >= 0`.

The per-row table reports additive `delta`, base value and relative increase
`delta / abs(base)` for nonzero bases. A zero base with zero delta has relative
increase zero; a zero base with positive delta is marked as having no finite
relative increase and is excluded from the minimum comparison. The selected
smallest row is the feasible row with the smallest relative increase,
tie-broken by absolute delta and then row name. The product rows include the
paper-grade supplies, so negative supply deficits produced by paper cuts are
reported alongside energy and capacity relaxations. Scenarios already at full
fulfilment report `already_full: true` and zero relaxation.

## Robust choke points

A resource is a **robust choke point** only when reducing its limit by
`RESOURCE_LOSS_FRACTION = 0.05` strictly lowers `lambda` (by more than `1e-9`)
in every scenario variant: all eleven registered inventory scenarios
(including `baseline`) and all three paper-supply cuts. The report contains
every per-variant base and lost `lambda`, the reduction, and the boolean
classification. Product supply rows are not classified as resources.

## Outputs and CLI

Run from the repository root:

```bash
nix develop -i -k HOME -c python experiments/austria_stress/physical/capacity/capacity.py --output-dir experiments/austria_stress/physical/capacity/results
```

The CLI writes deterministic files with no timestamps:

- `results/capacity_report.json`: `scope: "scenario-only"` metadata including
  the inventory path, SHA-256 and scenario list, solver method, per-scenario
  `lambda`, activity levels `x`, duals, cut-curve rows, smallest relaxations
  with per-row tables, shadow-price rows and robust-choke-point table.
- `results/fulfilment_curves.csv`: columns
  `family,cut_fraction,scenario,lambda` for families `energy` and `paper`
  (cut fractions `0.05`, `0.1`, `0.2`) and `variant` rows for the remaining
  scenarios with a blank cut fraction.
- `results/shadow_prices.csv`: columns
  `scenario,resource,lambda,dual,fd_plus,fd_minus,kink,matches_bracket` for
  every scenario and every resource row.

## Checks

```bash
nix develop -i -k HOME -c python experiments/austria_stress/physical/capacity/tests/test_capacity_lp.py
nix develop -i -k HOME -c python experiments/austria_stress/physical/capacity/tests/test_capacity_report.py
```

The test scripts are standalone Python assertions without a test framework.
`test_capacity_lp.py` covers hand-solvable LPs, the two-activity kink with
slopes `0.5` and `1`, relaxation including a negative supply base, zero-base
handling and robust choke-point classification. `test_capacity_report.py`
loads the stored inventory, rebuilds every scenario and cut, regenerates all
three output files and compares them with the committed artifacts. Nothing in
the module or tests uses the network or an LLM.
