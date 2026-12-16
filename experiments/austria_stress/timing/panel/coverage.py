#!/usr/bin/env python3
"""Compute the 21 customer divisions' panel coverage from 2019 table 32.

Coverage measures the share of each customer division's domestic intermediate
spending represented by the panel's 22 price series: the 21 matched
manufacturing products plus utility product 35.  The customer's own row is
included in coverage because its price is in the panel.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import csv
import math
from pathlib import Path
from typing import Union

PANEL_DIR = Path(__file__).resolve().parent
REPO_ROOT = PANEL_DIR.parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(PANEL_DIR) not in sys.path:
    sys.path.insert(0, str(PANEL_DIR))

from experiments.austria_stress.common import (
    MANUFACTURING_DIVISIONS,
    load_product_table,
    manufacturing_crosswalk,
)
import panel as panel_module

DIVISIONS = MANUFACTURING_DIVISIONS
UTILITY_DIVISION = panel_module.UTILITY_DIVISION
TABLE32_PATH = panel_module.TABLE32_PATH
COVERAGE_CSV_PATH = PANEL_DIR / "coverage.csv"

CSV_HEADER = (
    "division",
    "domestic_intermediate_spending",
    "manufacturing_covered_spending",
    "utility_spending",
    "panel_covered_spending",
    "manufacturing_share",
    "utility_share",
    "panel_share",
)
NUMERIC_FIELDS = CSV_HEADER[1:]


def coverage_rows(
    table32_path: Union[str, Path] = TABLE32_PATH,
) -> list[dict[str, Union[str, float]]]:
    """Return coverage rows in fixed manufacturing-division order."""

    table = load_product_table(table32_path)
    crosswalk = manufacturing_crosswalk(table.product_codes)
    codes = [str(code).strip() for code in table.product_codes]
    utility_matches = [
        index for index, code in enumerate(codes) if code == "35"
    ]
    if len(utility_matches) != 1:
        raise ValueError(
            f"utility product code '35' not matched exactly once; "
            f"matches: {utility_matches}"
        )
    utility_index = utility_matches[0]
    coefficients = table.coefficients
    product_count = int(coefficients.shape[0])
    manufacturing_indices = [
        crosswalk[division] for division in MANUFACTURING_DIVISIONS
    ]

    rows: list[dict[str, Union[str, float]]] = []
    for division in MANUFACTURING_DIVISIONS:
        column = crosswalk[division]
        denominator = math.fsum(
            float(coefficients[row, column]) for row in range(product_count)
        )
        if not math.isfinite(denominator) or denominator <= 0:
            raise ValueError(
                f"domestic intermediate denominator for {division} is not "
                f"positive: {denominator!r}"
            )
        manufacturing_spending = math.fsum(
            float(coefficients[index, column])
            for index in manufacturing_indices
        )
        utility_spending = float(coefficients[utility_index, column])
        if not math.isfinite(manufacturing_spending) or not math.isfinite(
            utility_spending
        ):
            raise ValueError(
                f"non-finite coverage spending for {division}"
            )
        panel_spending = manufacturing_spending + utility_spending
        rows.append(
            {
                "division": division,
                "domestic_intermediate_spending": denominator,
                "manufacturing_covered_spending": manufacturing_spending,
                "utility_spending": utility_spending,
                "panel_covered_spending": panel_spending,
                "manufacturing_share": manufacturing_spending / denominator,
                "utility_share": utility_spending / denominator,
                "panel_share": panel_spending / denominator,
            }
        )
    return rows


def write_coverage_csv(
    path: Union[str, Path] = COVERAGE_CSV_PATH,
    table32_path: Union[str, Path] = TABLE32_PATH,
) -> int:
    """Write the deterministic coverage CSV and return its row count."""

    rows = coverage_rows(table32_path)
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_HEADER)
        for row in rows:
            writer.writerow(
                [row["division"]]
                + [repr(float(row[field])) for field in NUMERIC_FIELDS]
            )
    return len(rows)


def main() -> int:
    count = write_coverage_csv()
    print(f"wrote {COVERAGE_CSV_PATH} ({count} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
