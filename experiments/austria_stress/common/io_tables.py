"""Reader for the stored Statistics Austria product-by-product xlsx tables.

Tables 32 (input coefficients) and 34 (official inverse coefficients) share a
layout: product codes occupy row 6, columns 3..76, and the 74x74 coefficient
block occupies rows 8..81, columns 3..76.  Entry ``[i, j]`` is domestic product
``i`` input per euro of output product ``j``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Union

import numpy as np
import openpyxl

PRODUCT_COUNT = 74
HEADER_ROW = 6
FIRST_PRODUCT_ROW = 8
FIRST_PRODUCT_COL = 3


@dataclass(frozen=True)
class ProductTable:
    """Product codes and the product-by-product coefficient matrix."""

    product_codes: tuple[str, ...]
    coefficients: np.ndarray


def _cell_value(row_values: tuple, column: int):
    index = column - 1
    if index < len(row_values):
        return row_values[index]
    return None


def _read_product_codes(row_values: tuple, table_path: Path) -> tuple[str, ...]:
    codes: list[str] = []
    for offset in range(PRODUCT_COUNT):
        column = FIRST_PRODUCT_COL + offset
        value = _cell_value(row_values, column)
        if value is None:
            raise ValueError(
                f"{table_path}: missing product code at row {HEADER_ROW}, "
                f"column {column}"
            )
        code = str(value).strip()
        if not code:
            raise ValueError(
                f"{table_path}: blank product code at row {HEADER_ROW}, "
                f"column {column}"
            )
        codes.append(code)
    if len(codes) != PRODUCT_COUNT:
        raise ValueError(
            f"{table_path}: expected {PRODUCT_COUNT} product codes, got {len(codes)}"
        )
    duplicates = sorted({code for code in codes if codes.count(code) > 1})
    if duplicates:
        raise ValueError(
            f"{table_path}: duplicate product codes in header: {duplicates}"
        )
    return tuple(codes)


def _read_coefficients(
    row_values_list: list[tuple], table_path: Path, codes: tuple[str, ...]
) -> np.ndarray:
    rows: list[list[float]] = []
    for i in range(PRODUCT_COUNT):
        row_index = FIRST_PRODUCT_ROW + i
        row_values = row_values_list[i]
        row_code_value = _cell_value(row_values, 1)
        if row_code_value is not None:
            row_code = str(row_code_value).strip()
            if row_code != codes[i]:
                raise ValueError(
                    f"{table_path}: row {row_index} product code {row_code!r} "
                    f"does not match header product code {codes[i]!r}"
                )
        row: list[float] = []
        for j in range(PRODUCT_COUNT):
            column = FIRST_PRODUCT_COL + j
            value = _cell_value(row_values, column)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(
                    f"{table_path}: non-numeric coefficient at row {row_index}, "
                    f"column {column}: {value!r}"
                )
            number = float(value)
            if not math.isfinite(number):
                raise ValueError(
                    f"{table_path}: non-finite coefficient at row {row_index}, "
                    f"column {column}: {value!r}"
                )
            row.append(number)
        rows.append(row)
    coefficients = np.asarray(rows, dtype=np.float64)
    if coefficients.shape != (PRODUCT_COUNT, PRODUCT_COUNT):
        raise ValueError(
            f"{table_path}: expected shape ({PRODUCT_COUNT}, {PRODUCT_COUNT}), "
            f"got {coefficients.shape}"
        )
    return coefficients


def load_product_table(path: Union[str, Path]) -> ProductTable:
    """Load one stored Statistics Austria xlsx table from an explicit local path."""

    table_path = Path(path)
    if not table_path.is_file():
        raise FileNotFoundError(f"product table is not a readable file: {table_path}")
    workbook = openpyxl.load_workbook(table_path, data_only=True, read_only=True)
    try:
        worksheet = workbook.active
        header_values: tuple = ()
        coefficient_rows: list[tuple] = [()] * PRODUCT_COUNT
        last_row = FIRST_PRODUCT_ROW + PRODUCT_COUNT - 1
        last_column = FIRST_PRODUCT_COL + PRODUCT_COUNT - 1
        for row_index, row_values in enumerate(
            worksheet.iter_rows(
                min_row=HEADER_ROW,
                max_row=last_row,
                min_col=1,
                max_col=last_column,
                values_only=True,
            ),
            start=HEADER_ROW,
        ):
            if row_index == HEADER_ROW:
                header_values = row_values
            elif FIRST_PRODUCT_ROW <= row_index <= last_row:
                coefficient_rows[row_index - FIRST_PRODUCT_ROW] = row_values
        codes = _read_product_codes(header_values, table_path)
        coefficients = _read_coefficients(coefficient_rows, table_path, codes)
    finally:
        workbook.close()
    return ProductTable(product_codes=codes, coefficients=coefficients)
