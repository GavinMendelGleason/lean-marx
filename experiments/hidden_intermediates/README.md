# Splitting-cost experiment on projected price sets

`driver.py` builds binary splitting-tree economies, eliminates intermediate
prices with exact rational Fourier–Motzkin elimination, and reports the
irredundant upper facets of the projected price set together with exact
primal/dual certificates and the minimum sufficient observation order `k`.
The scripts under `tests/` exercise the driver.

## Prerequisites

The repository dev shell in `flake.nix` provides a Python 3 interpreter with
NumPy and SciPy alongside the Lean toolchain. The driver itself uses only the
Python standard library (`fractions.Fraction` for exact arithmetic); no Lean
build or SciPy is needed for this experiment.

Run the driver and its tests through the dev-shell Python. Passing `-i -k HOME`
to `nix develop` isolates the invocation from the calling environment so that
`python` resolves to the Nix-store interpreter rather than a host interpreter.
From the repository root:

```bash
nix develop -i -k HOME -c python experiments/hidden_intermediates/driver.py --check
```

Without `--check` the driver still evaluates every case and writes any failure
report, but exits 0; with `--check` it exits 1 when any case fails.

## Model

Each economy has `n` final goods (indices `0..n-1`) and `n-1` intermediate
goods (indices `n..2n-2`), so `2n-1` goods in total. Internal tree nodes are
numbered in preorder starting at `n` (root first). The splitting cost is a
rational `c`, and the root labour cost is fixed at `1`. The admissible price
polyhedron is written as `A p <= d` over all goods:

- root production: `p_root <= 1`;
- leaf techniques: `p_i <= 1` for each final good `i`;
- split at each internal node `v` with children `a, b`:
  `p_a + p_b - p_v <= c`;
- cyclic variants add, for every internal node, the reciprocal split
  `p_v - p_a - p_b <= c`;
- nonnegativity: `-p_g <= 0` for every good `g`.

The projected price set is obtained by eliminating the intermediate price
coordinates `n..2n-2`; final-good coordinate lower bounds are kept separate
from upper facets.

The generated grid has `n = 2..8`, `c in {0, 1/4, 1/2, 1}` and four shapes, for
112 cases. Shapes:

- **balanced** — recursively splits a contiguous range into halves of sizes
  `n//2` and `n - n//2`; depth `ceil(log2 n)`.
- **caterpillar** — each internal node splits off its lowest-index remaining
  leaf and recurses on the rest; depth `n-1`.
- **cyclic-balanced** and **cyclic-caterpillar** — the same trees with the
  reciprocal split inequalities added.

Case ids have the form `shape-n{n}-c{token}`, where the cost token is `0`,
`1-4`, `1-2` or `1` (for example `balanced-n2-c0`).

## Exact projection and certificates

Intermediate coordinates are eliminated with exact rational Fourier–Motzkin
elimination using `Fraction`. Every projected row carries the nonnegative
multipliers expressing it as a combination of the original serialized
constraints, and duplicate primitive directions keep the smallest right-hand
side. A projected row is reported as an upper facet when its final-coordinate
normal has nonnegative entries and at least one positive entry and it admits
the tight-point rank certificate below; rows that do not are dropped. The
normal is canonicalized to a primitive integer vector with rational bound `b`.
Reported upper facets satisfy `w^T q <= b` with `w >= 0`, `w != 0`, and are
sorted by `(normal, bound)`.

Each reported upper facet carries two exact certificates, checked directly with
`Fraction` and never by solver status:

- **Validity dual multipliers** — nonnegative rational multipliers aligned with
  the serialized constraints `A p <= d` such that
  `sum_j lambda_j A_j = (w on final coordinates, 0 on intermediates)` and
  `sum_j lambda_j d_j = b`.
- **Tight-point rank certificate** — `n` rational feasible points in all goods
  coordinates (final and intermediate) whose final projections satisfy
  `w^T q = b` and whose `n-1` difference vectors span dimension `n-1`.

The minimum sufficient observation order `k` is the maximum support size of the
reported upper facet normals (number of positive entries). Coordinate lower
bounds are excluded from the facet normals and from the support count. For
every zero-cost case (`c = 0`, all shapes and `n`), the expected upper facet set
is exactly the single capped-cube inequality `(1,...,1)^T q <= 1`, giving
`k = n`.

For each case the driver records named failed checks:
`facet_canonical`, `facet_validity`, `facet_tight_feasible`,
`facet_irredundancy`, `zero_cost_capped_cube` and `min_order_relation`.

## Options, reports and exit codes

```text
--check                          exit 1 when any case fails
--json PATH                      write the machine-readable JSON report
--report PATH                    write the human-readable report
--failure-report PATH            failure report path (default: hidden_intermediates_failure.json in the working directory)
--inject-wrong-facet {none,validity,irredundancy}
```

