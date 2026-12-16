#!/usr/bin/env python3
"""The shared IOTAB reader and manufacturing crosswalk bind stored tables to 21 divisions."""

import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import numpy as np

from experiments.austria_stress.common import (
    MANUFACTURING_DIVISIONS,
    ProductTable,
    load_product_table,
    manufacturing_crosswalk,
)


EXPECTED_PRODUCT_CODES = (
    "01",
    "02",
    "03",
    "05-07",
    "08-09",
    "10",
    "11-12",
    "13",
    "14",
    "15",
    "16",
    "17",
    "18",
    "19",
    "20",
    "21",
    "22",
    "23",
    "24",
    "25",
    "26",
    "27",
    "28",
    "29",
    "30",
    "31",
    "32",
    "33",
    "35",
    "36",
    "37-39",
    "41",
    "42",
    "43",
    "45",
    "46",
    "47",
    "49",
    "50",
    "51",
    "52",
    "53",
    "55-56",
    "58",
    "59",
    "60",
    "61",
    "62-63",
    "64",
    "65",
    "66",
    "68",
    "69",
    "70",
    "71",
    "72",
    "73",
    "74-75",
    "77",
    "78",
    "79",
    "80-82",
    "84",
    "85",
    "86",
    "87-88",
    "90",
    "91",
    "92",
    "93",
    "94",
    "95",
    "96",
    "97",
)

EXPECTED_DIVISIONS = (
    "C10",
    "C13",
    "C14",
    "C15",
    "C16",
    "C17",
    "C18",
    "C20",
    "C21",
    "C22",
    "C23",
    "C24",
    "C25",
    "C26",
    "C27",
    "C28",
    "C29",
    "C30",
    "C31",
    "C32",
    "C33",
)

EXPECTED_CROSSWALK = {
    "C10": 5,
    "C13": 7,
    "C14": 8,
    "C15": 9,
    "C16": 10,
    "C17": 11,
    "C18": 12,
    "C20": 14,
    "C21": 15,
    "C22": 16,
    "C23": 17,
    "C24": 18,
    "C25": 19,
    "C26": 20,
    "C27": 21,
    "C28": 22,
    "C29": 23,
    "C30": 24,
    "C31": 25,
    "C32": 26,
    "C33": 27,
}

ORIENTATION_ANCHORS = {
    "E_tab32.xlsx": (0.0164780779, 0.0),
    "E_tab34.xlsx": (0.0700942365, 0.0003418462),
}

TOLERANCE = 1e-12


def stored_table_path(filename):
    return (
        REPO_ROOT
        / "experiments"
        / "austria_stress"
        / "pilot"
        / "extracts"
        / "statistik_austria"
        / filename
    )


def check_product_table(filename):
    table = load_product_table(stored_table_path(filename))
    assert isinstance(table, ProductTable), (
        f"{filename}: loader returned {type(table).__name__}, expected ProductTable"
    )
    assert isinstance(table.product_codes, tuple), (
        f"{filename}: product_codes is {type(table.product_codes).__name__}, expected tuple"
    )
    assert table.product_codes == EXPECTED_PRODUCT_CODES, (
        f"{filename}: product_codes differ from the 74 stored table-order codes: "
        f"got {len(table.product_codes)} codes {table.product_codes!r}"
    )
    assert len(table.product_codes) == 74, (
        f"{filename}: expected 74 product codes, got {len(table.product_codes)}"
    )
    assert "26" in table.product_codes and "26 " not in table.product_codes, (
        f"{filename}: product code '26' must be stripped of its trailing space"
    )
    assert table.product_codes.index("35") == 28, (
        f"{filename}: product 35 is at index {table.product_codes.index('35')}, expected 28"
    )
    assert table.product_codes.index("10") == 5, (
        f"{filename}: product 10 is at index {table.product_codes.index('10')}, expected 5"
    )

    coefficients = table.coefficients
    assert isinstance(coefficients, np.ndarray), (
        f"{filename}: coefficients is {type(coefficients).__name__}, expected numpy.ndarray"
    )
    assert coefficients.dtype == np.float64, (
        f"{filename}: coefficients dtype is {coefficients.dtype}, expected float64"
    )
    assert coefficients.shape == (74, 74), (
        f"{filename}: coefficients shape is {coefficients.shape}, expected (74, 74)"
    )
    assert np.isfinite(coefficients).all(), (
        f"{filename}: coefficients contain non-finite entries"
    )

    row_col, col_row = ORIENTATION_ANCHORS[filename]
    assert abs(coefficients[28, 5] - row_col) <= TOLERANCE, (
        f"{filename}: coefficients[28, 5] is {coefficients[28, 5]!r}, "
        f"expected stored row-product-35/column-product-10 value {row_col!r}"
    )
    assert abs(coefficients[5, 28] - col_row) <= TOLERANCE, (
        f"{filename}: coefficients[5, 28] is {coefficients[5, 28]!r}, "
        f"expected stored row-product-10/column-product-35 value {col_row!r}"
    )
    return table


