#!/usr/bin/env python3
"""A clean --check run reports every general demand case and objective gap."""

import json
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

GENERAL_DEMAND_KINDS = ("unequal", "fractional", "zero", "tie")

EXPECTED_GAP_KEYS = (
    "max_duality_gap_relative",
    "max_objective_gap",
)

EXPECTED_VIOLATION_KEYS = (
    "duality_gap",
    "primal_objective_vs_expected",
    "dual_objective_vs_expected",
)

EXPECTED_DETERMINISM_KEYS = (
    "canonical_order",
    "suite_order",
    "binary_order",
    "general_order",
    "random_sampling",
    "timestamp_free",
)


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def demand_for(n, kind):
    if kind == "unequal":
        return [Fraction(index + 1) for index in range(n)]
    if kind == "fractional":
        return [Fraction(index + 1, n + 1) for index in range(n)]
    if kind == "zero":
        return [Fraction(0) for _ in range(n)]
    if kind == "tie":
        return [Fraction(2) for _ in range(n)]
    raise AssertionError(f"unknown general demand kind {kind!r}")


def build_expected_cases():
    cases = []
    for n in range(3, 9):
        for k in range(1, n + 1):
            for kind in GENERAL_DEMAND_KINDS:
                demand = demand_for(n, kind)
                expected = sum(
                    sorted(demand, reverse=True)[:k],
                    Fraction(0),
                )
                cases.append(
                    {
                        "case_id": f"general-n{n}-k{k}-{kind}",
                        "n": n,
                        "k": k,
                        "kind": kind,
                        "demand_exact": demand,
                        "expected_objective_exact": expected,
                    }
                )
    return cases


def parse_fraction(value, label):
    assert isinstance(value, (str, int)) and not isinstance(value, bool), (
        f"{label} is not an exact rational value: {value!r}"
    )
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise AssertionError(
            f"{label} is not a valid rational: {value!r}"
        ) from exc


def parse_fraction_list(values, label):
    assert isinstance(values, list), (
        f"{label} is not a JSON array: {values!r}"
    )
    return [
        parse_fraction(value, f"{label}[{index}]")
        for index, value in enumerate(values)
    ]


def check_bounds(entries, expected_keys, label, abs_tol, rel_tol):
    assert isinstance(entries, dict), (
        f"{label} is not a JSON object: {entries!r}"
    )
    for key in expected_keys:
        assert key in entries, f"missing {label} entry {key!r}"
    for key in expected_keys:
        entry = entries[key]
        assert isinstance(entry, dict), (
            f"{label} entry {key!r} is not a JSON object: {entry!r}"
        )
        value = entry.get("value")
        scale = entry.get("scale")
        assert value is not None, f"{label} entry {key!r} has no value"
        assert scale is not None, f"{label} entry {key!r} has no scale"
        bound = abs_tol + rel_tol * scale
        assert value <= bound, (
            f"{label} entry {key!r} value {value!r} exceeds "
            f"abs + rel * scale = {bound!r} with scale {scale!r}"
        )


