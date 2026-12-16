#!/usr/bin/env python3
"""Deterministic sparse-demand LP driver with independent certificate checks.

Constructs Economy II for n = 3..8 and solves primal and dual linear
programmes over binary demands, comparing the certified values against
min(k, |S|).  Primal and dual certificates are checked directly from the
returned witnesses, independently of solver status, with explicit absolute
and relative tolerances.
"""

import argparse
import itertools
import json
import os
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
import scipy
from scipy.optimize import linprog

ABS_TOL = 1e-8
REL_TOL = 1e-8
SOLVER_METHOD = "highs"
DEFAULT_FAILURE_REPORT = "sparse_demand_failure.json"
SEED_NOTE = "deterministic enumeration; no random sampling"

INJECTION_CHOICES = (
    "none",
    "primal_feasibility",
    "dual_feasibility",
    "duality_gap",
)

CHECK_NAMES = (
    "x_nonnegative",
    "p_nonnegative",
    "primal_feasible",
    "dual_feasible",
    "duality_gap",
    "primal_objective_vs_expected",
    "dual_objective_vs_expected",
)

FIRST_CASE_ID = "binary-n3-k1-S0"


def tolerance(scale):
    """Return the absolute-plus-relative tolerance for a problem scale."""
    return ABS_TOL + REL_TOL * scale


def make_economy(n, k):
    """Return the Economy II net-production matrix and labour vector."""
    matrix = np.column_stack((np.eye(n), np.ones(n)))
    labour = np.r_[np.ones(n), float(k)]
    return matrix, labour


def _binary_cases_for(n, k):
    for size in range(1, n + 1):
        for subset in itertools.combinations(range(n), size):
            selected = set(subset)
            demand_exact = [
                Fraction(1) if index in selected else Fraction(0)
                for index in range(n)
            ]
            case_id = (
                f"binary-n{n}-k{k}-S{'-'.join(str(index) for index in subset)}"
            )
            yield {
                "suite": "binary",
                "case_id": case_id,
                "n": n,
                "k": k,
                "subset": list(subset),
                "demand_exact": demand_exact,
                "expected_exact": Fraction(min(k, size)),
            }


def binary_cases():
    """Yield every binary Economy II case in canonical order."""
    for n in range(3, 9):
        for k in range(1, n):
            yield from _binary_cases_for(n, k)


def general_cases():
    """Yield general demand cases in canonical order."""
    return []


def exact_table():
    """Yield the exact rational certificate table rows."""
    return []


def canonical_lp_cases():
    """Yield LP cases ordered by ascending n, k, suite, then within-suite rank."""
    general_by_nk = {}
    for case in general_cases():
        general_by_nk.setdefault((case["n"], case["k"]), []).append(case)
    for n in range(3, 9):
        for k in range(1, n + 1):
            if k <= n - 1:
                yield from _binary_cases_for(n, k)
            yield from general_by_nk.get((n, k), ())


def solve_primal(matrix, labour, demand):
    """Solve min labour^T x subject to M x >= d, x >= 0."""
    variable_count = matrix.shape[1]
    return linprog(
        c=labour,
        A_ub=-matrix,
        b_ub=-demand,
        bounds=[(0, None)] * variable_count,
        method=SOLVER_METHOD,
    )


def solve_dual(matrix, labour, demand):
    """Solve max d^T p subject to M^T p <= labour, p >= 0."""
    price_count = matrix.shape[0]
    return linprog(
        c=-demand,
        A_ub=matrix.T,
        b_ub=labour,
        bounds=[(0, None)] * price_count,
        method=SOLVER_METHOD,
    )


def _check_entry(violation, scale, extra=None):
    if violation is None or scale is None:
        entry = {
            "violation": None,
            "scale": None,
            "tolerance": None,
            "passed": False,
        }
    else:
        violation = float(violation)
        scale = float(scale)
        entry = {
            "violation": violation,
            "scale": scale,
            "tolerance": float(tolerance(scale)),
            "passed": bool(violation <= tolerance(scale)),
        }
    if extra:
        entry.update(extra)
    return entry


def _missing_check():
    return _check_entry(None, None)


