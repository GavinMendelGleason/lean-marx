# Sparse-demand LP experiment

`driver.py` solves primal and dual linear programmes for Economy II and checks
the returned certificates directly against the problem data. The scripts under
`tests/` exercise the driver and the repository dev shell.

## Prerequisites

The repository dev shell in `flake.nix` provides a Python 3 interpreter with
NumPy and SciPy alongside the existing Lean toolchain (`elan`, `git`, `cacert`,
`curl`, `gmp`, `zlib`) and shell hook.

Run the driver and its tests through the dev-shell Python. Passing `-i -k HOME`
to `nix develop` isolates the invocation from the calling environment so that
`python` resolves to the Nix-store interpreter rather than a host interpreter.
From the repository root:

```bash
nix develop -i -k HOME -c python experiments/sparse_demand/driver.py --check
```

Without `--check` the driver still evaluates every case and writes any failure
report, but exits 0; with `--check` it exits 1 when any case fails.

## What the driver checks

Economy II has net-production matrix `M = [I_n | 1_n]` of shape `n` by `n+1`
and labour vector `ell = (1,...,1,k)`. The primal problem minimizes `ell^T x`
subject to `M x >= d`, `x >= 0`; the dual problem maximizes `d^T p` subject to
`M^T p <= ell`, `p >= 0`. Both are solved with
`scipy.optimize.linprog(method="highs")`.

The driver evaluates three suites:

- **Binary** — for `n = 3..8` and `k = 1..n-1`, every nonempty binary demand
  `d = 1_S`, checked against `min(k, |S|)`: 3,045 cases.
- **General** — for `n = 3..8` and `k = 1..n` (including `k = n`), four
  demands per `(n, k)` in the order unequal `(1,2,...,n)`, fractional
  `(1/(n+1),...,n/(n+1))`, zero `(0,...,0)` and tie `(2,...,2)`, checked
  against the sum of the `k` largest quantities: 132 cases.
- **Exact rational certificates** — the four rows of the `n = 3`, `k = 2`
  table with demands `(1,0,0)`, `(2,5,0)`, `(1,1,1)` and `(2,5,1)`, checking
  Economy I (`M = I_3`, `ell = (1,1,1)`) and Economy II using
  `fractions.Fraction`: 4 rows.

There are 3,181 evaluated cases in total. For each LP case the driver records
the solver status separately and checks the returned witnesses directly against
`M`, `ell` and `d`, independently of solver status, under seven named checks:
`x_nonnegative`, `p_nonnegative`, `primal_feasible`, `dual_feasible`,
`duality_gap`, `primal_objective_vs_expected` and
`dual_objective_vs_expected`. Each check records a nonnegative violation, a
scale and a tolerance `abs + rel * scale` with `abs = rel = 1e-8`, and passes
when the violation is at most the tolerance. A failed solver status is itself a
failure. Exact table rows use exact rational arithmetic with zero tolerance.

The driver records maximum violations and gaps together with the attaining
case, and reports the SciPy/NumPy versions and the HiGHS method in its solver
metadata. Enumeration and output are deterministic: ascending `n`, ascending
`k`, binary cases before general cases at each `(n, k)`, binary cases ordered
by subset size then lexicographically by subset, general cases in the order
above, then the exact table rows. No random sampling, timestamps or clock
values are used; the reports carry `seed: null` and
`seed_note: "deterministic enumeration; no random sampling"`.

## Options and reports

```text
--check                          exit 1 on any certificate, objective, exact-table or solver failure
--json PATH                      write the machine-readable JSON report
--report PATH                    write the human-readable report
--failure-report PATH            failure report path (default: sparse_demand_failure.json in the working directory)
--inject-wrong-certificate {none,primal_feasibility,dual_feasibility,duality_gap}
--inject-failure {none,solver,exact_table,objective}
```

The default run writes the human report to stdout. With `--report PATH` the
file contains the same deterministic text, including tolerances, suite counts,
overall status, solver metadata, injection settings, maximum violations and
gaps with their attaining cases, and on failure the smallest failing case, its
failed checks and the failure report path.

`--json PATH` writes a report with schema version, status, counts, tolerances,
`max_violations`, `max_gaps`, `exact_certificates`, `general_case_results`,
`evaluated_case_ids`, `smallest_failing_case`, `failure_report_path`, solver
metadata, injection settings, `seed`, `seed_note` and `determinism`.

A failure report is written only when at least one case fails, to
`--failure-report PATH` or `sparse_demand_failure.json` in the working
directory. Every case is evaluated before the report is written and the
smallest failing case is selected in canonical order: ascending `n` and `k`,
suite rank binary before general before exact, then within-suite order. The
failure report records that case's matrices, labour vector, demand, subset (for
binary cases),
witnesses and their values, solver statuses, residuals with tolerances and
failed checks, expected objective, objective gap, solver metadata and the list
of all failed case IDs.

`--inject-wrong-certificate` and `--inject-failure` are mutually exclusive,
including when given the value `none`. Each is deterministic and targets the
first canonical case shown:

- `primal_feasibility`: sets the first primal witness coordinate to `-1.0`.
- `dual_feasibility`: sets the first dual witness coordinate to `10.0`.
- `duality_gap`: halves the dual witness.
- `solver`: forces both solver failures on `binary-n3-k1-S0`.
- `exact_table`: sets the Economy II primal witness of exact row
  `exact-n3-k2-row0` to `(-1,0,0,0)`.
- `objective`: adds `1.0` to the last primal witness coordinate on
  `binary-n3-k1-S0`.

Exit codes: `0` when the run completes and `--check` sees no failure (or
without `--check`); `1` when `--check` sees any failed case; `2` for invalid
CLI usage (unknown option, invalid choice, both injection options) or output
path validation errors (missing or unwritable parent directory, unwritable
file, or a directory given as an output path). Output paths are validated
before evaluation, so an exit-2 error writes no output.

## Tests

The driver tests invoke the driver with the Python running the test, so run
them through the dev shell:

```bash
nix develop -i -k HOME -c python experiments/sparse_demand/tests/test_driver_binary.py
nix develop -i -k HOME -c python experiments/sparse_demand/tests/test_driver_general.py
nix develop -i -k HOME -c python experiments/sparse_demand/tests/test_driver_exact_rational.py
nix develop -i -k HOME -c python experiments/sparse_demand/tests/test_driver_wrong_certificate.py
nix develop -i -k HOME -c python experiments/sparse_demand/tests/test_driver_cli.py
nix develop -i -k HOME -c python experiments/sparse_demand/tests/test_driver_failure_paths.py
```

The dev-shell test is stdlib-only and launches `nix develop` itself, so any
Python 3 can run it:

```bash
python3 experiments/sparse_demand/tests/test_devshell_python.py
```

It verifies that an isolated `nix develop -i -k HOME -c python` invocation
resolves a Nix-store interpreter with importable NumPy and SciPy rather than
falling back to a host interpreter.
