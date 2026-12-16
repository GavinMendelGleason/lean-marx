#!/usr/bin/env python3
"""Contract test: coverage table recomputed from stored 2019 table 32."""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import csv
import math
import socket
import tempfile
import urllib.request
from pathlib import Path

PANEL_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[5]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(PANEL_DIR) not in sys.path:
    sys.path.insert(0, str(PANEL_DIR))

import coverage as coverage_module
from experiments.austria_stress.common import (
    MANUFACTURING_DIVISIONS,
    load_product_table,
    manufacturing_crosswalk,
)

COVERAGE_CSV_PATH = PANEL_DIR / "coverage.csv"
TABLE32_PATH = (
    REPO_ROOT
    / "experiments"
    / "austria_stress"
    / "pilot"
    / "extracts"
    / "statistik_austria"
    / "E_tab32.xlsx"
)
EXPECTED_HEADER = (
    "division",
    "domestic_intermediate_spending",
    "manufacturing_covered_spending",
    "utility_spending",
    "panel_covered_spending",
    "manufacturing_share",
    "utility_share",
    "panel_share",
)
NUMERIC_FIELDS = EXPECTED_HEADER[1:]


def install_network_guards():
    original_socket = socket.socket
    original_create_connection = socket.create_connection
    original_urlopen = urllib.request.urlopen
    tripped = []

    def blocked(*args, **kwargs):
        tripped.append((args, kwargs))
        raise AssertionError("network call attempted during coverage test")

    socket.socket = blocked
    socket.create_connection = blocked
    urllib.request.urlopen = blocked
    return (original_socket, original_create_connection, original_urlopen), tripped


def restore_network_guards(originals):
    original_socket, original_create_connection, original_urlopen = originals
    socket.socket = original_socket
    socket.create_connection = original_create_connection
    urllib.request.urlopen = original_urlopen


def read_csv_rows(path: Path):
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = tuple(reader.fieldnames or ())
        rows = [dict(row) for row in reader]
    return fieldnames, rows


