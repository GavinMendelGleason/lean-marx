#!/usr/bin/env python3
"""Every reported upper facet carries exact primal and dual certificates."""

import json
import subprocess
import sys
import tempfile
from fractions import Fraction
from math import gcd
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


def check_case(case):
    case_id = case["case_id"]
    n = case["n"]
    assert isinstance(n, int) and not isinstance(n, bool), (
        f"{case_id}: n is not an integer: {n!r}"
    )
    economy = case["economy"]
    goods = economy["goods"]
    total = len(goods)
    final_indices = economy["final_indices"]
    intermediate_indices = economy["intermediate_indices"]
    assert len(final_indices) == n and len(intermediate_indices) == total - n, (
        f"{case_id}: final/intermediate index counts do not match goods"
    )
    assert sorted(final_indices) == list(range(n)), (
        f"{case_id}: final indices are {final_indices!r}"
    )
    assert sorted(intermediate_indices) == list(range(n, total)), (
        f"{case_id}: intermediate indices are {intermediate_indices!r}"
    )
    constraints = []
    for position, raw in enumerate(economy["constraints"]):
        coefficients = [
            parse_fraction(value, f"{case_id} constraint {position} coeff")
            for value in raw["coefficients"]
        ]
        assert len(coefficients) == total, (
            f"{case_id}: constraint {position} has {len(coefficients)} "
            f"coefficients, expected {total}"
        )
        rhs = parse_fraction(
            raw["rhs"], f"{case_id} constraint {position} rhs"
        )
        constraints.append((coefficients, rhs))
    assert constraints, f"{case_id}: economy has no constraints"
    facets = case["upper_facets"]
    assert isinstance(facets, list) and facets, (
        f"{case_id}: upper_facets must be a non-empty list"
    )
    for facet_index, facet in enumerate(facets):
        label = f"{case_id} facet {facet_index}"
        normal_raw = facet["normal"]
        assert isinstance(normal_raw, list) and len(normal_raw) == n, (
            f"{label}: normal length does not match n={n}"
        )
        assert all(
            isinstance(value, int) and not isinstance(value, bool)
            for value in normal_raw
        ), f"{label}: normal contains a non-integer"
        assert all(value >= 0 for value in normal_raw), (
            f"{label}: normal has a negative entry: {normal_raw!r}"
        )
        assert any(value > 0 for value in normal_raw), (
            f"{label}: normal is zero"
        )
        divisor = 0
        for value in normal_raw:
            divisor = gcd(divisor, abs(value))
        assert divisor == 1, (
            f"{label}: normal {normal_raw!r} is not primitive (gcd {divisor})"
        )
        normal = [Fraction(value) for value in normal_raw]
        bound = parse_fraction(facet["bound"], f"{label} bound")

        multipliers_raw = facet["validity"]["multipliers"]
        assert len(multipliers_raw) == len(constraints), (
            f"{label}: {len(multipliers_raw)} multipliers for "
            f"{len(constraints)} constraints"
        )
        multipliers = [
            parse_fraction(value, f"{label} multiplier {position}")
            for position, value in enumerate(multipliers_raw)
        ]
        assert all(value >= 0 for value in multipliers), (
            f"{label}: validity multiplier is negative"
        )
        accumulated = [Fraction(0)] * total
        accumulated_rhs = Fraction(0)
        for multiplier, (coefficients, rhs) in zip(
            multipliers, constraints
        ):
            if multiplier == 0:
                continue
            accumulated_rhs += multiplier * rhs
            for index in range(total):
                accumulated[index] += multiplier * coefficients[index]
        target = [Fraction(0)] * total
        for position, index in enumerate(final_indices):
            target[index] = normal[position]
        assert accumulated == target, (
            f"{label}: dual multipliers yield {accumulated!r} on all goods, "
            f"expected normal on finals and zero on intermediates {target!r}"
        )
        assert accumulated_rhs == bound, (
            f"{label}: dual multipliers yield rhs {accumulated_rhs}, "
            f"facet bound {bound}"
        )

        tight_raw = facet["tight_points"]
        assert len(tight_raw) == n, (
            f"{label}: {len(tight_raw)} tight points, expected {n}"
        )
        final_vectors = []
        for point_index, point in enumerate(tight_raw):
            point_label = f"{label} tight point {point_index}"
            final_raw = point["final"]
            intermediate_raw = point["intermediate"]
            assert len(final_raw) == n, (
                f"{point_label}: final coordinate count is {len(final_raw)}"
            )
            assert len(intermediate_raw) == total - n, (
                f"{point_label}: intermediate coordinate count is "
                f"{len(intermediate_raw)}"
            )
            final = [
                parse_fraction(value, f"{point_label} final")
                for value in final_raw
            ]
            intermediate = [
                parse_fraction(value, f"{point_label} intermediate")
                for value in intermediate_raw
            ]
            full = [Fraction(0)] * total
            for position, index in enumerate(final_indices):
                full[index] = final[position]
            for position, index in enumerate(intermediate_indices):
                full[index] = intermediate[position]
            for constraint_index, (coefficients, rhs) in enumerate(
                constraints
            ):
                lhs = sum(
                    coefficients[index] * full[index]
                    for index in range(total)
                )
                assert lhs <= rhs, (
                    f"{point_label} violates constraint {constraint_index}: "
                    f"{lhs} > {rhs}"
                )
            tight_lhs = sum(
                normal[position] * final[position]
                for position in range(n)
            )
            assert tight_lhs == bound, (
                f"{point_label}: w^T q = {tight_lhs}, bound is {bound}"
            )
            final_vectors.append(final)
        base = final_vectors[0]
        differences = [
            [
                vector[index] - base[index]
                for index in range(n)
            ]
            for vector in final_vectors[1:]
        ]
        rank = rational_rank(differences, n)
        assert rank == n - 1, (
            f"{label}: tight point difference rank is {rank}, expected {n - 1}"
        )
    return len(facets)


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
        assert isinstance(cases, list), "report cases is not a list"
        expected_keys = {
            (shape, n, cost)
            for n in N_VALUES
            for shape in SHAPES
            for cost in C_VALUES
        }
        observed_keys = []
        for case in cases:
            key = (
                case.get("shape"),
                case.get("n"),
                parse_fraction(case.get("c"), "case c"),
            )
            observed_keys.append(key)
        assert len(cases) == 112, (
            f"report contains {len(cases)} cases, expected 112"
        )
        assert len(observed_keys) == len(set(observed_keys)), (
            "report contains duplicate (shape, n, c) cases"
        )
        assert set(observed_keys) == expected_keys, (
            "cases do not cover the full grid; "
            f"missing={sorted(expected_keys - set(observed_keys))} "
            f"extra={sorted(set(observed_keys) - expected_keys)}"
        )
        total_facets = 0
        for case in cases:
            total_facets += check_case(case)
        assert total_facets > 0, "no upper facets reported in any case"
    print(
        f"ok: verified exact primal/dual certificates for {total_facets} facets"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
