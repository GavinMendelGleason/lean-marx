#!/usr/bin/env python3
"""Injected solver, exact-table and objective failures make --check exit 1."""

import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CHECK_NAMES = (
    "x_nonnegative",
    "p_nonnegative",
    "primal_feasible",
    "dual_feasible",
    "duality_gap",
    "primal_objective_vs_expected",
    "dual_objective_vs_expected",
)

CHOICES = ("solver", "exact_table", "objective")

EXPECTED_CASE_IDS = {
    "solver": "binary-n3-k1-S0",
    "exact_table": "exact-n3-k2-row0",
    "objective": "binary-n3-k1-S0",
}

FORBIDDEN_KEY_TERMS = (
    "timestamp",
    "time",
    "date",
    "random",
    "uuid",
    "nonce",
    "created",
    "generated",
)

ISO_DATETIME_RE = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}")


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def format_number(value):
    if value is None:
        return "none"
    return f"{float(value):.12g}"


def parse_json(path, label):
    assert path.is_file(), f"{label} was not written to {path}"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise AssertionError(
            f"{label} at {path} is not valid JSON: {exc}"
        ) from exc


def audit_timestamp_free(value, key_path=()):
    if isinstance(value, dict):
        for key, child in value.items():
            next_path = key_path + (key,)
            allowed = (
                key_path == ("determinism",)
                and key in ("random_sampling", "timestamp_free")
            )
            if not allowed:
                lowered = key.lower()
                assert lowered != "timestamp", (
                    f"forbidden timestamp key at "
                    f"{'.'.join(str(part) for part in next_path)}"
                )
                for term in FORBIDDEN_KEY_TERMS:
                    assert term not in lowered, (
                        f"forbidden key term {term!r} in "
                        f"{'.'.join(str(part) for part in next_path)}"
                    )
            audit_timestamp_free(child, next_path)
    elif isinstance(value, list):
        for item in value:
            audit_timestamp_free(item, key_path)
    elif isinstance(value, str):
        assert ISO_DATETIME_RE.search(value) is None, (
            f"ISO datetime string found in report: {value!r}"
        )


def economy_ii(n, k):
    matrix = [
        [
            1.0 if (row == col or col == n) else 0.0
            for col in range(n + 1)
        ]
        for row in range(n)
    ]
    labour = [1.0] * n + [float(k)]
    return matrix, labour


