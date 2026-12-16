#!/usr/bin/env python3
"""Exact rational certificates for the n=3, k=2 table verify both economies."""

import json
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

EXPECTED_DEMANDS = (
    (Fraction(1), Fraction(0), Fraction(0)),
    (Fraction(2), Fraction(5), Fraction(0)),
    (Fraction(1), Fraction(1), Fraction(1)),
    (Fraction(2), Fraction(5), Fraction(1)),
)

EXPECTED_COSTS = {
    "economy_I": (
        Fraction(1),
        Fraction(7),
        Fraction(3),
        Fraction(8),
    ),
    "economy_II": (
        Fraction(1),
        Fraction(7),
        Fraction(2),
        Fraction(7),
    ),
}

M_I = (
    (Fraction(1), Fraction(0), Fraction(0)),
    (Fraction(0), Fraction(1), Fraction(0)),
    (Fraction(0), Fraction(0), Fraction(1)),
)
ELL_I = (Fraction(1), Fraction(1), Fraction(1))
M_II = (
    (Fraction(1), Fraction(0), Fraction(0), Fraction(1)),
    (Fraction(0), Fraction(1), Fraction(0), Fraction(1)),
    (Fraction(0), Fraction(0), Fraction(1), Fraction(1)),
)
ELL_II = (Fraction(1), Fraction(1), Fraction(1), Fraction(2))

ECONOMIES = {
    "economy_I": (M_I, ELL_I),
    "economy_II": (M_II, ELL_II),
}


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


def parse_fraction_matrix(values, label):
    assert isinstance(values, list), (
        f"{label} is not a JSON array: {values!r}"
    )
    rows = []
    for row_index, row in enumerate(values):
        assert isinstance(row, list), (
            f"{label}[{row_index}] is not a JSON array: {row!r}"
        )
        rows.append(
            tuple(
                parse_fraction(
                    value, f"{label}[{row_index}][{col_index}]"
                )
                for col_index, value in enumerate(row)
            )
        )
    return tuple(rows)


def check_economy(economy, name, row_index, demand, matrix, labour):
    label = f"row {row_index} {name}"
    assert isinstance(economy, dict), (
        f"{label} is not a JSON object: {economy!r}"
    )
    assert economy.get("checks_passed") is True, (
        f"{label} checks_passed is {economy.get('checks_passed')!r}"
    )
    reported_matrix = parse_fraction_matrix(
        economy.get("M"), f"{label}.M"
    )
    reported_labour = parse_fraction_list(
        economy.get("labour"), f"{label}.labour"
    )
    assert reported_matrix == matrix, (
        f"{label} M is {reported_matrix!r}, expected {matrix!r}"
    )
    assert tuple(reported_labour) == labour, (
        f"{label} labour is {tuple(reported_labour)!r}, "
        f"expected {labour!r}"
    )
    primal_x = parse_fraction_list(
        economy.get("primal_x"), f"{label}.primal_x"
    )
    dual_p = parse_fraction_list(
        economy.get("dual_p"), f"{label}.dual_p"
    )
    cost = parse_fraction(economy.get("cost"), f"{label}.cost")
    assert len(primal_x) == len(labour), (
        f"{label} primal_x has {len(primal_x)} coordinates, "
        f"expected {len(labour)}"
    )
    assert len(dual_p) == len(demand), (
        f"{label} dual_p has {len(dual_p)} coordinates, "
        f"expected {len(demand)}"
    )
    assert all(value >= 0 for value in primal_x), (
        f"{label} primal_x has a negative coordinate: "
        f"{[str(value) for value in primal_x]}"
    )
    assert all(value >= 0 for value in dual_p), (
        f"{label} dual_p has a negative coordinate: "
        f"{[str(value) for value in dual_p]}"
    )
    for row_index_matrix, row in enumerate(matrix):
        produced = sum(
            (
                row[col] * primal_x[col]
                for col in range(len(primal_x))
            ),
            Fraction(0),
        )
        assert produced >= demand[row_index_matrix], (
            f"{label} Mx is {produced} at row {row_index_matrix}, "
            f"demand is {demand[row_index_matrix]}"
        )
    for col_index in range(len(labour)):
        priced = sum(
            (
                matrix[row_index_matrix][col_index] * dual_p[row_index_matrix]
                for row_index_matrix in range(len(dual_p))
            ),
            Fraction(0),
        )
        assert priced <= labour[col_index], (
            f"{label} M^T p is {priced} at column {col_index}, "
            f"labour is {labour[col_index]}"
        )
    primal_cost = sum(
        (
            labour[col] * primal_x[col]
            for col in range(len(primal_x))
        ),
        Fraction(0),
    )
    dual_cost = sum(
        (
            demand[row_index_matrix] * dual_p[row_index_matrix]
            for row_index_matrix in range(len(dual_p))
        ),
        Fraction(0),
    )
    assert primal_cost == cost and dual_cost == cost, (
        f"{label} primal value {primal_cost} and dual value "
        f"{dual_cost} do not both equal cost {cost}"
    )
    return cost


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
            rows = report.get("exact_certificates")
            assert isinstance(rows, list), (
                f"exact_certificates is not a JSON array: {rows!r}"
            )
            assert len(rows) == len(EXPECTED_DEMANDS), (
                f"exact_certificates has {len(rows)} rows, "
                f"expected {len(EXPECTED_DEMANDS)}"
            )
            observed_costs = {name: [] for name in ECONOMIES}
            for row_index, (row, expected_demand) in enumerate(
                zip(rows, EXPECTED_DEMANDS)
            ):
                assert isinstance(row, dict), (
                    f"exact_certificates[{row_index}] is not a JSON "
                    f"object: {row!r}"
                )
                assert row.get("n") == 3 and row.get("k") == 2, (
                    f"row {row_index} is n={row.get('n')!r}, "
                    f"k={row.get('k')!r}, expected n=3, k=2"
                )
                demand = parse_fraction_list(
                    row.get("demand"), f"row {row_index}.demand"
                )
                assert tuple(demand) == expected_demand, (
                    f"row {row_index} demand is "
                    f"{[str(value) for value in demand]}, expected "
                    f"{[str(value) for value in expected_demand]}"
                )
                assert row.get("checks_passed") is True, (
                    f"row {row_index} checks_passed is "
                    f"{row.get('checks_passed')!r}"
                )
                for name, (matrix, labour) in ECONOMIES.items():
                    cost = check_economy(
                        row.get(name),
                        name,
                        row_index,
                        demand,
                        matrix,
                        labour,
                    )
                    observed_costs[name].append(cost)
            for name, expected_costs in EXPECTED_COSTS.items():
                assert tuple(observed_costs[name]) == expected_costs, (
                    f"{name} costs are "
                    f"{[str(value) for value in observed_costs[name]]}, "
                    f"expected {[str(value) for value in expected_costs]}"
                )
            assert not failure_path.exists(), (
                f"failure report was written despite a clean run: "
                f"{failure_path}"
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
        "ok: 4 exact rational certificate rows verified for "
        "Economy I and Economy II"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
