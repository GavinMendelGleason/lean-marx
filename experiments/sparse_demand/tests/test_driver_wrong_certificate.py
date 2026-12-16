#!/usr/bin/env python3
"""An injected wrong certificate makes --check exit 1 with a failure report."""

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

GAP_NAMES = (
    "max_duality_gap_relative",
    "max_objective_gap",
)

INJECTION_CHECKS = {
    "primal_feasibility": "x_nonnegative",
    "dual_feasibility": "dual_feasible",
    "duality_gap": "duality_gap",
}

CHOICES = ("primal_feasibility", "dual_feasibility", "duality_gap")

REPEAT_CHOICE = "duality_gap"

EXPECTED_CASE_ID = "binary-n3-k1-S0"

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
    if "failure_injection" in report:
        lines.append(f"failure injection: {report['failure_injection']}")
    lines.append("maximum violations:")
    for name in CHECK_NAMES:
        entry = report["max_violations"][name]
        lines.append(
            f"  {name}: {format_number(entry['value'])} "
            f"(case {entry['case_id']})"
        )
    lines.append("maximum gaps:")
    for name in GAP_NAMES:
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


def check_run(
    choice,
    proc,
    report_path,
    report_text_path,
    failure_path,
    expected_failure_path_str,
):
    relevant_check = INJECTION_CHECKS[choice]
    assert proc.returncode == 1, (
        f"driver --check exited with {proc.returncode}, expected 1"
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
    report_text = report_text_bytes.decode("utf-8")

    assert report.get("status") == "fail", (
        f"JSON report status is {report.get('status')!r}"
    )
    assert report.get("injection") == choice, (
        f"JSON report injection is {report.get('injection')!r}, "
        f"expected {choice!r}"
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
    assert failure.get("failed_case_ids") == [EXPECTED_CASE_ID], (
        f"failure failed_case_ids is {failure.get('failed_case_ids')!r}, "
        f"expected {[EXPECTED_CASE_ID]!r}"
    )
    assert failure.get("injection") == choice, (
        f"failure report injection is {failure.get('injection')!r}, "
        f"expected {choice!r}"
    )
    assert failure.get("seed") is None, (
        f"failure report seed is {failure.get('seed')!r}, expected None"
    )
    assert failure.get("seed_note") == (
        "deterministic enumeration; no random sampling"
    ), f"failure report seed_note is {failure.get('seed_note')!r}"
    assert failure.get("tolerances") == report.get("tolerances"), (
        "failure report tolerances do not equal the JSON report tolerances"
    )
    assert failure.get("solver") == report.get("solver"), (
        "failure report solver metadata does not equal the JSON report"
    )

    solver = report.get("solver")
    assert isinstance(solver, dict), (
        f"solver is not a JSON object: {solver!r}"
    )
    for field in ("scipy_version", "numpy_version", "solver_version"):
        value = solver.get(field)
        assert isinstance(value, str) and value.strip() != "", (
            f"solver.{field} is not a nonempty string: {value!r}"
        )
    assert solver["scipy_version"] in solver["solver_version"], (
        f"solver_version {solver['solver_version']!r} does not include "
        f"scipy version {solver['scipy_version']!r}"
    )
    assert solver["numpy_version"] in solver["solver_version"], (
        f"solver_version {solver['solver_version']!r} does not include "
        f"numpy version {solver['numpy_version']!r}"
    )

    tolerances = report.get("tolerances")
    assert isinstance(tolerances, dict), (
        f"tolerances is not a JSON object: {tolerances!r}"
    )
    abs_tol = tolerances.get("abs")
    rel_tol = tolerances.get("rel")
    assert is_number(abs_tol), (
        f"absolute tolerance is not numeric: {abs_tol!r}"
    )
    assert is_number(rel_tol), (
        f"relative tolerance is not numeric: {rel_tol!r}"
    )

    counts = report.get("counts")
    assert isinstance(counts, dict), (
        f"JSON report counts is not a JSON object: {counts!r}"
    )
    expected_counts = {
        "failed_cases": 1,
        "total_cases": 3181,
        "binary_pairs_checked": 3045,
        "binary_pairs_passed": 3044,
        "general_cases_checked": 132,
        "general_cases_passed": 132,
        "exact_certificate_rows": 4,
        "exact_rows_passed": 4,
    }
    for field, expected in expected_counts.items():
        observed = counts.get(field)
        assert observed == expected, (
            f"JSON report counts.{field} is {observed!r}, "
            f"expected {expected}"
        )

    smallest = failure.get("smallest_failing_case")
    assert isinstance(smallest, dict), (
        f"smallest_failing_case is not a JSON object: {smallest!r}"
    )
    assert smallest.get("suite") == "binary", (
        f"smallest failing suite is {smallest.get('suite')!r}, "
        f"expected 'binary'"
    )
    assert smallest.get("case_id") == EXPECTED_CASE_ID, (
        f"smallest failing case_id is {smallest.get('case_id')!r}, "
        f"expected {EXPECTED_CASE_ID!r}"
    )
    n = smallest.get("n")
    k = smallest.get("k")
    assert n == 3, f"smallest failing n is {n!r}, expected 3"
    assert k == 1, f"smallest failing k is {k!r}, expected 1"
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
    labour = matrices["labour"]

    witnesses = smallest.get("witnesses")
    assert isinstance(witnesses, dict), (
        f"witnesses is not a JSON object: {witnesses!r}"
    )
    primal_x = witnesses.get("primal_x")
    assert isinstance(primal_x, list) and len(primal_x) == len(labour), (
        f"witnesses.primal_x is not a list of length {len(labour)}: "
        f"{primal_x!r}"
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
    primal_value = sum(
        coefficient * coordinate
        for coefficient, coordinate in zip(labour, primal_x)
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
    objective_gap = smallest.get("objective_gap")
    assert is_number(objective_gap), (
        f"objective_gap is not numeric: {objective_gap!r}"
    )
    expected_gap = abs(primal_value - dual_value)
    assert math.isclose(
        objective_gap,
        expected_gap,
        rel_tol=1e-12,
        abs_tol=1e-9,
    ), (
        f"objective_gap {objective_gap!r} does not match "
        f"abs(primal_value - dual_value) = {expected_gap!r}"
    )
    expected_objective = float(min(k, len(subset)))
    assert smallest.get("expected_objective") == expected_objective, (
        f"expected_objective is {smallest.get('expected_objective')!r}, "
        f"expected {expected_objective!r}"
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
        assert status_entry.get("success") is True, (
            f"solver_status.{role}.success is "
            f"{status_entry.get('success')!r}, expected True"
        )
        status_value = status_entry.get("status")
        assert isinstance(status_value, int) and not isinstance(
            status_value, bool
        ), f"solver_status.{role}.status is not an integer: {status_value!r}"
        message = status_entry.get("message")
        assert isinstance(message, str) and message.strip() != "", (
            f"solver_status.{role}.message is not a nonempty string: "
            f"{message!r}"
        )

    residuals = smallest.get("residuals")
    assert isinstance(residuals, dict), (
        f"residuals is not a JSON object: {residuals!r}"
    )
    assert set(residuals.keys()) == set(CHECK_NAMES), (
        f"residuals keys are {sorted(residuals.keys())!r}, "
        f"expected {sorted(CHECK_NAMES)!r}"
    )
    computed_failed = []
    for name in CHECK_NAMES:
        entry = residuals[name]
        assert isinstance(entry, dict), (
            f"residuals[{name!r}] is not a JSON object: {entry!r}"
        )
        violation = entry.get("violation")
        scale = entry.get("scale")
        tolerance = entry.get("tolerance")
        passed = entry.get("passed")
        assert is_number(violation) and violation >= 0, (
            f"residuals[{name!r}].violation is not a nonnegative number: "
            f"{violation!r}"
        )
        assert is_number(scale), (
            f"residuals[{name!r}].scale is not numeric: {scale!r}"
        )
        assert is_number(tolerance), (
            f"residuals[{name!r}].tolerance is not numeric: {tolerance!r}"
        )
        assert isinstance(passed, bool), (
            f"residuals[{name!r}].passed is not boolean: {passed!r}"
        )
        assert passed == (violation <= tolerance), (
            f"residuals[{name!r}].passed is {passed!r}, but violation "
            f"{violation!r} <= tolerance {tolerance!r} is "
            f"{violation <= tolerance}"
        )
        expected_tolerance = abs_tol + rel_tol * scale
        assert math.isclose(
            tolerance,
            expected_tolerance,
            rel_tol=1e-12,
            abs_tol=1e-12,
        ), (
            f"residuals[{name!r}].tolerance is {tolerance!r}, expected "
            f"abs + rel * scale = {expected_tolerance!r}"
        )
        if not passed:
            computed_failed.append(name)
    failed_checks = smallest.get("failed_checks")
    assert failed_checks == computed_failed, (
        f"failed_checks is {failed_checks!r}, expected "
        f"{computed_failed!r}"
    )
    assert relevant_check in computed_failed, (
        f"failed_checks {computed_failed!r} does not contain "
        f"{relevant_check!r}"
    )
    relevant_residual = residuals[relevant_check]
    assert relevant_residual["violation"] > relevant_residual["tolerance"], (
        f"residual {relevant_check!r} violation "
        f"{relevant_residual['violation']!r} is not greater than "
        f"tolerance {relevant_residual['tolerance']!r}"
    )
    if choice == "primal_feasibility":
        assert primal_x[0] == -1.0, (
            f"primal_feasibility primal_x[0] is {primal_x[0]!r}, "
            f"expected -1.0"
        )
        for name in (
            "x_nonnegative",
            "primal_feasible",
            "primal_objective_vs_expected",
            "duality_gap",
        ):
            assert name in failed_checks, (
                f"failed_checks {failed_checks!r} does not contain {name!r}"
            )
    elif choice == "dual_feasibility":
        assert dual_p[0] == 10.0, (
            f"dual_feasibility dual_p[0] is {dual_p[0]!r}, "
            f"expected 10.0"
        )
    elif choice == "duality_gap":
        assert "duality_gap" in failed_checks, (
            f"failed_checks {failed_checks!r} does not contain "
            f"'duality_gap'"
        )

    summary = report.get("smallest_failing_case")
    assert isinstance(summary, dict), (
        f"JSON report smallest_failing_case is not a JSON object: "
        f"{summary!r}"
    )
    for field in ("suite", "case_id", "n", "k", "failed_checks"):
        assert summary.get(field) == smallest.get(field), (
            f"JSON report smallest_failing_case.{field} is "
            f"{summary.get(field)!r}, failure report has "
            f"{smallest.get(field)!r}"
        )
    assert report.get("failure_report_path") == expected_failure_path_str, (
        f"JSON report failure_report_path is "
        f"{report.get('failure_report_path')!r}, expected "
        f"{expected_failure_path_str!r}"
    )

    audit_timestamp_free(report)
    audit_timestamp_free(failure)
    assert report.get("seed") is None, (
        f"JSON report seed is {report.get('seed')!r}, expected None"
    )
    assert failure.get("seed") is None, (
        f"failure report seed is {failure.get('seed')!r}, expected None"
    )
    report_raw_text = report_path.read_text(encoding="utf-8")
    failure_raw_text = failure_path.read_text(encoding="utf-8")
    assert ISO_DATETIME_RE.search(report_raw_text) is None, (
        "JSON report contains an ISO datetime"
    )
    assert ISO_DATETIME_RE.search(failure_raw_text) is None, (
        "failure report contains an ISO datetime"
    )

    expected_text = expected_human_report(report).encode("utf-8")
    assert report_text_bytes == proc.stdout == expected_text, (
        "human report file or stdout does not match the expected text "
        "built from the JSON report"
    )
    assert ISO_DATETIME_RE.search(report_text) is None, (
        "human report contains an ISO datetime"
    )

    assert report.get("failure_injection") == "none", (
        f"JSON report failure_injection is "
        f"{report.get('failure_injection')!r}, expected 'none'"
    )
    assert failure.get("failure_injection") == "none", (
        f"failure report failure_injection is "
        f"{failure.get('failure_injection')!r}, expected 'none'"
    )
    evaluated_case_ids = report.get("evaluated_case_ids")
    assert isinstance(evaluated_case_ids, list) and len(
        evaluated_case_ids
    ) == 3181, (
        "JSON report evaluated_case_ids is not a list of length 3181: "
        f"{type(evaluated_case_ids).__name__} "
        f"length {len(evaluated_case_ids) if isinstance(evaluated_case_ids, list) else None}"
    )


def build_command(
    driver,
    choice,
    report_path,
    report_text_path,
    failure_path,
):
    command = [
        sys.executable,
        str(driver),
        "--check",
        "--inject-wrong-certificate",
        choice,
        "--json",
        str(report_path),
        "--report",
        str(report_text_path),
    ]
    if failure_path is not None:
        command.extend(["--failure-report", str(failure_path)])
    return command


def report_failure(label, command, proc, exc):
    sys.stderr.write(
        f"FAIL: {label}: {exc}\n"
        f"command: {command}\n"
        f"returncode: {proc.returncode}\n"
        f"stdout:\n{proc.stdout.decode('utf-8', 'replace')}\n"
        f"stderr:\n{proc.stderr.decode('utf-8', 'replace')}\n"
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
            if choice == "primal_feasibility":
                failure_path = case_dir / "sparse_demand_failure.json"
                failure_arg = None
                expected_failure_path_str = "sparse_demand_failure.json"
            else:
                failure_path = case_dir / "failure.json"
                failure_arg = failure_path
                expected_failure_path_str = str(failure_path)
            command = build_command(
                driver,
                choice,
                report_path,
                report_text_path,
                failure_arg,
            )
            proc = subprocess.run(
                command,
                cwd=case_dir,
                capture_output=True,
            )
            try:
                check_run(
                    choice,
                    proc,
                    report_path,
                    report_text_path,
                    failure_path,
                    expected_failure_path_str,
                )
            except AssertionError as exc:
                report_failure(choice, command, proc, exc)
                raise
            if choice == REPEAT_CHOICE:
                failure_bytes = failure_path.read_bytes()
                report_bytes = report_path.read_bytes()
                report_text_bytes = report_text_path.read_bytes()
                stdout_bytes = proc.stdout
                repeat_proc = subprocess.run(
                    command,
                    cwd=case_dir,
                    capture_output=True,
                )
                try:
                    check_run(
                        choice,
                        repeat_proc,
                        report_path,
                        report_text_path,
                        failure_path,
                        expected_failure_path_str,
                    )
                    assert failure_path.read_bytes() == failure_bytes, (
                        "repeated run produced different failure report bytes"
                    )
                    assert report_path.read_bytes() == report_bytes, (
                        "repeated run produced different JSON report bytes"
                    )
                    assert report_text_path.read_bytes() == report_text_bytes, (
                        "repeated run produced different human report bytes"
                    )
                    assert repeat_proc.stdout == stdout_bytes, (
                        "repeated run produced different stdout bytes"
                    )
                except AssertionError as exc:
                    report_failure(
                        f"{choice} repeat",
                        command,
                        repeat_proc,
                        exc,
                    )
                    raise
    print(
        "ok: all wrong-certificate injections exited 1 with a deterministic "
        "failure report"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
