#!/usr/bin/env python3
"""Human and JSON reports tabulate minimum sufficient order by shape, depth, c."""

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
TABLE_HEADER = "shape | n | depth | c | k"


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


def expected_depth(shape, n):
    if shape in ("balanced", "cyclic-balanced"):
        return (n - 1).bit_length()
    if shape in ("caterpillar", "cyclic-caterpillar"):
        return n - 1
    raise AssertionError(f"unknown shape {shape!r}")


def parse_human_table(text):
    lines = text.splitlines()
    header_indexes = [
        index for index, line in enumerate(lines) if line == TABLE_HEADER
    ]
    assert len(header_indexes) == 1, (
        f"human report has {len(header_indexes)} table headers, expected 1"
    )
    rows = []
    for line in lines[header_indexes[0] + 1:]:
        if line == "":
            continue
        fields = [field.strip() for field in line.split("|")]
        assert len(fields) == 5, (
            f"human table row is not five pipe-separated fields: {line!r}"
        )
        shape, n_token, depth_token, c_token, k_token = fields
        try:
            n = int(n_token)
            depth = int(depth_token)
            k = int(k_token)
        except ValueError as exc:
            raise AssertionError(
                f"human table row has a non-integer field: {line!r}"
            ) from exc
        rows.append(
            {
                "shape": shape,
                "n": n,
                "depth": depth,
                "c": str(parse_fraction(c_token, "human c")),
                "min_sufficient_order": k,
            }
        )
    return rows


def main():
    repo_root = Path(__file__).resolve().parents[3]
    driver = (
        repo_root / "experiments" / "hidden_intermediates" / "driver.py"
    )
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        report_path = root / "report.json"
        human_path = root / "report.txt"
        command = [
            sys.executable,
            str(driver),
            "--json",
            str(report_path),
            "--report",
            str(human_path),
        ]
        proc = subprocess.run(
            command,
            cwd=repo_root,
            capture_output=True,
        )
        assert proc.returncode == 0, (
            f"report run exited with {proc.returncode}, expected 0\n"
            f"{describe(command, proc)}"
        )
        assert report_path.exists(), (
            f"--json wrote no report at {report_path}\n"
            f"{describe(command, proc)}"
        )
        assert human_path.exists(), (
            f"--report wrote no report at {human_path}\n"
            f"{describe(command, proc)}"
        )
        report = json.loads(report_path.read_text(encoding="utf-8"))
        human_text = human_path.read_text(encoding="utf-8")
        assert proc.stdout.decode("utf-8") == human_text, (
            "stdout differs from the --report file text\n"
            f"{describe(command, proc)}"
        )

        summary_rows = report.get("summary_table")
        assert isinstance(summary_rows, list), "summary_table is not a list"
        assert len(summary_rows) == 112, (
            f"summary_table has {len(summary_rows)} rows, expected 112"
        )
        cases = report.get("cases")
        assert isinstance(cases, list), "report cases is not a list"
        cases_by_key = {}
        for case in cases:
            key = (
                case.get("shape"),
                case.get("n"),
                parse_fraction(case.get("c"), "case c"),
            )
            assert key not in cases_by_key, (
                f"duplicate case for {key!r} in report"
            )
            cases_by_key[key] = case

        expected_keys = {
            (shape, n, cost)
            for n in N_VALUES
            for shape in SHAPES
            for cost in C_VALUES
        }
        json_table = {}
        for row in summary_rows:
            shape = row.get("shape")
            n = row.get("n")
            depth = row.get("depth")
            cost = parse_fraction(row.get("c"), "summary row c")
            k = row.get("min_sufficient_order")
            assert isinstance(n, int) and not isinstance(n, bool), (
                f"summary row n is not an integer: {n!r}"
            )
            assert isinstance(depth, int) and not isinstance(depth, bool), (
                f"summary row depth is not an integer: {depth!r}"
            )
            assert isinstance(k, int) and not isinstance(k, bool), (
                f"summary row min_sufficient_order is not an integer: {k!r}"
            )
            key = (shape, n, cost)
            assert key not in json_table, (
                f"summary_table repeats row for {key!r}"
            )
            assert depth == expected_depth(shape, n), (
                f"summary row {key!r} depth is {depth}, "
                f"expected {expected_depth(shape, n)}"
            )
            assert 1 <= k <= n, (
                f"summary row {key!r} has min_sufficient_order {k} "
                f"outside 1..{n}"
            )
            case = cases_by_key.get(key)
            assert case is not None, (
                f"summary row {key!r} has no corresponding case in report"
            )
            facets = case.get("upper_facets")
            assert isinstance(facets, list) and facets, (
                f"case {case.get('case_id')!r} has no upper facets"
            )
            supports = []
            for facet in facets:
                normal = facet.get("normal")
                assert isinstance(normal, list), (
                    f"case {case.get('case_id')!r} facet normal is not a list"
                )
                supports.append(
                    sum(
                        1
                        for value in normal
                        if parse_fraction(value, "facet normal entry") > 0
                    )
                )
            computed = max(supports)
            assert k == computed, (
                f"summary row {key!r} min_sufficient_order is {k}, "
                f"but the maximum facet normal support is {computed}"
            )
            json_table[key] = {
                "shape": shape,
                "n": n,
                "depth": depth,
                "c": str(cost),
                "min_sufficient_order": k,
            }
        assert set(json_table) == expected_keys, (
            "summary_table does not cover the full grid; "
            f"missing={sorted(expected_keys - set(json_table))} "
            f"extra={sorted(set(json_table) - expected_keys)}"
        )

        human_rows = parse_human_table(human_text)
        assert len(human_rows) == 112, (
            f"human report table has {len(human_rows)} rows, expected 112"
        )
        human_table = {}
        for row in human_rows:
            key = (
                row["shape"],
                row["n"],
                parse_fraction(row["c"], "human row c"),
            )
            assert key not in human_table, (
                f"human report table repeats row for {key!r}"
            )
            human_table[key] = row
        assert set(human_table) == expected_keys, (
            "human report table does not cover the full grid"
        )
        for key in expected_keys:
            assert human_table[key] == json_table[key], (
                f"human and JSON rows disagree for {key!r}: "
                f"human={human_table[key]!r} json={json_table[key]!r}"
            )
    print(
        "ok: human and JSON tables bind k to shape, depth and c for all 112 rows"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
