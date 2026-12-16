#!/usr/bin/env python3
"""Injected irredundancy failure exits 1 and saves the smallest failing case."""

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
C_VALUES = (
    Fraction(0),
    Fraction(1, 4),
    Fraction(1, 2),
    Fraction(1),
)
SMALLEST_CASE_ID = "balanced-n2-c0"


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


def rational_rank(matrix, column_count):
    rows = [[Fraction(value) for value in row] for row in matrix]
    rank = 0
    for column in range(column_count):
        pivot = None
        for index in range(rank, len(rows)):
            if rows[index][column] != 0:
                pivot = index
                break
        if pivot is None:
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        pivot_value = rows[rank][column]
        rows[rank] = [entry / pivot_value for entry in rows[rank]]
        for index in range(len(rows)):
            if index == rank:
                continue
            factor = rows[index][column]
            if factor == 0:
                continue
            rows[index] = [
                left - factor * right
                for left, right in zip(rows[index], rows[rank])
            ]
        rank += 1
        if rank == len(rows):
            break
    return rank


def main():
    repo_root = Path(__file__).resolve().parents[3]
    driver = (
        repo_root / "experiments" / "hidden_intermediates" / "driver.py"
    )
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        report_path = root / "report.json"
        failure_path = root / "failure.json"
        command = [
            sys.executable,
            str(driver),
            "--check",
            "--inject-wrong-facet",
            "irredundancy",
            "--json",
            str(report_path),
            "--failure-report",
            str(failure_path),
        ]
        proc = subprocess.run(
            command,
            cwd=repo_root,
            capture_output=True,
        )
        assert proc.returncode == 1, (
            f"irredundancy injection exited with {proc.returncode}, expected 1\n"
            f"{describe(command, proc)}"
        )
        assert report_path.exists(), (
            f"--json wrote no report at {report_path}\n"
            f"{describe(command, proc)}"
        )
        assert failure_path.exists(), (
            f"--failure-report wrote no file at {failure_path}\n"
            f"{describe(command, proc)}"
        )
        report = json.loads(report_path.read_text(encoding="utf-8"))
        failure = json.loads(failure_path.read_text(encoding="utf-8"))
        assert report.get("status") == "fail", (
            f"report status is {report.get('status')!r}, expected 'fail'"
        )
        assert report.get("injection") == "irredundancy", (
            f"report injection is {report.get('injection')!r}"
        )
        assert report.get("failure_report_path") == str(failure_path), (
            "report failure_report_path "
            f"{report.get('failure_report_path')!r} does not match "
            f"{str(failure_path)!r}"
        )
        cases = report.get("cases")
        assert isinstance(cases, list), "report cases is not a list"
        assert len(cases) == 112, (
            f"report contains {len(cases)} cases, expected 112 evaluated cases"
        )
        observed_keys = {
            (
                case.get("shape"),
                case.get("n"),
                parse_fraction(case.get("c"), "case c"),
            )
            for case in cases
        }
        expected_keys = {
            (shape, n, cost)
            for n in N_VALUES
            for shape in SHAPES
            for cost in C_VALUES
        }
        assert observed_keys == expected_keys, (
            "evaluated cases do not cover the full grid"
        )
        counts = report.get("counts", {})
        assert counts.get("cases_total") == 112, (
            f"counts cases_total is {counts.get('cases_total')!r}"
        )
        assert (
            counts.get("cases_passed", 0) + counts.get("cases_failed", 0)
            == 112
        ), "counts do not account for all 112 evaluated cases"

        smallest = failure.get("smallest_failing_case")
        assert isinstance(smallest, dict), (
            "failure report has no smallest_failing_case object"
        )
        assert smallest.get("case_id") == SMALLEST_CASE_ID, (
            f"failure smallest case is {smallest.get('case_id')!r}, "
            f"expected {SMALLEST_CASE_ID!r}"
        )
        assert report.get("smallest_failing_case") == smallest, (
            "report and failure report disagree on smallest_failing_case"
        )
        failed_checks = smallest.get("failed_checks")
        assert isinstance(failed_checks, list), (
            "smallest failing case failed_checks is not a list"
        )
        assert "facet_irredundancy" in failed_checks, (
            f"failed_checks {failed_checks!r} does not include "
            "facet_irredundancy"
        )
        failed_ids = failure.get("failed_case_ids")
        assert isinstance(failed_ids, list), (
            "failure report failed_case_ids is not a list"
        )
        assert SMALLEST_CASE_ID in failed_ids, (
            f"failed_case_ids {failed_ids!r} omits {SMALLEST_CASE_ID!r}"
        )

        facets = smallest.get("upper_facets")
        assert isinstance(facets, list) and facets, (
            "smallest failing case has no facet records"
        )
        n = smallest["n"]
        corrupted = [
            facet
            for facet in facets
            if isinstance(facet.get("tight_points"), list)
            and len(facet["tight_points"]) == n
            and rational_rank(
                [
                    [
                        parse_fraction(a, "left")
                        - parse_fraction(b, "right")
                        for a, b in zip(
                            point["final"],
                            facet["tight_points"][0]["final"],
                        )
                    ]
                    for point in facet["tight_points"][1:]
                ],
                n,
            )
            == 0
        ]
        assert corrupted, (
            "failure record does not contain the corrupted facet with "
            "degenerate tight point span"
        )
        for facet in facets:
            assert isinstance(facet.get("validity", {}).get("multipliers"), list), (
                "facet record is missing dual certificate multipliers"
            )
            assert isinstance(facet.get("tight_points"), list), (
                "facet record is missing tight point certificates"
            )
    print(
        "ok: irredundancy injection exited 1 and saved balanced-n2-c0 "
        "with facet_irredundancy"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