def main():
    expected_cases = build_expected_cases()
    expected_count = len(expected_cases)
    repo_root = Path(__file__).resolve().parents[3]
    driver = repo_root / "experiments" / "sparse_demand" / "driver.py"
    with tempfile.TemporaryDirectory() as temp_dir:
        output_root = Path(temp_dir)
        report_path = output_root / "report.json"
        failure_path = output_root / "failure.json"
        command = [
            sys.executable,
            str(driver),
            "--check",
            "--json",
            str(report_path),
            "--failure-report",
            str(failure_path),
        ]
        proc = subprocess.run(
            command,
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        try:
            assert proc.returncode == 0, (
                f"driver --check exited with {proc.returncode}"
            )
            assert report_path.is_file(), (
                f"JSON report was not written to {report_path}"
            )
            report = json.loads(report_path.read_text(encoding="utf-8"))
            assert report.get("status") == "pass", (
                f"report status is {report.get('status')!r}"
            )
            counts = report.get("counts", {})
            for field in (
                "general_cases",
                "general_cases_checked",
                "general_cases_passed",
            ):
                observed = counts.get(field)
                assert observed == expected_count, (
                    f"{field} is {observed!r}, expected {expected_count}"
                )
            assert counts.get("failed_cases") == 0, (
                f"failed_cases is {counts.get('failed_cases')!r}, expected 0"
            )
            assert not failure_path.exists(), (
                f"failure report was written despite a clean run: "
                f"{failure_path}"
            )
            tolerances = report.get("tolerances", {})
            abs_tol = tolerances.get("abs")
            rel_tol = tolerances.get("rel")
            assert is_number(abs_tol), (
                f"absolute tolerance is not a number: {abs_tol!r}"
            )
            assert is_number(rel_tol), (
                f"relative tolerance is not a number: {rel_tol!r}"
            )
            check_bounds(
                report.get("max_gaps"),
                EXPECTED_GAP_KEYS,
                "max_gaps",
                abs_tol,
                rel_tol,
            )
            check_bounds(
                report.get("max_violations"),
                EXPECTED_VIOLATION_KEYS,
                "max_violations",
                abs_tol,
                rel_tol,
            )
            determinism = report.get("determinism")
            assert isinstance(determinism, dict), (
                f"determinism metadata is missing or not an object: "
                f"{determinism!r}"
            )
            for key in EXPECTED_DETERMINISM_KEYS:
                assert key in determinism, (
                    f"determinism metadata is missing {key!r}"
                )
            assert determinism.get("suite_order") == [
                "binary",
                "general",
                "exact",
            ], (
                f"suite_order is {determinism.get('suite_order')!r}"
            )
            assert determinism.get("general_order") == list(
                GENERAL_DEMAND_KINDS
            ), (
                f"general_order is {determinism.get('general_order')!r}"
            )
            solver = report.get("solver")
            assert isinstance(solver, dict), (
                f"solver metadata is missing or not an object: {solver!r}"
            )
            for field in (
                "scipy_version",
                "numpy_version",
                "solver_version",
            ):
                value = solver.get(field)
                assert isinstance(value, str) and value.strip() != "", (
                    f"solver field {field!r} is not a nonempty string: "
                    f"{value!r}"
                )
            assert solver["scipy_version"] in solver["solver_version"], (
                f"solver_version {solver['solver_version']!r} does not "
                f"include scipy version {solver['scipy_version']!r}"
            )
            assert solver["numpy_version"] in solver["solver_version"], (
                f"solver_version {solver['solver_version']!r} does not "
                f"include numpy version {solver['numpy_version']!r}"
            )

            results = report.get("general_case_results")
            assert isinstance(results, list), (
                "general_case_results is not a JSON array: "
                f"{results!r}"
            )
            expected_sequence = [
                (
                    case["case_id"],
                    case["n"],
                    case["k"],
                    case["kind"],
                )
                for case in expected_cases
            ]
            observed_sequence = []
            for index, entry in enumerate(results):
                assert isinstance(entry, dict), (
                    f"general_case_results[{index}] is not a JSON "
                    f"object: {entry!r}"
                )
                observed_sequence.append(
                    (
                        entry.get("case_id"),
                        entry.get("n"),
                        entry.get("k"),
                        entry.get("kind"),
                    )
                )
            assert observed_sequence == expected_sequence, (
                "general_case_results sequence does not equal the expected "
                f"canonical sequence ({len(observed_sequence)} observed, "
                f"{len(expected_sequence)} expected)"
            )
            for index, (entry, expected_case) in enumerate(
                zip(results, expected_cases)
            ):
                label = f"general_case_results[{index}]"
                assert entry.get("case_id") == expected_case["case_id"], (
                    f"{label} case_id is {entry.get('case_id')!r}, "
                    f"expected {expected_case['case_id']!r}"
                )
                assert entry.get("n") == expected_case["n"], (
                    f"{label} n is {entry.get('n')!r}, "
                    f"expected {expected_case['n']}"
                )
                assert entry.get("k") == expected_case["k"], (
                    f"{label} k is {entry.get('k')!r}, "
                    f"expected {expected_case['k']}"
                )
                assert entry.get("kind") == expected_case["kind"], (
                    f"{label} kind is {entry.get('kind')!r}, "
                    f"expected {expected_case['kind']!r}"
                )
                demand = parse_fraction_list(
                    entry.get("demand_exact"),
                    f"{label}.demand_exact",
                )
                expected_demand = expected_case["demand_exact"]
                assert tuple(demand) == tuple(expected_demand), (
                    f"{label} demand_exact is "
                    f"{[str(value) for value in demand]}, expected "
                    f"{[str(value) for value in expected_demand]}"
                )
                expected_exact = expected_case["expected_objective_exact"]
                reported_exact = parse_fraction(
                    entry.get("expected_objective_exact"),
                    f"{label}.expected_objective_exact",
                )
                assert reported_exact == expected_exact, (
                    f"{label} expected_objective_exact is "
                    f"{reported_exact}, expected {expected_exact}"
                )
                expected_float = float(expected_exact)
                reported_expected = entry.get("expected_objective")
                assert is_number(reported_expected), (
                    f"{label} expected_objective is not numeric: "
                    f"{reported_expected!r}"
                )
                assert reported_expected == expected_float, (
                    f"{label} expected_objective is {reported_expected!r}, "
                    f"expected {expected_float!r}"
                )
                for value_field in ("primal_value", "dual_value"):
                    value = entry.get(value_field)
                    assert is_number(value), (
                        f"{label} {value_field} is not numeric: {value!r}"
                    )
                    bound = abs_tol + rel_tol * max(
                        1.0,
                        abs(expected_float),
                        abs(value),
                    )
                    assert abs(value - expected_float) <= bound, (
                        f"{label} {value_field} is {value!r}, outside "
                        f"tolerance {bound!r} of {expected_float!r}"
                    )
                primal_gap = entry.get("primal_gap")
                dual_gap = entry.get("dual_gap")
                assert is_number(primal_gap), (
                    f"{label} primal_gap is not numeric: {primal_gap!r}"
                )
                assert is_number(dual_gap), (
                    f"{label} dual_gap is not numeric: {dual_gap!r}"
                )
                assert primal_gap == abs(
                    entry["primal_value"] - reported_expected
                ), (
                    f"{label} primal_gap is {primal_gap!r}, expected "
                    f"{abs(entry['primal_value'] - reported_expected)!r}"
                )
                assert dual_gap == abs(
                    entry["dual_value"] - reported_expected
                ), (
                    f"{label} dual_gap is {dual_gap!r}, expected "
                    f"{abs(entry['dual_value'] - reported_expected)!r}"
                )
                assert entry.get("passed") is True, (
                    f"{label} passed is {entry.get('passed')!r}"
                )
        except AssertionError as exc:
            sys.stderr.write(
                f"FAIL: {exc}\n"
                f"command: {command}\n"
                f"returncode: {proc.returncode}\n"
                f"stdout:\n{proc.stdout}\n"
                f"stderr:\n{proc.stderr}\n"
            )
            raise
    print(
        f"ok: {expected_count} general cases checked and passed"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
