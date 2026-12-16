#!/usr/bin/env python3
"""An injected wrong certificate makes --check exit 1 with a failure report."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

INJECTION_CHECKS = {
    "primal_feasibility": "x_nonnegative",
    "dual_feasibility": "dual_feasible",
    "duality_gap": "duality_gap",
}

REPEAT_CHOICE = "duality_gap"

EXPECTED_CASE_ID = "binary-n3-k1-S0"


def parse_json(path, label):
    assert path.is_file(), f"{label} was not written to {path}"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise AssertionError(
            f"{label} at {path} is not valid JSON: {exc}"
        ) from exc


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def check_run(choice, proc, report_path, failure_path):
    relevant_check = INJECTION_CHECKS[choice]
    assert proc.returncode == 1, (
        f"driver --check exited with {proc.returncode}, expected 1"
    )

    failure = parse_json(failure_path, "failure report")
    assert failure.get("status") == "fail", (
        f"failure report status is {failure.get('status')!r}"
    )
    failure_count = failure.get("failure_count")
    assert isinstance(failure_count, int) and not isinstance(
        failure_count, bool
    ) and failure_count >= 1, (
        f"failure_count is {failure_count!r}, expected >= 1"
    )

    smallest = failure.get("smallest_failing_case")
    assert isinstance(smallest, dict), (
        f"smallest_failing_case is not a JSON object: {smallest!r}"
    )
    assert smallest.get("case_id") == EXPECTED_CASE_ID, (
        f"smallest failing case_id is {smallest.get('case_id')!r}, "
        f"expected {EXPECTED_CASE_ID!r}"
    )
    assert smallest.get("n") == 3, (
        f"smallest failing n is {smallest.get('n')!r}, expected 3"
    )
    assert smallest.get("k") == 1, (
        f"smallest failing k is {smallest.get('k')!r}, expected 1"
    )
    assert smallest.get("suite") == "binary", (
        f"smallest failing suite is {smallest.get('suite')!r}, "
        f"expected 'binary'"
    )

    matrices = smallest.get("matrices")
    assert isinstance(matrices, dict), (
        f"matrices is not a JSON object: {matrices!r}"
    )
    matrix = matrices.get("M")
    assert isinstance(matrix, list) and len(matrix) == 3, (
        f"matrices.M shape is not 3 rows: {matrix!r}"
    )
    for row in matrix:
        assert isinstance(row, list) and len(row) == 4, (
            f"matrices.M row is not length 4: {row!r}"
        )
    labour = matrices.get("labour")
    assert isinstance(labour, list) and len(labour) == 4, (
        f"matrices.labour is not length 4: {labour!r}"
    )

    witnesses = smallest.get("witnesses")
    assert isinstance(witnesses, dict), (
        f"witnesses is not a JSON object: {witnesses!r}"
    )
    primal_x = witnesses.get("primal_x")
    assert isinstance(primal_x, list) and len(primal_x) == 4, (
        f"witnesses.primal_x is not a non-null list of length 4: {primal_x!r}"
    )
    dual_p = witnesses.get("dual_p")
    assert isinstance(dual_p, list) and len(dual_p) == 3, (
        f"witnesses.dual_p is not a non-null list of length 3: {dual_p!r}"
    )

    solver = failure.get("solver")
    assert isinstance(solver, dict), (
        f"solver is not a JSON object: {solver!r}"
    )
    scipy_version = solver.get("scipy_version")
    numpy_version = solver.get("numpy_version")
    solver_version = solver.get("solver_version")
    assert isinstance(scipy_version, str) and scipy_version.strip() != "", (
        f"solver.scipy_version is not a nonempty string: {scipy_version!r}"
    )
    assert isinstance(numpy_version, str) and numpy_version.strip() != "", (
        f"solver.numpy_version is not a nonempty string: {numpy_version!r}"
    )
    assert isinstance(solver_version, str) and solver_version.strip() != "", (
        f"solver.solver_version is not a nonempty string: {solver_version!r}"
    )
    assert scipy_version in solver_version, (
        f"solver_version {solver_version!r} does not include scipy version "
        f"{scipy_version!r}"
    )
    assert numpy_version in solver_version, (
        f"solver_version {solver_version!r} does not include numpy version "
        f"{numpy_version!r}"
    )

    residuals = smallest.get("residuals")
    assert isinstance(residuals, dict), (
        f"residuals is not a JSON object: {residuals!r}"
    )
    residual = residuals.get(relevant_check)
    assert isinstance(residual, dict), (
        f"residuals missing check {relevant_check!r}: {residuals!r}"
    )
    violation = residual.get("violation")
    tolerance = residual.get("tolerance")
    assert is_number(violation), (
        f"residual {relevant_check!r} violation is not a number: "
        f"{violation!r}"
    )
    assert is_number(tolerance), (
        f"residual {relevant_check!r} tolerance is not a number: "
        f"{tolerance!r}"
    )
    assert violation > tolerance, (
        f"residual {relevant_check!r} violation {violation!r} is not greater "
        f"than tolerance {tolerance!r}"
    )

    failed_checks = smallest.get("failed_checks")
    assert isinstance(failed_checks, list), (
        f"failed_checks is not a list: {failed_checks!r}"
    )
    assert relevant_check in failed_checks, (
        f"failed_checks {failed_checks!r} does not contain "
        f"{relevant_check!r}"
    )

    report = parse_json(report_path, "JSON report")
    assert report.get("status") == "fail", (
        f"JSON report status is {report.get('status')!r}"
    )
    counts = report.get("counts")
    assert isinstance(counts, dict), (
        f"JSON report counts is not a JSON object: {counts!r}"
    )
    failed_cases = counts.get("failed_cases")
    assert isinstance(failed_cases, int) and not isinstance(
        failed_cases, bool
    ) and failed_cases >= 1, (
        f"JSON report counts.failed_cases is {failed_cases!r}, expected >= 1"
    )


def run_command(choice, driver, repo_root, report_path, failure_path):
    return [
        sys.executable,
        str(driver),
        "--check",
        "--inject-wrong-certificate",
        choice,
        "--json",
        str(report_path),
        "--failure-report",
        str(failure_path),
    ]


def invoke(command, repo_root):
    return subprocess.run(
        command,
        cwd=repo_root,
        capture_output=True,
        text=True,
    )


def report_failure(choice, command, proc, exc):
    sys.stderr.write(
        f"FAIL: injection {choice!r}: {exc}\n"
        f"command: {command}\n"
        f"returncode: {proc.returncode}\n"
        f"stdout:\n{proc.stdout}\n"
        f"stderr:\n{proc.stderr}\n"
    )


def main():
    repo_root = Path(__file__).resolve().parents[3]
    driver = repo_root / "experiments" / "sparse_demand" / "driver.py"
    with tempfile.TemporaryDirectory() as temp_dir:
        output_root = Path(temp_dir)
        repeat_failure_bytes = None
        repeat_report_bytes = None
        for choice in INJECTION_CHECKS:
            case_dir = output_root / choice
            case_dir.mkdir()
            report_path = case_dir / "report.json"
            failure_path = case_dir / "failure.json"
            command = run_command(
                choice, driver, repo_root, report_path, failure_path
            )
            proc = invoke(command, repo_root)
            try:
                check_run(choice, proc, report_path, failure_path)
            except AssertionError as exc:
                report_failure(choice, command, proc, exc)
                raise
            if choice == REPEAT_CHOICE:
                repeat_failure_bytes = failure_path.read_bytes()
                repeat_report_bytes = report_path.read_bytes()
                repeat_command = run_command(
                    choice, driver, repo_root, report_path, failure_path
                )
                repeat_proc = invoke(repeat_command, repo_root)
                try:
                    check_run(choice, repeat_proc, report_path, failure_path)
                    assert failure_path.read_bytes() == repeat_failure_bytes, (
                        "repeated run produced different failure report bytes"
                    )
                    assert report_path.read_bytes() == repeat_report_bytes, (
                        "repeated run produced different JSON report bytes"
                    )
                except AssertionError as exc:
                    report_failure(
                        choice, repeat_command, repeat_proc, exc
                    )
                    raise
    print(
        "ok: all wrong-certificate injections exited 1 with a deterministic "
        "failure report"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