def expected_human_report(report):
    lines = []
    lines.append("sparse-demand LP certificate driver (Economy II)")
    tolerances = report["tolerances"]
    lines.append(
        "tolerances: abs="
        f"{format_number(tolerances['abs'])} "
        f"rel={format_number(tolerances['rel'])}"
    )
    counts = report["counts"]
    lines.append(
        f"binary pairs: {counts['binary_pairs_passed']}/"
        f"{counts['binary_pairs_checked']} passed "
        f"(enumerated {counts['binary_pairs']}, "
        f"{counts['binary_pairs']:,})"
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
    lines.append(f"failure injection: {report['failure_injection']}")
    lines.append("maximum violations:")
    for name in CHECK_NAMES:
        entry = report["max_violations"][name]
        lines.append(
            f"  {name}: {format_number(entry['value'])} "
            f"(case {entry['case_id']})"
        )
    lines.append("maximum gaps:")
    for name in ("max_duality_gap_relative", "max_objective_gap"):
        entry = report["max_gaps"][name]
        lines.append(
            f"  {name}: {format_number(entry['value'])} "
            f"(case {entry['case_id']})"
        )
    smallest = report.get("smallest_failing_case")
    if smallest is not None:
        lines.append(f"smallest failing case: {smallest['case_id']}")
        lines.append(
            "failed checks: " + ", ".join(smallest["failed_checks"])
        )
    if report.get("failure_report_path"):
        lines.append(f"failure report: {report['failure_report_path']}")
    return "\n".join(lines) + "\n"


def check_common(
    choice,
    proc,
    report_path,
    report_text_path,
    failure_path,
):
    expected_id = EXPECTED_CASE_IDS[choice]
    assert proc.returncode == 1, (
        f"failure injection {choice!r} exited with {proc.returncode}, "
        f"expected 1"
    )
    assert report_path.is_file(), (
        f"JSON report was not written to {report_path}"
    )
    assert report_text_path.is_file(), (
        f"human report was not written to {report_text_path}"
    )
    assert failure_path.is_file(), (
        f"failure report was not written to {failure_path}"
    )
    report = parse_json(report_path, "JSON report")
    failure = parse_json(failure_path, "failure report")
    report_text_bytes = report_text_path.read_bytes()

    assert report.get("status") == "fail", (
        f"JSON report status is {report.get('status')!r}"
    )
    assert report.get("injection") == "none", (
        f"JSON report injection is {report.get('injection')!r}, "
        f"expected 'none'"
    )
    assert report.get("failure_injection") == choice, (
        f"JSON report failure_injection is "
        f"{report.get('failure_injection')!r}, expected {choice!r}"
    )
    assert failure.get("schema_version") == 1, (
        f"failure report schema_version is "
        f"{failure.get('schema_version')!r}"
    )
    assert failure.get("status") == "fail", (
        f"failure report status is {failure.get('status')!r}"
    )
    assert failure.get("failure_count") == 1, (
        f"failure_count is {failure.get('failure_count')!r}, expected 1"
    )
    assert failure.get("failed_case_ids") == [expected_id], (
        f"failed_case_ids is {failure.get('failed_case_ids')!r}, "
        f"expected {[expected_id]!r}"
    )
    assert failure.get("injection") == "none", (
        f"failure report injection is {failure.get('injection')!r}, "
        f"expected 'none'"
    )
    assert failure.get("failure_injection") == choice, (
        f"failure report failure_injection is "
        f"{failure.get('failure_injection')!r}, expected {choice!r}"
    )
    assert failure.get("seed") is None, (
        f"failure report seed is {failure.get('seed')!r}, expected None"
    )

    solver = failure.get("solver")
    assert isinstance(solver, dict), (
        f"failure report solver is not a JSON object: {solver!r}"
    )
    for field in ("scipy_version", "numpy_version", "solver_version"):
        value = solver.get(field)
        assert isinstance(value, str) and value.strip() != "", (
            f"failure report solver.{field} is not a nonempty string: "
            f"{value!r}"
        )
    assert solver["scipy_version"] in solver["solver_version"], (
        f"failure report solver_version {solver['solver_version']!r} "
        f"does not include scipy version "
        f"{solver['scipy_version']!r}"
    )
    assert solver["numpy_version"] in solver["solver_version"], (
        f"failure report solver_version {solver['solver_version']!r} "
        f"does not include numpy version "
        f"{solver['numpy_version']!r}"
    )
    assert report.get("solver") == solver, (
        "JSON report solver metadata does not equal failure report solver"
    )

    counts = report.get("counts")
    assert isinstance(counts, dict), (
        f"JSON report counts is not a JSON object: {counts!r}"
    )
    common_counts = {
        "total_cases": 3181,
        "failed_cases": 1,
        "binary_pairs_checked": 3045,
        "general_cases_checked": 132,
        "exact_certificate_rows": 4,
    }
    for field, expected in common_counts.items():
        observed = counts.get(field)
        assert observed == expected, (
            f"JSON report counts.{field} is {observed!r}, "
            f"expected {expected}"
        )

    audit_timestamp_free(report)
    audit_timestamp_free(failure)
    expected_text = expected_human_report(report).encode("utf-8")
    assert report_text_bytes == proc.stdout == expected_text, (
        "human report file or stdout does not match the expected text "
        "built from the JSON report"
    )
    return report, failure


def check_solver(report, failure):
    smallest = failure.get("smallest_failing_case")
    assert isinstance(smallest, dict), (
        f"smallest_failing_case is not a JSON object: {smallest!r}"
    )
    assert smallest.get("suite") == "binary", (
        f"smallest failing suite is {smallest.get('suite')!r}, "
        f"expected 'binary'"
    )
    assert smallest.get("case_id") == "binary-n3-k1-S0", (
        f"smallest failing case_id is {smallest.get('case_id')!r}"
    )
    assert smallest.get("n") == 3 and smallest.get("k") == 1, (
        f"smallest failing n,k is "
        f"{smallest.get('n')!r},{smallest.get('k')!r}, expected 3,1"
    )
    witnesses = smallest.get("witnesses")
    assert isinstance(witnesses, dict), (
        f"witnesses is not a JSON object: {witnesses!r}"
    )
    for field in (
        "primal_x",
        "dual_p",
        "primal_value",
        "dual_value",
    ):
        assert witnesses.get(field) is None, (
            f"witnesses.{field} is {witnesses.get(field)!r}, expected None"
        )
    assert smallest.get("objective_gap") is None, (
        f"objective_gap is {smallest.get('objective_gap')!r}, expected None"
    )
    solver_status = smallest.get("solver_status")
    assert isinstance(solver_status, dict), (
        f"solver_status is not a JSON object: {solver_status!r}"
    )
    for role in ("primal", "dual"):
        status_entry = solver_status.get(role)
        assert isinstance(status_entry, dict), (
            f"solver_status.{role} is not a JSON object: {status_entry!r}"
        )
        assert status_entry.get("success") is False, (
            f"solver_status.{role}.success is "
            f"{status_entry.get('success')!r}, expected False"
        )
        status_value = status_entry.get("status")
        assert isinstance(status_value, int) and not isinstance(
            status_value, bool
        ) and status_value != 0, (
            f"solver_status.{role}.status is {status_value!r}, expected "
            f"a nonzero integer"
        )
        message = status_entry.get("message")
        assert isinstance(message, str) and message.strip() != "", (
            f"solver_status.{role}.message is not a nonempty string: "
            f"{message!r}"
        )
    failed_checks = smallest.get("failed_checks")
    assert isinstance(failed_checks, list), (
        f"failed_checks is not a list: {failed_checks!r}"
    )
    for name in ("solver_primal_failed", "solver_dual_failed"):
        assert name in failed_checks, (
            f"failed_checks {failed_checks!r} does not contain {name!r}"
        )
    residuals = smallest.get("residuals")
    assert isinstance(residuals, dict), (
        f"residuals is not a JSON object: {residuals!r}"
    )
    assert set(residuals.keys()) == set(CHECK_NAMES), (
        f"residuals keys are {sorted(residuals.keys())!r}, "
        f"expected {sorted(CHECK_NAMES)!r}"
    )
    for name in CHECK_NAMES:
        entry = residuals[name]
        assert isinstance(entry, dict), (
            f"residuals[{name!r}] is not a JSON object: {entry!r}"
        )
        assert entry.get("passed") is False, (
            f"residuals[{name!r}].passed is {entry.get('passed')!r}, "
            f"expected False"
        )
    counts = report.get("counts")
    assert counts.get("binary_pairs_passed") == 3044, (
        f"counts.binary_pairs_passed is "
        f"{counts.get('binary_pairs_passed')!r}, expected 3044"
    )
    assert counts.get("exact_rows_passed") == 4, (
        f"counts.exact_rows_passed is "
        f"{counts.get('exact_rows_passed')!r}, expected 4"
    )


def check_exact_table(report, failure):
    smallest = failure.get("smallest_failing_case")
    assert isinstance(smallest, dict), (
        f"smallest_failing_case is not a JSON object: {smallest!r}"
    )
    assert smallest.get("suite") == "exact", (
        f"smallest failing suite is {smallest.get('suite')!r}, "
        f"expected 'exact'"
    )
    assert smallest.get("case_id") == "exact-n3-k2-row0", (
        f"smallest failing case_id is {smallest.get('case_id')!r}"
    )
    assert smallest.get("n") == 3 and smallest.get("k") == 2, (
        f"smallest failing n,k is "
        f"{smallest.get('n')!r},{smallest.get('k')!r}, expected 3,2"
    )
    assert smallest.get("demand") == [1.0, 0.0, 0.0], (
        f"smallest failing demand is {smallest.get('demand')!r}"
    )
    assert smallest.get("demand_exact") == ["1", "0", "0"], (
        f"smallest failing demand_exact is "
        f"{smallest.get('demand_exact')!r}"
    )
    matrices = smallest.get("matrices")
    assert isinstance(matrices, dict), (
        f"matrices is not a JSON object: {matrices!r}"
    )
    assert matrices.get("M") == [
        [1, 0, 0, 1],
        [0, 1, 0, 1],
        [0, 0, 1, 1],
    ], f"matrices.M is {matrices.get('M')!r}"
    assert matrices.get("labour") == [1, 1, 1, 2], (
        f"matrices.labour is {matrices.get('labour')!r}"
    )
    witnesses = smallest.get("witnesses")
    assert isinstance(witnesses, dict), (
        f"witnesses is not a JSON object: {witnesses!r}"
    )
    assert witnesses.get("primal_x") == [-1.0, 0.0, 0.0, 0.0], (
        f"witnesses.primal_x is {witnesses.get('primal_x')!r}"
    )
    assert witnesses.get("dual_p") == [1.0, 0.0, 0.0], (
        f"witnesses.dual_p is {witnesses.get('dual_p')!r}"
    )
    assert witnesses.get("primal_value") == -1.0, (
        f"witnesses.primal_value is {witnesses.get('primal_value')!r}"
    )
    assert witnesses.get("dual_value") == 1.0, (
        f"witnesses.dual_value is {witnesses.get('dual_value')!r}"
    )
    assert smallest.get("expected_objective") == 1.0, (
        f"expected_objective is {smallest.get('expected_objective')!r}"
    )
    assert smallest.get("objective_gap") == 2.0, (
        f"objective_gap is {smallest.get('objective_gap')!r}"
    )
    residuals = smallest.get("residuals")
    assert isinstance(residuals, dict), (
        f"residuals is not a JSON object: {residuals!r}"
    )
    assert set(residuals.keys()) == set(CHECK_NAMES), (
        f"residuals keys are {sorted(residuals.keys())!r}, "
        f"expected {sorted(CHECK_NAMES)!r}"
    )
    for name in CHECK_NAMES:
        entry = residuals[name]
        assert isinstance(entry, dict), (
            f"residuals[{name!r}] is not a JSON object: {entry!r}"
        )
        violation = entry.get("violation")
        tolerance = entry.get("tolerance")
        passed = entry.get("passed")
        assert is_number(violation) and violation >= 0.0, (
            f"residuals[{name!r}].violation is not a nonnegative number: "
            f"{violation!r}"
        )
        assert is_number(tolerance) and tolerance == 0.0, (
            f"residuals[{name!r}].tolerance is {tolerance!r}, "
            f"expected 0.0"
        )
        assert isinstance(passed, bool), (
            f"residuals[{name!r}].passed is not boolean: {passed!r}"
        )
        assert passed == (violation == 0.0), (
            f"residuals[{name!r}].passed is {passed!r}, but violation "
            f"{violation!r} == 0.0 is {violation == 0.0}"
        )
    failed_checks = smallest.get("failed_checks")
    assert isinstance(failed_checks, list), (
        f"failed_checks is not a list: {failed_checks!r}"
    )
    for name in (
        "x_nonnegative",
        "primal_feasible",
        "duality_gap",
        "primal_objective_vs_expected",
    ):
        assert name in failed_checks, (
            f"failed_checks {failed_checks!r} does not contain {name!r}"
        )
    for name in (
        "p_nonnegative",
        "dual_feasible",
        "dual_objective_vs_expected",
    ):
        assert name not in failed_checks, (
            f"failed_checks {failed_checks!r} unexpectedly contains "
            f"{name!r}"
        )
    exact_certificates = report.get("exact_certificates")
    assert isinstance(exact_certificates, list) and len(
        exact_certificates
    ) == 4, (
        f"exact_certificates is not a list of length 4: "
        f"{exact_certificates!r}"
    )
    row0 = exact_certificates[0]
    assert isinstance(row0, dict), (
        f"exact_certificates[0] is not a JSON object: {row0!r}"
    )
    assert row0.get("checks_passed") is False, (
        f"exact_certificates[0].checks_passed is "
        f"{row0.get('checks_passed')!r}, expected False"
    )
    economy_i = row0.get("economy_I")
    economy_ii = row0.get("economy_II")
    assert isinstance(economy_i, dict) and isinstance(economy_ii, dict), (
        f"exact_certificates[0] economies are not objects: "
        f"{economy_i!r}, {economy_ii!r}"
    )
    assert economy_i.get("checks_passed") is True, (
        f"exact_certificates[0].economy_I.checks_passed is "
        f"{economy_i.get('checks_passed')!r}, expected True"
    )
    assert economy_ii.get("checks_passed") is False, (
        f"exact_certificates[0].economy_II.checks_passed is "
        f"{economy_ii.get('checks_passed')!r}, expected False"
    )
    for row_index in (1, 2, 3):
        row = exact_certificates[row_index]
        assert isinstance(row, dict), (
            f"exact_certificates[{row_index}] is not a JSON object: {row!r}"
        )
        assert row.get("checks_passed") is True, (
            f"exact_certificates[{row_index}].checks_passed is "
            f"{row.get('checks_passed')!r}, expected True"
        )
    counts = report.get("counts")
    assert counts.get("exact_rows_passed") == 3, (
        f"counts.exact_rows_passed is "
        f"{counts.get('exact_rows_passed')!r}, expected 3"
    )
    assert counts.get("binary_pairs_passed") == 3045, (
        f"counts.binary_pairs_passed is "
        f"{counts.get('binary_pairs_passed')!r}, expected 3045"
    )
    assert counts.get("general_cases_passed") == 132, (
        f"counts.general_cases_passed is "
        f"{counts.get('general_cases_passed')!r}, expected 132"
    )


def check_objective(report, failure):
    smallest = failure.get("smallest_failing_case")
    assert isinstance(smallest, dict), (
        f"smallest_failing_case is not a JSON object: {smallest!r}"
    )
    assert smallest.get("suite") == "binary", (
        f"smallest failing suite is {smallest.get('suite')!r}, "
        f"expected 'binary'"
    )
    assert smallest.get("case_id") == "binary-n3-k1-S0", (
        f"smallest failing case_id is {smallest.get('case_id')!r}"
    )
    n = smallest.get("n")
    k = smallest.get("k")
    assert n == 3 and k == 1, (
        f"smallest failing n,k is {n!r},{k!r}, expected 3,1"
    )
    subset = smallest.get("subset")
    assert subset == [0], (
        f"smallest failing subset is {subset!r}, expected [0]"
    )
    expected_demand = [
        1.0 if index in subset else 0.0 for index in range(n)
    ]
    expected_demand_exact = [
        "1" if index in subset else "0" for index in range(n)
    ]
    assert smallest.get("demand") == expected_demand, (
        f"smallest failing demand is {smallest.get('demand')!r}, "
        f"expected {expected_demand!r}"
    )
    assert smallest.get("demand_exact") == expected_demand_exact, (
        f"smallest failing demand_exact is "
        f"{smallest.get('demand_exact')!r}, "
        f"expected {expected_demand_exact!r}"
    )
    matrices = smallest.get("matrices")
    assert isinstance(matrices, dict), (
        f"matrices is not a JSON object: {matrices!r}"
    )
    expected_matrix, expected_labour = economy_ii(n, k)
    assert matrices.get("M") == expected_matrix, (
        f"smallest failing matrices.M is {matrices.get('M')!r}, "
        f"expected {expected_matrix!r}"
    )
    assert matrices.get("labour") == expected_labour, (
        f"smallest failing matrices.labour is {matrices.get('labour')!r}, "
        f"expected {expected_labour!r}"
    )
    witnesses = smallest.get("witnesses")
    assert isinstance(witnesses, dict), (
        f"witnesses is not a JSON object: {witnesses!r}"
    )
    primal_x = witnesses.get("primal_x")
    assert isinstance(primal_x, list) and len(primal_x) == len(expected_labour), (
        f"witnesses.primal_x is not a list of length "
        f"{len(expected_labour)}: {primal_x!r}"
    )
    assert all(is_number(value) for value in primal_x), (
        f"witnesses.primal_x has nonnumeric entries: {primal_x!r}"
    )
    dual_p = witnesses.get("dual_p")
    assert isinstance(dual_p, list) and len(dual_p) == len(expected_demand), (
        f"witnesses.dual_p is not a list of length "
        f"{len(expected_demand)}: {dual_p!r}"
    )
    assert all(is_number(value) for value in dual_p), (
        f"witnesses.dual_p has nonnumeric entries: {dual_p!r}"
    )
    for value in primal_x:
        assert value >= -1e-8, (
            f"objective primal_x has a negative coordinate: {primal_x!r}"
        )
    produced = [
        sum(
            expected_matrix[row][col] * primal_x[col]
            for col in range(len(primal_x))
        )
        for row in range(len(expected_demand))
    ]
    for row_index, value in enumerate(produced):
        assert value >= expected_demand[row_index] - 1e-8, (
            f"objective Mx at row {row_index} is {value!r}, below "
            f"demand {expected_demand[row_index]!r} by more than 1e-8"
        )
    primal_value = sum(
        coefficient * coordinate
        for coefficient, coordinate in zip(expected_labour, primal_x)
    )
    dual_value = sum(
        coefficient * price
        for coefficient, price in zip(expected_demand, dual_p)
    )
    reported_primal_value = witnesses.get("primal_value")
    reported_dual_value = witnesses.get("dual_value")
    assert is_number(reported_primal_value), (
        f"witnesses.primal_value is not numeric: {reported_primal_value!r}"
    )
    assert is_number(reported_dual_value), (
        f"witnesses.dual_value is not numeric: {reported_dual_value!r}"
    )
    assert math.isclose(
        reported_primal_value,
        primal_value,
        rel_tol=1e-12,
        abs_tol=1e-9,
    ), (
        f"witnesses.primal_value {reported_primal_value!r} does not match "
        f"labour . primal_x = {primal_value!r}"
    )
    assert math.isclose(
        reported_dual_value,
        dual_value,
        rel_tol=1e-12,
        abs_tol=1e-9,
    ), (
        f"witnesses.dual_value {reported_dual_value!r} does not match "
        f"demand . dual_p = {dual_value!r}"
    )
    expected_objective = smallest.get("expected_objective")
    assert expected_objective == 1.0, (
        f"expected_objective is {expected_objective!r}, expected 1.0"
    )
    reported_gap = smallest.get("objective_gap")
    assert is_number(reported_gap), (
        f"objective_gap is not numeric: {reported_gap!r}"
    )
    assert math.isclose(
        reported_gap,
        abs(primal_value - dual_value),
        rel_tol=1e-12,
        abs_tol=1e-9,
    ), (
        f"objective_gap {reported_gap!r} does not match "
        f"abs(primal_value - dual_value)"
    )
    failed_checks = smallest.get("failed_checks")
    assert isinstance(failed_checks, list), (
        f"failed_checks is not a list: {failed_checks!r}"
    )
    for name in ("primal_objective_vs_expected", "duality_gap"):
        assert name in failed_checks, (
            f"failed_checks {failed_checks!r} does not contain {name!r}"
        )
    for name in (
        "x_nonnegative",
        "p_nonnegative",
        "primal_feasible",
        "dual_feasible",
    ):
        assert name not in failed_checks, (
            f"failed_checks {failed_checks!r} unexpectedly contains "
            f"{name!r}"
        )
    residuals = smallest.get("residuals")
    assert isinstance(residuals, dict), (
        f"residuals is not a JSON object: {residuals!r}"
    )
    objective_residual = residuals.get("primal_objective_vs_expected")
    assert isinstance(objective_residual, dict), (
        f"residuals.primal_objective_vs_expected is not a JSON object: "
        f"{objective_residual!r}"
    )
    violation = objective_residual.get("violation")
    tolerance = objective_residual.get("tolerance")
    assert is_number(violation) and is_number(tolerance), (
        f"primal_objective_vs_expected residual has nonnumeric fields: "
        f"{objective_residual!r}"
    )
    expected_violation = abs(reported_primal_value - 1.0)
    assert math.isclose(
        violation,
        expected_violation,
        rel_tol=1e-12,
        abs_tol=1e-9,
    ), (
        f"primal_objective_vs_expected violation {violation!r} does not "
        f"equal abs(primal_value - 1.0) = {expected_violation!r}"
    )
    assert violation > tolerance, (
        f"primal_objective_vs_expected violation {violation!r} is not "
        f"greater than tolerance {tolerance!r}"
    )
    counts = report.get("counts")
    assert counts.get("binary_pairs_passed") == 3044, (
        f"counts.binary_pairs_passed is "
        f"{counts.get('binary_pairs_passed')!r}, expected 3044"
    )
    assert counts.get("general_cases_passed") == 132, (
        f"counts.general_cases_passed is "
        f"{counts.get('general_cases_passed')!r}, expected 132"
    )
    assert counts.get("exact_rows_passed") == 4, (
        f"counts.exact_rows_passed is "
        f"{counts.get('exact_rows_passed')!r}, expected 4"
    )


def main():
    repo_root = Path(__file__).resolve().parents[3]
    driver = repo_root / "experiments" / "sparse_demand" / "driver.py"
    with tempfile.TemporaryDirectory() as temp_dir:
        output_root = Path(temp_dir)
        for choice in CHOICES:
            case_dir = output_root / choice
            case_dir.mkdir()
            report_path = case_dir / "report.json"
            report_text_path = case_dir / "report.txt"
            failure_path = case_dir / "failure.json"
            command = [
                sys.executable,
                str(driver),
                "--check",
                "--inject-failure",
                choice,
                "--json",
                str(report_path),
                "--report",
                str(report_text_path),
                "--failure-report",
                str(failure_path),
            ]
            proc = subprocess.run(
                command,
                cwd=case_dir,
                capture_output=True,
            )
            try:
                report, failure = check_common(
                    choice,
                    proc,
                    report_path,
                    report_text_path,
                    failure_path,
                )
                if choice == "solver":
                    check_solver(report, failure)
                elif choice == "exact_table":
                    check_exact_table(report, failure)
                else:
                    check_objective(report, failure)
            except AssertionError as exc:
                sys.stderr.write(
                    f"FAIL: failure injection {choice!r}: {exc}\n"
                    f"command: {command}\n"
                    f"returncode: {proc.returncode}\n"
                    f"stdout:\n"
                    f"{proc.stdout.decode('utf-8', 'replace')}\n"
                    f"stderr:\n"
                    f"{proc.stderr.decode('utf-8', 'replace')}\n"
                )
                raise
    print(
        "ok: solver, exact-table and objective failures exited 1 with "
        "failure reports"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