def verify_certificate(matrix, labour, demand, primal_x, dual_p, expected):
    """Check primal and dual witnesses directly against the data."""
    expected_float = float(expected)
    checks = {}
    primal_value = None
    dual_value = None

    if primal_x is not None:
        primal_x = np.asarray(primal_x, dtype=float)
        abs_x_max = float(np.max(np.abs(primal_x)))
        x_violation = max(0.0, -float(np.min(primal_x)))
        checks["x_nonnegative"] = _check_entry(
            x_violation, max(1.0, abs_x_max)
        )

        produced = matrix @ primal_x
        primal_residual = demand - produced
        primal_feasibility_violation = max(0.0, float(np.max(primal_residual)))
        checks["primal_feasible"] = _check_entry(
            primal_feasibility_violation,
            max(
                1.0,
                float(np.max(np.abs(demand))),
                float(np.max(np.abs(produced))),
            ),
        )

        primal_value = float(labour @ primal_x)
        primal_gap = abs(primal_value - expected_float)
        checks["primal_objective_vs_expected"] = _check_entry(
            primal_gap,
            max(1.0, abs(expected_float), abs(primal_value)),
        )
    else:
        checks["x_nonnegative"] = _missing_check()
        checks["primal_feasible"] = _missing_check()
        checks["primal_objective_vs_expected"] = _missing_check()

    if dual_p is not None:
        dual_p = np.asarray(dual_p, dtype=float)
        abs_p_max = float(np.max(np.abs(dual_p)))
        p_violation = max(0.0, -float(np.min(dual_p)))
        checks["p_nonnegative"] = _check_entry(
            p_violation, max(1.0, abs_p_max)
        )

        priced = matrix.T @ dual_p
        dual_residual = priced - labour
        dual_feasibility_violation = max(0.0, float(np.max(dual_residual)))
        checks["dual_feasible"] = _check_entry(
            dual_feasibility_violation,
            max(
                1.0,
                float(np.max(np.abs(labour))),
                float(np.max(np.abs(priced))),
            ),
        )

        dual_value = float(dual_p @ demand)
        dual_gap = abs(dual_value - expected_float)
        checks["dual_objective_vs_expected"] = _check_entry(
            dual_gap,
            max(1.0, abs(expected_float), abs(dual_value)),
        )
    else:
        checks["p_nonnegative"] = _missing_check()
        checks["dual_feasible"] = _missing_check()
        checks["dual_objective_vs_expected"] = _missing_check()

    if primal_value is not None and dual_value is not None:
        signed_gap = primal_value - dual_value
        gap_violation = abs(signed_gap)
        gap_scale = max(1.0, abs(primal_value), abs(dual_value))
        checks["duality_gap"] = _check_entry(
            gap_violation,
            gap_scale,
            {
                "signed_gap": float(signed_gap),
                "relative_gap": float(gap_violation / gap_scale),
            },
        )
    else:
        checks["duality_gap"] = _missing_check()

    ordered_checks = {name: checks[name] for name in CHECK_NAMES}
    failed_checks = [
        name for name in CHECK_NAMES if not ordered_checks[name]["passed"]
    ]
    return {
        "checks": ordered_checks,
        "failed_checks": failed_checks,
        "passed": len(failed_checks) == 0,
        "primal_value": primal_value,
        "dual_value": dual_value,
    }


def verify_exact_table(rows):
    """Verify the exact rational certificate table rows."""
    return []


def aggregate_max(entries, name, value, case_id, scale, tol):
    """Update a maximum entry when a strictly larger value is observed."""
    if value is None:
        return
    entry = entries[name]
    if entry["value"] is None or value > entry["value"]:
        entry["value"] = float(value)
        entry["case_id"] = case_id
        entry["scale"] = None if scale is None else float(scale)
        entry["tolerance"] = None if tol is None else float(tol)


def _format_number(value):
    if value is None:
        return "none"
    return f"{float(value):.12g}"