def main() -> int:
    originals, tripped = install_network_guards()
    try:
        fieldnames, csv_rows = read_csv_rows(COVERAGE_CSV_PATH)
        assert fieldnames == EXPECTED_HEADER, (
            f"coverage.csv header {fieldnames!r} != {EXPECTED_HEADER!r}"
        )
        assert len(csv_rows) == 21, (
            f"coverage.csv has {len(csv_rows)} rows, expected 21"
        )
        divisions_order = list(MANUFACTURING_DIVISIONS)
        csv_divisions = [row.get("division") for row in csv_rows]
        assert csv_divisions == divisions_order, (
            f"coverage.csv divisions {csv_divisions!r} != {divisions_order!r}"
        )

        csv_parsed: dict[str, dict[str, float]] = {}
        for row in csv_rows:
            division = row["division"]
            parsed = {}
            for field in NUMERIC_FIELDS:
                raw_value = row.get(field)
                assert raw_value not in (None, ""), (
                    f"division {division} field {field}: empty value"
                )
                number = float(raw_value)
                assert math.isfinite(number), (
                    f"division {division} field {field}: non-finite value {raw_value!r}"
                )
                parsed[field] = number
            csv_parsed[division] = parsed

        table = load_product_table(TABLE32_PATH)
        crosswalk = manufacturing_crosswalk(table.product_codes)
        codes = [str(code).strip() for code in table.product_codes]
        assert len(codes) == 74, f"table 32 has {len(codes)} product codes, expected 74"
        assert int(table.coefficients.shape[0]) == 74, (
            f"table 32 coefficient rows {table.coefficients.shape[0]} != 74"
        )
        utility_indices = [index for index, code in enumerate(codes) if code == "35"]
        assert len(utility_indices) == 1, (
            f"utility product code '35' must match exactly one row; "
            f"matches: {utility_indices!r}"
        )
        utility_index = utility_indices[0]
        for division in divisions_order:
            index = crosswalk[division]
            assert 0 <= index < 74, (
                f"division {division} crosswalk index {index} outside 0..73"
            )

        coefficients = table.coefficients
        recomputed: dict[str, dict[str, float]] = {}
        own_row_effect_found = False
        for division in divisions_order:
            column = crosswalk[division]
            denominator = math.fsum(
                float(coefficients[row_index, column])
                for row_index in range(74)
            )
            manufacturing = math.fsum(
                float(coefficients[crosswalk[supplier], column])
                for supplier in MANUFACTURING_DIVISIONS
            )
            own_row = float(coefficients[column, column])
            supplier_excluded_sum = manufacturing - own_row
            if own_row != 0.0 and own_row != supplier_excluded_sum:
                own_row_effect_found = True
            utility = float(coefficients[utility_index, column])
            panel_spending = manufacturing + utility
            manufacturing_share = manufacturing / denominator
            utility_share = utility / denominator
            panel_share = panel_spending / denominator

            assert math.isfinite(denominator) and denominator > 0, (
                f"division {division}: denominator is not positive finite: "
                f"{denominator!r}"
            )
            for label, value in (
                ("manufacturing_covered_spending", manufacturing),
                ("utility_spending", utility),
                ("panel_covered_spending", panel_spending),
                ("manufacturing_share", manufacturing_share),
                ("utility_share", utility_share),
                ("panel_share", panel_share),
            ):
                assert math.isfinite(value), (
                    f"division {division} field {label}: non-finite {value!r}"
                )
            assert 0 < manufacturing_share <= 1, (
                f"division {division}: manufacturing_share {manufacturing_share!r} "
                f"outside (0,1]"
            )
            assert 0 < utility_share <= 1, (
                f"division {division}: utility_share {utility_share!r} outside (0,1]"
            )
            assert 0 < panel_share <= 1, (
                f"division {division}: panel_share {panel_share!r} outside (0,1]"
            )
            assert abs(panel_spending - (manufacturing + utility)) <= 1e-12, (
                f"division {division}: panel_spending {panel_spending!r} != "
                f"manufacturing {manufacturing!r} + utility {utility!r}"
            )
            assert abs(panel_share - panel_spending / denominator) <= 1e-12, (
                f"division {division}: panel_share {panel_share!r} != "
                f"panel_spending/denominator {panel_spending / denominator!r}"
            )

            expected_fields = {
                "domestic_intermediate_spending": denominator,
                "manufacturing_covered_spending": manufacturing,
                "utility_spending": utility,
                "panel_covered_spending": panel_spending,
                "manufacturing_share": manufacturing_share,
                "utility_share": utility_share,
                "panel_share": panel_share,
            }
            csv_row = csv_parsed[division]
            for field, expected_value in expected_fields.items():
                csv_value = csv_row[field]
                assert abs(csv_value - expected_value) <= 1e-12, (
                    f"division {division} field {field}: csv={csv_value!r} "
                    f"recomputed={expected_value!r}"
                )

            # Own-row inclusion: full 21-row manufacturing sum (including own row)
            # must equal the sum over all crosswalk rows, and differ from the
            # supplier-excluded 20-row sum when the own weight is nonzero.
            twenty_row_sum = math.fsum(
                float(coefficients[crosswalk[supplier], column])
                for supplier in MANUFACTURING_DIVISIONS
                if supplier != division
            )
            assert abs(manufacturing - twenty_row_sum) <= 1e-12 or own_row != 0.0, (
                f"division {division}: manufacturing numerator does not include own row"
            )
            # Utility is exactly product-35 row; panel_share exceeds manufacturing_share
            # whenever utility spending is positive.
            assert utility == float(coefficients[utility_index, column]), (
                f"division {division}: utility numerator is not product-35 coefficient"
            )
            if utility > 0:
                assert panel_share > manufacturing_share, (
                    f"division {division}: panel_share {panel_share!r} is not "
                    f"greater than manufacturing_share {manufacturing_share!r} "
                    f"with positive utility spending {utility!r}"
                )

            recomputed[division] = expected_fields

        assert own_row_effect_found, (
            "no division has a nonzero own-row weight differing from the "
            "supplier-excluded sum"
        )

        rows_first = coverage_module.coverage_rows()
        rows_second = coverage_module.coverage_rows()
        assert rows_first == rows_second, (
            "coverage_rows() is not deterministic across two calls"
        )
        assert len(rows_first) == 21, (
            f"coverage_rows() returned {len(rows_first)} rows, expected 21"
        )
        assert [row["division"] for row in rows_first] == divisions_order, (
            "coverage_rows() division order differs from MANUFACTURING_DIVISIONS"
        )
        for row in rows_first:
            division = row["division"]
            for field in NUMERIC_FIELDS:
                value = float(row[field])
                expected_value = recomputed[division][field]
                assert abs(value - expected_value) <= 1e-12, (
                    f"coverage_rows division {division} field {field}: "
                    f"module={value!r} recomputed={expected_value!r}"
                )

        with tempfile.TemporaryDirectory() as temporary_directory:
            first_path = Path(temporary_directory) / "coverage-1.csv"
            second_path = Path(temporary_directory) / "coverage-2.csv"
            first_count = coverage_module.write_coverage_csv(path=first_path)
            assert first_count == 21, (
                f"write_coverage_csv returned {first_count}, expected 21"
            )
            second_count = coverage_module.write_coverage_csv(path=second_path)
            assert second_count == 21, (
                f"second write_coverage_csv returned {second_count}, expected 21"
            )
            generated_fieldnames, generated_rows = read_csv_rows(first_path)
            assert generated_fieldnames == EXPECTED_HEADER, (
                f"regenerated header {generated_fieldnames!r} != {EXPECTED_HEADER!r}"
            )
            assert len(generated_rows) == 21, (
                f"regenerated CSV has {len(generated_rows)} rows, expected 21"
            )
            for generated, stored in zip(generated_rows, csv_rows):
                assert generated["division"] == stored["division"], (
                    f"regenerated division {generated['division']!r} != "
                    f"stored {stored['division']!r}"
                )
                for field in NUMERIC_FIELDS:
                    generated_value = float(generated[field])
                    stored_value = float(stored[field])
                    assert abs(generated_value - stored_value) <= 1e-12, (
                        f"regenerated division {generated['division']} field "
                        f"{field}: generated={generated_value!r} "
                        f"stored={stored_value!r}"
                    )
            repo_bytes = COVERAGE_CSV_PATH.read_bytes()
            first_bytes = first_path.read_bytes()
            second_bytes = second_path.read_bytes()
            assert first_bytes == repo_bytes, (
                "regenerated coverage.csv bytes differ from repository coverage.csv"
            )
            assert first_bytes == second_bytes, (
                "two regenerated coverage.csv files are not byte-identical"
            )
    finally:
        restore_network_guards(originals)

    assert not tripped, f"network guard tripped: {tripped!r}"
    assert "acquire" not in sys.modules, "acquire module was imported during test"
    print(
        "ok: coverage.csv matches table-32 recomputation for 21 divisions "
        "with own-row and utility coverage"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
