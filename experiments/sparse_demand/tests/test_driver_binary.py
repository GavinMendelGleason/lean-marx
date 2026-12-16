#!/usr/bin/env python3
"""A clean --check run reports all 3,045 binary Economy II pairs passing."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

EXPECTED_BINARY_PAIRS = 3045

EXPECTED_VIOLATION_KEYS = (
    "x_nonnegative",
    "p_nonnegative",
    "primal_feasible",
    "dual_feasible",
    "duality_gap",
    "primal_objective_vs_expected",
    "dual_objective_vs_expected",
)

EXPECTED_GAP_KEYS = (
    "max_duality_gap_relative",
    "max_objective_gap",
)


def check_bounds(entries, expected_keys, label, abs_tol, rel_tol):
    for key in expected_keys:
        assert key in entries, f"missing {label} entry {key!r}"
    for key, entry in entries.items():
        assert isinstance(entry, dict), (
            f"{label} entry {key!r} is not a JSON object"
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
            assert counts.get("binary_pairs_checked") == EXPECTED_BINARY_PAIRS, (
                f"binary_pairs_checked is "
                f"{counts.get('binary_pairs_checked')!r}, "
                f"expected {EXPECTED_BINARY_PAIRS}"
            )
            assert counts.get("binary_pairs") == EXPECTED_BINARY_PAIRS, (
                f"binary_pairs is {counts.get('binary_pairs')!r}, "
                f"expected {EXPECTED_BINARY_PAIRS}"
            )
            assert counts.get("binary_pairs_passed") == EXPECTED_BINARY_PAIRS, (
                f"binary_pairs_passed is "
                f"{counts.get('binary_pairs_passed')!r}, "
                f"expected {EXPECTED_BINARY_PAIRS}"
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
            assert isinstance(abs_tol, (int, float)), (
                f"absolute tolerance is not a number: {abs_tol!r}"
            )
            assert isinstance(rel_tol, (int, float)), (
                f"relative tolerance is not a number: {rel_tol!r}"
            )
            check_bounds(
                report.get("max_violations", {}),
                EXPECTED_VIOLATION_KEYS,
                "max_violations",
                abs_tol,
                rel_tol,
            )
            check_bounds(
                report.get("max_gaps", {}),
                EXPECTED_GAP_KEYS,
                "max_gaps",
                abs_tol,
                rel_tol,
            )
            solver = report.get("solver", {})
            for field in ("scipy_version", "numpy_version"):
                version = solver.get(field)
                assert isinstance(version, str) and version.strip() != "", (
                    f"solver field {field!r} is not a nonempty string: "
                    f"{version!r}"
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
        f"ok: {EXPECTED_BINARY_PAIRS} binary pairs checked and passed, "
        f"scipy {solver['scipy_version']}, numpy {solver['numpy_version']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