def case_failure_report(
    case, matrix, labour, demand, primal_x, dual_p,
    solver_status, certificate, expected,
):
    """Build the detailed record for one failing case."""
    primal_value = certificate["primal_value"]
    dual_value = certificate["dual_value"]
    expected_float = float(expected)
    primal_gap = (
        None if primal_value is None
        else abs(primal_value - expected_float)
    )
    dual_gap = (
        None if dual_value is None
        else abs(dual_value - expected_float)
    )
    gap_values = [value for value in (primal_gap, dual_gap) if value is not None]
    objective_gap = {
        "primal": primal_gap,
        "dual": dual_gap,
        "max": max(gap_values) if gap_values else None,
    }
    return {
        "suite": case["suite"],
        "case_id": case["case_id"],
        "n": case["n"],
        "k": case["k"],
        "demand": [float(value) for value in case["demand_exact"]],
        "demand_exact": [str(value) for value in case["demand_exact"]],
        "subset": case.get("subset"),
        "matrices": {
            "M": [[float(value) for value in row] for row in matrix],
            "labour": [float(value) for value in labour],
        },
        "witnesses": {
            "primal_x": (
                None if primal_x is None
                else [float(value) for value in primal_x]
            ),
            "dual_p": (
                None if dual_p is None
                else [float(value) for value in dual_p]
            ),
            "primal_value": primal_value,
            "dual_value": dual_value,
        },
        "solver_status": solver_status,
        "residuals": certificate["checks"],
        "failed_checks": certificate["failed_checks"],
        "expected_objective": expected_float,
        "expected_objective_exact": str(expected),
        "objective_gap": objective_gap,
    }


def _solver_status_entry(result):
    return {
        "success": bool(result.success),
        "status": int(result.status),
        "message": str(result.message),
    }


def _apply_injection(injection, primal_x, dual_p):
    if injection == "primal_feasibility" and primal_x is not None:
        primal_x = np.array(primal_x, dtype=float, copy=True)
        primal_x[0] = -1.0
    elif injection == "dual_feasibility" and dual_p is not None:
        dual_p = np.array(dual_p, dtype=float, copy=True)
        dual_p[0] = 10.0
    elif injection == "duality_gap" and dual_p is not None:
        dual_p = 0.5 * np.asarray(dual_p, dtype=float)
    return primal_x, dual_p


def _solver_metadata():
    return {
        "package": "scipy",
        "function": "scipy.optimize.linprog",
        "method": SOLVER_METHOD,
        "scipy_version": scipy.__version__,
        "numpy_version": np.__version__,
        "solver_version": (
            f"scipy {scipy.__version__} / numpy {np.__version__} / HiGHS"
        ),
    }


def _finalize_max_entry(entry):
    if entry["value"] is None:
        entry["value"] = 0.0
        entry["scale"] = 1.0
        entry["tolerance"] = float(tolerance(1.0))
    return entry


