#!/usr/bin/env python3
"""Zero-cost runs reproduce the capped cube for every tree and cyclic shape."""

import json
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path


SHAPES = (
    "balanced",
    "caterpillar",
    "cyclic-balanced",
    "cyclic-caterpillar",
)
N_VALUES = tuple(range(2, 9))


def describe(command, proc):
    return (
        f"command: {command}\n"
        f"returncode: {proc.returncode}\n"
        f"stdout:\n{proc.stdout.decode('utf-8', 'replace')}\n"
        f"stderr:\n{proc.stderr.decode('utf-8', 'replace')}\n"
    )


def parse_fraction(value, label):
    assert isinstance(value, (str, int)) and not isinstance(value, bool), (
        f"{label} is not a rational token: {value!r}"
    )
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise AssertionError(
            f"{label} is not a rational: {value!r}"
        ) from exc


def normalized_facet(facet, label):
    normal = facet["normal"]
    assert isinstance(normal, list) and normal, (
        f"{label} normal must be a non-empty list: {normal!r}"
    )
    normal_tuple = tuple(
        parse_fraction(value, f"{label} normal entry")
        for value in normal
    )
    bound = parse_fraction(facet["bound"], f"{label} bound")
    return normal_tuple, bound


def main():
    repo_root = Path(__file__).resolve().parents[3]
    driver = (
        repo_root / "experiments" / "hidden_intermediates" / "driver.py"
    )
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        report_path = root / "report.json"
        command = [
            sys.executable,
            str(driver),
            "--check",
            "--json",
            str(report_path),
        ]
        proc = subprocess.run(
            command,
            cwd=repo_root,
            capture_output=True,
        )
        assert proc.returncode == 0, (
            f"--check exited with {proc.returncode}, expected 0\n"
            f"{describe(command, proc)}"
        )
        assert report_path.exists(), (
            f"--json wrote no report at {report_path}\n"
            f"{describe(command, proc)}"
        )
        report = json.loads(report_path.read_text(encoding="utf-8"))
        assert report.get("status") == "pass", (
            f"report status is {report.get('status')!r}, expected 'pass'"
        )
        cases = report.get("cases")
        assert isinstance(cases, list), (
            f"report cases is not a list: {type(cases).__name__}"
        )
        all_ids = [case.get("case_id") for case in cases]
        assert len(all_ids) == len(set(all_ids)), (
            "case ids are not unique in the report"
        )
        expected_zero_ids = {
            f"{shape}-n{n}-c0": (shape, n)
            for n in N_VALUES
            for shape in SHAPES
        }
        zero_cost_cases = [
            case
            for case in cases
            if parse_fraction(case.get("c"), "case c") == 0
        ]
        observed_zero_ids = [case["case_id"] for case in zero_cost_cases]
        assert len(observed_zero_ids) == len(set(observed_zero_ids)), (
            "zero-cost case ids repeat in the report"
        )
        assert set(observed_zero_ids) == set(expected_zero_ids), (
            "zero-cost cases do not cover every shape and n exactly once; "
            f"missing={sorted(set(expected_zero_ids) - set(observed_zero_ids))} "
            f"extra={sorted(set(observed_zero_ids) - set(expected_zero_ids))}"
        )
        for case in zero_cost_cases:
            shape, n = expected_zero_ids[case["case_id"]]
            assert case.get("shape") == shape and case.get("n") == n, (
                f"case {case['case_id']} identifies shape={case.get('shape')!r} "
                f"n={case.get('n')!r}, expected shape={shape!r} n={n!r}"
            )
            facets = case.get("upper_facets")
            assert isinstance(facets, list), (
                f"case {case['case_id']} upper_facets is not a list"
            )
            label = f"case {case['case_id']}"
            parsed = [normalized_facet(facet, label) for facet in facets]
            expected_facet = ((Fraction(1),) * n, Fraction(1))
            assert len(parsed) == 1 and parsed[0] == expected_facet, (
                f"{label} upper facets are {parsed!r}, "
                f"expected only {expected_facet!r}"
            )
            assert case.get("min_sufficient_order") == n, (
                f"{label} min_sufficient_order is "
                f"{case.get('min_sufficient_order')!r}, expected {n}"
            )
    print(
        "ok: every zero-cost case reports the capped cube and min order n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
