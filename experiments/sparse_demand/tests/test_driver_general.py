#!/usr/bin/env python3
"""A clean --check run reports all 132 general demand cases passing."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

GENERAL_DEMAND_KINDS = ("unequal", "fractional", "zero", "tie")
EXPECTED_GENERAL_CASES = 4 * sum(n for n in range(3, 9))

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
    assert EXPECTED_GENERAL_CASES == 132, (
        f"general case count is {EXPECTED_GENERAL_CASES}, expected 132"
    )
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
                assert observed == EXPECTED_GENERAL_CASES, (
                    f"{field} is {observed!r}, "
                    f"expected {EXPECTED_GENERAL_CASES}"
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
            assert isinstance(abs_tol, (int, float)) and not isinstance(
                abs_tol, bool
            ), f"absolute tolerance is not a number: {abs_tol!r}"
            assert isinstance(rel_tol, (int, float)) and not isinstance(
                rel_tol, bool
            ), f"relative tolerance is not a number: {rel_tol!r}"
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
        f"ok: {EXPECTED_GENERAL_CASES} general cases checked and passed"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