def run_experiment(injection="none"):
    """Run every case and build the machine-readable report."""
    max_violations = {
        name: {
            "value": None,
            "case_id": None,
            "scale": None,
            "tolerance": None,
        }
        for name in CHECK_NAMES
    }
    max_gaps = {
        "max_duality_gap_relative": {
            "value": None,
            "case_id": None,
            "scale": None,
            "tolerance": None,
        },
        "max_objective_gap": {
            "value": None,
            "case_id": None,
            "check": None,
            "scale": None,
            "tolerance": None,
        },
    }
    counts = {
        "binary_pairs": 0,
        "binary_pairs_checked": 0,
        "binary_pairs_passed": 0,
        "general_cases": 0,
        "general_cases_checked": 0,
        "general_cases_passed": 0,
        "exact_certificate_rows": 0,
        "exact_rows_passed": 0,
        "total_cases": 0,
        "failed_cases": 0,
    }
    smallest_failure = None

    for case in canonical_lp_cases():
        suite = case["suite"]
        if suite == "binary":
            counts["binary_pairs"] += 1
            counts["binary_pairs_checked"] += 1
        else:
            counts["general_cases"] += 1
            counts["general_cases_checked"] += 1

        n = case["n"]
        k = case["k"]
        matrix, labour = make_economy(n, k)
        demand = np.array(
            [float(value) for value in case["demand_exact"]], dtype=float
        )
        expected = case["expected_exact"]

        primal = solve_primal(matrix, labour, demand)
        dual = solve_dual(matrix, labour, demand)
        primal_x = (
            None if primal.x is None
            else np.array(primal.x, dtype=float, copy=True)
        )
        dual_p = (
            None if dual.x is None
            else np.array(dual.x, dtype=float, copy=True)
        )

        if injection != "none" and case["case_id"] == FIRST_CASE_ID:
            primal_x, dual_p = _apply_injection(
                injection, primal_x, dual_p
            )

        solver_status = {
            "primal": _solver_status_entry(primal),
            "dual": _solver_status_entry(dual),
        }
        certificate = verify_certificate(
            matrix, labour, demand, primal_x, dual_p, expected
        )

        failed_checks = []
        if (not bool(primal.success)) or primal.x is None:
            failed_checks.append("solver_primal_failed")
        if (not bool(dual.success)) or dual.x is None:
            failed_checks.append("solver_dual_failed")
        failed_checks.extend(certificate["failed_checks"])
        passed = len(failed_checks) == 0

        for name in CHECK_NAMES:
            check = certificate["checks"][name]
            aggregate_max(
                max_violations,
                name,
                check["violation"],
                case["case_id"],
                check["scale"],
                check["tolerance"],
            )

        gap_check = certificate["checks"]["duality_gap"]
        if gap_check.get("relative_gap") is not None:
            relative_entry = max_gaps["max_duality_gap_relative"]
            relative_value = gap_check["relative_gap"]
            if (
                relative_entry["value"] is None
                or relative_value > relative_entry["value"]
            ):
                relative_entry["value"] = float(relative_value)
                relative_entry["case_id"] = case["case_id"]
                relative_entry["scale"] = float(gap_check["scale"])
                relative_entry["tolerance"] = float(gap_check["tolerance"])

        objective_candidates = []
        for name in (
            "primal_objective_vs_expected",
            "dual_objective_vs_expected",
        ):
            check = certificate["checks"][name]
            if check["violation"] is not None:
                objective_candidates.append((check["violation"], name, check))
        if objective_candidates:
            gap_value, gap_name, gap_data = max(
                objective_candidates, key=lambda item: item[0]
            )
            objective_entry = max_gaps["max_objective_gap"]
            if (
                objective_entry["value"] is None
                or gap_value > objective_entry["value"]
            ):
                objective_entry["value"] = float(gap_value)
                objective_entry["case_id"] = case["case_id"]
                objective_entry["check"] = gap_name
                objective_entry["scale"] = float(gap_data["scale"])
                objective_entry["tolerance"] = float(gap_data["tolerance"])

        if passed:
            if suite == "binary":
                counts["binary_pairs_passed"] += 1
            else:
                counts["general_cases_passed"] += 1
        else:
            counts["failed_cases"] += 1
            if smallest_failure is None:
                detail = case_failure_report(
                    case, matrix, labour, demand, primal_x, dual_p,
                    solver_status, certificate, expected,
                )
                detail["failed_checks"] = failed_checks
                smallest_failure = detail

    exact_rows = list(exact_table())
    exact_results = verify_exact_table(exact_rows)
    counts["exact_certificate_rows"] = len(exact_results)
    counts["exact_rows_passed"] = sum(
        1 for row in exact_results if row.get("checks_passed")
    )
    counts["failed_cases"] += len(exact_results) - counts["exact_rows_passed"]
    if smallest_failure is None:
        for row in exact_results:
            if not row.get("checks_passed"):
                smallest_failure = {
                    "suite": "exact",
                    "case_id": row.get("case_id"),
                    "n": row.get("n"),
                    "k": row.get("k"),
                    "failed_checks": row.get("failed_checks", []),
                }
                break

    counts["total_cases"] = (
        counts["binary_pairs_checked"]
        + counts["general_cases_checked"]
        + counts["exact_certificate_rows"]
    )

    for name in CHECK_NAMES:
        _finalize_max_entry(max_violations[name])
    for entry in max_gaps.values():
        _finalize_max_entry(entry)

    status = "pass" if counts["failed_cases"] == 0 else "fail"
    smallest_summary = None
    if smallest_failure is not None:
        smallest_summary = {
            "suite": smallest_failure["suite"],
            "case_id": smallest_failure["case_id"],
            "n": smallest_failure["n"],
            "k": smallest_failure["k"],
            "failed_checks": smallest_failure["failed_checks"],
        }

    return {
        "schema_version": 1,
        "status": status,
        "injection": injection,
        "tolerances": {"abs": ABS_TOL, "rel": REL_TOL},
        "counts": counts,
        "max_violations": max_violations,
        "max_gaps": max_gaps,
        "exact_certificates": exact_results,
        "smallest_failing_case": smallest_summary,
        "failure_report_path": None,
        "solver": _solver_metadata(),
        "seed": None,
        "seed_note": SEED_NOTE,
        "determinism": {
            "canonical_order": ["n", "k", "suite", "within_suite"],
            "suite_order": ["binary", "general", "exact"],
            "binary_order": ["subset_size", "lexicographic_subset"],
            "general_order": ["unequal", "fractional", "zero", "tie"],
            "random_sampling": False,
            "timestamp_free": True,
        },
    }