The default run writes the human report to stdout; `--report PATH` writes the
same deterministic report text to the file. The human report contains the
status, case and facet counts, capped-cube counts, injection setting, the table
with header `shape | n | depth | c | k` (one row per `(shape, n, c)`, 112 rows),
and on failure the smallest failing case id, its failed checks and the failure
report path.

`--json PATH` writes deterministic JSON (sorted keys, two-space indent, trailing
newline) with:

- `schema_version` (`1`), `status` (`"pass"` or `"fail"`), `counts`
  (`cases_total`, `cases_passed`, `cases_failed`, `facets_total`,
  `capped_cube_cases`, `capped_cube_passed`), `parameters` (`n_values`,
  `c_values`, `shapes`, `root_labour_cost`), `summary_table`, `injection`,
  `seed` (`null`) and `seed_note`
  (`"deterministic enumeration; no random sampling"`);
- `cases` — one entry per case with `case_id`, `shape`, `n`, `depth`, `c`,
  `cyclic`, `economy` (`goods`, `final_indices`, `intermediate_indices`,
  `constraints`), `upper_facets` (each with `normal`, `bound`, `validity` and
  `tight_points`), `coordinate_lower_bounds`, `min_sufficient_order`,
  `failed_checks` and `passed`;
- `summary_table` — one row per `(shape, n, c)` with `shape`, `n`, `depth`,
  `c` and `min_sufficient_order`;
- `smallest_failing_case` (`null` on a clean run, otherwise the serialized
  smallest failing case), `failure_report_path` (`null` on a clean run, else
  the `--failure-report` path), and `determinism` (`canonical_order`,
  `shape_order`, `c_order`, `random_sampling`, `timestamp_free`).

Rational values are serialized as exact fraction strings and facet normals as
integer lists. In `economy.constraints`, the order is root production, leaf
techniques, split constraints in increasing node order, reciprocal split
constraints in increasing node order (cyclic variants only), then
nonnegativity for every good; `validity.multipliers` is aligned with that list.

A failure report is written only when at least one case fails, to
`--failure-report PATH` or `hidden_intermediates_failure.json` in the working
directory. Every case is evaluated before selection; the smallest failing case
is the first failing case in canonical order. The failure report contains
`schema_version`, `status` (`"fail"`), `injection`, `failed_case_count`,
`failed_case_ids` (all failed cases in canonical order), `failed_checks` of the
smallest failing case, and `smallest_failing_case` (the same serialized case as
the JSON report's `smallest_failing_case`), including that case's economy,
facets, certificates and failed checks.

`--inject-wrong-facet` deterministically corrupts the first upper facet of the
first canonical case `balanced-n2-c0`:

- `validity` adds `1` to the facet bound, so exact validity fails (and for the
  zero-cost case tightness and capped-cube checks also fail);
- `irredundancy` replaces the facet's tight points with `n` copies of its first
  tight point, so the affine-rank check fails while validity can still hold;
- `none` makes no change.

Enumeration is deterministic: ascending `n`, then shape order `balanced`,
`caterpillar`, `cyclic-balanced`, `cyclic-caterpillar`, then ascending `c`
(`0`, `1/4`, `1/2`, `1`). Upper facets are sorted by `(normal, bound)`, cases
and summary rows follow the canonical order, and no random sampling, timestamps
or clock values are used.

Exit codes: `0` when the run completes and `--check` sees no failed case (or
without `--check`); `1` when `--check` sees any failed case; `2` for invalid CLI
usage or output-path validation errors (invalid choice/unknown option, missing
or unwritable parent directory, unwritable file, or a directory given as an
output path). Output paths are validated before evaluation, so a validation
error exits 2 without evaluating or writing any file.

## Tests

Each test invokes the driver with the Python running the test, so run them
through the dev shell:

```bash
nix develop -i -k HOME -c python experiments/hidden_intermediates/tests/test_contract_zero_cost.py
nix develop -i -k HOME -c python experiments/hidden_intermediates/tests/test_contract_exact_certificates.py
nix develop -i -k HOME -c python experiments/hidden_intermediates/tests/test_contract_wrong_facet_validity.py
nix develop -i -k HOME -c python experiments/hidden_intermediates/tests/test_contract_wrong_facet_irredundancy.py
nix develop -i -k HOME -c python experiments/hidden_intermediates/tests/test_contract_report_table.py
```

The tests use only the standard library and temporary directories. They check
zero-cost capped-cube reproduction, independent exact verification of every
facet certificate over all 112 cases, both injected failures with smallest-case
selection, and agreement of the human and JSON tables with each case's facet
support sizes.