def check_crosswalk(tab32, tab34):
    assert MANUFACTURING_DIVISIONS == EXPECTED_DIVISIONS, (
        "MANUFACTURING_DIVISIONS is "
        f"{tuple(MANUFACTURING_DIVISIONS)!r}, expected the 21-division tuple "
        f"{EXPECTED_DIVISIONS!r}"
    )
    assert tuple(MANUFACTURING_DIVISIONS) == EXPECTED_DIVISIONS, (
        "MANUFACTURING_DIVISIONS is not a 21-element tuple in division order"
    )
    for excluded in ("C11", "C12", "C19"):
        assert excluded not in MANUFACTURING_DIVISIONS, (
            f"excluded division {excluded} must be absent from MANUFACTURING_DIVISIONS"
        )

    for label, table in (("E_tab32.xlsx", tab32), ("E_tab34.xlsx", tab34)):
        codes_before = table.product_codes
        mapping = manufacturing_crosswalk(table.product_codes)
        assert table.product_codes == codes_before, (
            f"{label}: manufacturing_crosswalk mutated the product codes"
        )
        assert isinstance(mapping, dict), (
            f"{label}: manufacturing_crosswalk returned {type(mapping).__name__}, expected dict"
        )
        assert mapping == EXPECTED_CROSSWALK, (
            f"{label}: crosswalk {mapping!r} differs from expected {EXPECTED_CROSSWALK!r}"
        )
        assert set(mapping) == set(EXPECTED_DIVISIONS), (
            f"{label}: crosswalk keys {sorted(mapping)} differ from the 21 divisions"
        )
        for division in EXPECTED_DIVISIONS:
            assert mapping[division] == table.product_codes.index(division[1:]), (
                f"{label}: crosswalk[{division}] is {mapping[division]}, "
                f"expected loaded code index {table.product_codes.index(division[1:])}"
            )
        for excluded in ("C11", "C12", "C19"):
            assert excluded not in mapping, (
                f"{label}: excluded division {excluded} must be absent from the crosswalk"
            )
        assert len(table.product_codes) == 74, (
            f"{label}: loaded product table must keep all 74 codes, "
            f"got {len(table.product_codes)}"
        )
        assert "11-12" in table.product_codes, (
            f"{label}: excluded product 11-12 must remain in the loaded product codes"
        )
        assert "19" in table.product_codes, (
            f"{label}: excluded product 19 must remain in the loaded product codes"
        )
        assert len(set(mapping.values())) == len(mapping), (
            f"{label}: crosswalk indices are not unique: {mapping!r}"
        )
        assert all(index < 74 for index in mapping.values()), (
            f"{label}: crosswalk index out of range for 74 products: {mapping!r}"
        )


def check_crosswalk_errors(tab32):
    missing_input = tuple(code for code in tab32.product_codes if code != "10")
    try:
        manufacturing_crosswalk(missing_input)
    except ValueError as exc:
        message = str(exc)
        assert "C10" in message, (
            f"missing-product ValueError must name C10, got {message!r}"
        )
        assert "10" in message, (
            f"missing-product ValueError must name the missing product code, got {message!r}"
        )
        lowered = message.lower()
        assert "no matching" in lowered or "missing" in lowered, (
            f"missing-product ValueError must name the missing code, got {message!r}"
        )
    else:
        raise AssertionError(
            "manufacturing_crosswalk must raise ValueError when product code '10' is missing"
        )

    duplicate_input = tuple(list(tab32.product_codes) + ["10"])
    try:
        manufacturing_crosswalk(duplicate_input)
    except ValueError as exc:
        message = str(exc)
        assert "C10" in message, (
            f"duplicate-product ValueError must name C10, got {message!r}"
        )
        assert "10" in message, (
            f"duplicate-product ValueError must name the duplicated product code, got {message!r}"
        )
        lowered = message.lower()
        assert "multiple" in lowered or "duplicate" in lowered, (
            f"duplicate-product ValueError must name multiple/duplicate matches, got {message!r}"
        )
    else:
        raise AssertionError(
            "manufacturing_crosswalk must raise ValueError when product code '10' is duplicated"
        )


def main():
    tab32 = check_product_table("E_tab32.xlsx")
    tab34 = check_product_table("E_tab34.xlsx")
    assert not np.array_equal(tab32.coefficients, tab34.coefficients), (
        "E_tab34 coefficients equal E_tab32 coefficients; tables 32 and 34 must differ"
    )
    check_crosswalk(tab32, tab34)
    check_crosswalk_errors(tab32)
    print(
        "ok: both stored IOTAB tables parse to 74 product codes and oriented "
        "74x74 coefficients, and the 21-division crosswalk excludes C11-C12 and C19"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