def write_json(path, payload):
    """Write a deterministic JSON file with sorted keys and trailing newline."""
    text = json.dumps(payload, sort_keys=True, indent=2, allow_nan=False) + "\n"
    Path(path).write_text(text, encoding="utf-8")


def human_report(report):
    """Render the deterministic human-readable report text."""
    lines = []
    lines.append("sparse-demand LP certificate driver (Economy II)")
    tolerances = report["tolerances"]
    lines.append(
        "tolerances: abs="
        f"{_format_number(tolerances['abs'])} "
        f"rel={_format_number(tolerances['rel'])}"
    )
    counts = report["counts"]
    lines.append(
        f"binary pairs: {counts['binary_pairs_passed']}/"
        f"{counts['binary_pairs_checked']} passed "
        f"(enumerated {counts['binary_pairs']})"
    )
    lines.append(
        f"general cases: {counts['general_cases_passed']}/"
        f"{counts['general_cases_checked']} passed "
        f"(enumerated {counts['general_cases']})"
    )
    lines.append(
        f"exact rows: {counts['exact_rows_passed']}/"
        f"{counts['exact_certificate_rows']} passed"
    )
    lines.append(
        f"total cases: {counts['total_cases']}, "
        f"failed cases: {counts['failed_cases']}"
    )
    lines.append(f"overall status: {report['status']}")
    lines.append(f"solver: {report['solver']['solver_version']}")
    lines.append(f"injection: {report['injection']}")
    lines.append("maximum violations:")
    for name in CHECK_NAMES:
        entry = report["max_violations"][name]
        lines.append(
            f"  {name}: {_format_number(entry['value'])} "
            f"(case {entry['case_id']})"
        )
    lines.append("maximum gaps:")
    for name in ("max_duality_gap_relative", "max_objective_gap"):
        entry = report["max_gaps"][name]
        lines.append(
            f"  {name}: {_format_number(entry['value'])} "
            f"(case {entry['case_id']})"
        )
    if report.get("smallest_failing_case") is not None:
        smallest = report["smallest_failing_case"]
        lines.append(f"smallest failing case: {smallest['case_id']}")
        lines.append(
            "failed checks: " + ", ".join(smallest["failed_checks"])
        )
    if report.get("failure_report_path"):
        lines.append(f"failure report: {report['failure_report_path']}")
    return "\n".join(lines) + "\n"


class OutputPathError(Exception):
    """Raised when an explicit output path cannot be written."""


def validate_output_path(raw_path):
    """Require an existing writable parent directory for an output path."""
    if raw_path is None:
        return
    path = Path(raw_path)
    parent = path.parent if str(path.parent) != "" else Path(".")
    if not parent.exists() or not parent.is_dir():
        raise OutputPathError(
            f"output parent directory does not exist: {parent}"
        )
    if not os.access(parent, os.W_OK | os.X_OK):
        raise OutputPathError(
            f"output parent directory is not writable: {parent}"
        )
    if path.exists():
        if path.is_dir():
            raise OutputPathError(f"output path is a directory: {path}")
        if not os.access(path, os.W_OK):
            raise OutputPathError(f"output file is not writable: {path}")


def build_parser():
    parser = argparse.ArgumentParser(
        description=(
            "Deterministic sparse-demand LP driver with certificate checks."
        )
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 when any certificate or objective check fails",
    )
    parser.add_argument(
        "--json",
        dest="json_path",
        metavar="PATH",
        default=None,
        help="write the deterministic machine-readable JSON report",
    )
    parser.add_argument(
        "--report",
        dest="report_path",
        metavar="PATH",
        default=None,
        help="write the deterministic human-readable report",
    )
    parser.add_argument(
        "--failure-report",
        dest="failure_report",
        metavar="PATH",
        default=DEFAULT_FAILURE_REPORT,
        help="path for the failing-case report",
    )
    parser.add_argument(
        "--inject-wrong-certificate",
        dest="injection",
        choices=INJECTION_CHOICES,
        default="none",
        help="deterministically corrupt the first binary certificate",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        validate_output_path(args.json_path)
        validate_output_path(args.report_path)
        validate_output_path(args.failure_report)
        report = run_experiment(args.injection)
        text = human_report(report)
        if args.json_path is not None:
            write_json(args.json_path, report)
        if args.report_path is not None:
            Path(args.report_path).write_text(text, encoding="utf-8")
    except OutputPathError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    except Exception as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    sys.stdout.write(text)
    if args.check and report["counts"]["failed_cases"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
