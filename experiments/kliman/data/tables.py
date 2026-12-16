"""Read-only parser and validator for the Statistics Austria 2019 input-output extracts.

The four stored XLSX extracts under ``extracts/statistik_austria`` are read
offline with ``openpyxl``. Product codes are trimmed strings, preserving leading
zeroes, and the 74-product axes are matched across tables 27, 29, 32 and 34.
Table 27 hours are in 1000 h and table 29 money values are in 1000 EUR; both are
converted to base units before ratios are formed.

Importing this module or calling :func:`load_tables` performs no writes and no
network access. :func:`build_validation_report` builds the frozen validation
evidence in memory; writing ``validation_report.json`` requires the explicit CLI
flag ``--write-report`` or a call to :func:`write_validation_report`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import argparse
import hashlib
import json
import sys

import numpy as np
import openpyxl

ARCHIVE_URL = "https://www.statistik.at/fileadmin/user_upload/Online_Input-Output-Tabelle.zip"
ARCHIVE_SHA256 = "cdcd9469d0275e3d81d6193f26ce89b8f54de1d895dd5954df4b47758c71e4fe"
FETCH_DATE_UTC = "2026-12-16T20:27:48Z"

EXTRACT_FILES = (
    "E_tab27.xlsx",
    "E_tab29.xlsx",
    "E_tab32.xlsx",
    "E_tab34.xlsx",
)
EXPECTED_SHA256 = {
    "E_tab27.xlsx": "c716f530898700ba8b1284006f86ee374fe4c120d1d25cb8acf98d008bdf8646",
    "E_tab29.xlsx": "9855b10b8016e142786485dc2d4ed7e5bb5e4720be0b7a18c3f4312a660a9115",
    "E_tab32.xlsx": "bb3001723e65a8b4d52d4a6ddd9f263c90c844fb9309c303ca0541c7f9b8e399",
    "E_tab34.xlsx": "7208dda8e50281749cc89cdab74860e4d9a52db7704b3dc57a5a8ef2c468670f",
}
ARCHIVE_MEMBERS = {
    filename: f"Online_Input-Output-Tabellen/{filename}" for filename in EXTRACT_FILES
}
REPO_RELATIVE_EXTRACT_DIR = "experiments/kliman/data/extracts/statistik_austria"
MANIFEST_RELATIVE_PATH = "experiments/kliman/data/extracts/manifest.json"

PRODUCT_COUNT = 74
FIRST_PRODUCT_ROW = 8
LAST_PRODUCT_ROW = 81
FIRST_PRODUCT_COLUMN = 3
LAST_PRODUCT_COLUMN = 76

PRIMARY_PRODUCT_CODES = frozenset(
    ["10", *[str(number) for number in range(13, 19)], *[str(number) for number in range(20, 34)]]
)
UPSTREAM_COMBINED_GROUPS = frozenset({"11-12", "19"})

DATA_DIR = Path(__file__).resolve().parent
DEFAULT_REPORT_PATH = DATA_DIR / "validation_report.json"
DEFAULT_EXTRACTS_PATH = DATA_DIR / "extracts" / "statistik_austria"
DEFAULT_MANIFEST_PATH = DATA_DIR / "extracts" / "manifest.json"


@dataclass(frozen=True)
class AustrianTables:
    """Parsed Austrian tables and derived design quantities for the 74 products."""

    codes: tuple[str, ...]

    # Table 27 raw values (1000 h) in table order.
    table27_self_employed_raw: np.ndarray
    table27_employees_raw: np.ndarray
    table27_total_raw: np.ndarray
    table27_total_row_raw: np.ndarray  # [self-employed, employees, total]

    # Table 29 raw values (1000 EUR) in table order.
    table29_D_raw: np.ndarray  # 74x74 intermediate use, product rows x product columns
    table29_row82_raw: np.ndarray  # total domestic intermediate consumption at basic prices
    table29_row83_raw: np.ndarray  # imports cif, use
    table29_row84_raw: np.ndarray  # taxes on products
    table29_row85_raw: np.ndarray  # subsidies on products (stored negative)
    table29_row86_raw: np.ndarray  # total intermediate consumption / final uses
    table29_row87_raw: np.ndarray  # wages and salaries
    table29_row88_raw: np.ndarray  # employers' social contributions
    table29_row89_raw: np.ndarray  # other taxes on production
    table29_row90_raw: np.ndarray  # other subsidies on production (stored negative)
    table29_row91_raw: np.ndarray  # consumption of fixed capital
    table29_row92_raw: np.ndarray  # operating surplus, net
    table29_row93_raw: np.ndarray  # value added at basic prices
    table29_row94_raw: np.ndarray  # output at basic prices

    # Table 32 and table 34 coefficient blocks.
    A: np.ndarray
    official_inverse: np.ndarray

    # Table 27 quantities in base units (hours).
    self_employed_hours: np.ndarray
    employee_hours: np.ndarray
    h_hours: np.ndarray

    # Table 29 and design quantities in base units (euros).
    P_euros: np.ndarray
    C0: np.ndarray
    C_tax: np.ndarray
    C_imp: np.ndarray
    impute_comp: np.ndarray
    net_production_taxes: np.ndarray
    operating_surplus_net: np.ndarray

    # Derived design quantities.
    ell: np.ndarray
    L: np.ndarray
    G: np.ndarray
    v: np.ndarray
    H: np.ndarray
    share: np.ndarray
    strata: np.ndarray  # stratum per product in table order
    strata_rank: np.ndarray  # rank per product in table order
    stratum_sizes: tuple[int, int, int, int]
    strata_assignments: tuple[dict[str, Any], ...]  # sorted by rank


def _cell(grid: list[list[Any]], row: int, column: int) -> Any:
    if row < 1 or column < 1 or row > len(grid):
        raise ValueError(f"cell ({row}, {column}) outside worksheet")
    cells = grid[row - 1]
    if column > len(cells):
        return None
    return cells[column - 1]


def _code_cell(grid: list[list[Any]], row: int, column: int, label: str) -> str:
    value = _cell(grid, row, column)
    if value is None:
        raise ValueError(f"missing CPA code at {label} row {row} column {column}")
    code = str(value).strip()
    if not code:
        raise ValueError(f"empty CPA code at {label} row {row} column {column}")
    return code


def _number_cell(grid: list[list[Any]], row: int, column: int, label: str) -> float:
    value = _cell(grid, row, column)
    if value is None or isinstance(value, bool):
        raise ValueError(f"missing numeric value at {label} row {row} column {column}")
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"non-numeric value at {label} row {row} column {column}: {value!r}"
        ) from exc


def _numeric_row(
    grid: list[list[Any]],
    row: int,
    first_column: int,
    last_column: int,
    label: str,
) -> np.ndarray:
    return np.array(
        [
            _number_cell(grid, row, column, label)
            for column in range(first_column, last_column + 1)
        ],
        dtype=float,
    )


def _load_grid(path: Path) -> list[list[Any]]:
    if not path.exists():
        raise FileNotFoundError(f"missing extract: {path.name}")
    workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
    try:
        if not workbook.sheetnames:
            raise ValueError(f"workbook has no worksheets: {path.name}")
        worksheet = workbook[workbook.sheetnames[0]]
        return [list(row) for row in worksheet.iter_rows(values_only=True)]
    finally:
        workbook.close()


def _read_codes(
    grid: list[list[Any]], label: str, has_column_codes: bool = True
) -> tuple[list[str], list[str]]:
    row_codes = [
        _code_cell(grid, row, 1, label)
        for row in range(FIRST_PRODUCT_ROW, LAST_PRODUCT_ROW + 1)
    ]
    if not has_column_codes:
        return row_codes, []
    column_codes = [
        _code_cell(grid, 6, column, label)
        for column in range(FIRST_PRODUCT_COLUMN, LAST_PRODUCT_COLUMN + 1)
    ]
    return row_codes, column_codes


def _resolve_root(data_dir: Path | str | None) -> Path:
    return Path(data_dir).resolve() if data_dir is not None else DATA_DIR


def _extracts_dir(root: Path) -> Path:
    return root / "extracts" / "statistik_austria"


def _manifest_path(root: Path) -> Path:
    return root / "extracts" / "manifest.json"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_strata(codes: tuple[str, ...], share: np.ndarray) -> tuple[
    np.ndarray, np.ndarray, tuple[int, int, int, int], tuple[dict[str, Any], ...]
]:
    """Assign strata by ascending (share, trimmed CPA string) order.

    Rank r (0-based) maps to stratum 1 + floor(4 * r / n), breaking ties by
    the trimmed CPA string.
    """
    count = len(codes)
    order = sorted(range(count), key=lambda index: (float(share[index]), codes[index]))
    strata = np.empty(count, dtype=int)
    ranks = np.empty(count, dtype=int)
    assignments: list[dict[str, Any]] = []
    sizes = [0, 0, 0, 0]
    for rank, index in enumerate(order):
        stratum = 1 + (4 * rank) // count
        ranks[index] = rank
        strata[index] = stratum
        sizes[stratum - 1] += 1
        assignments.append(
            {
                "cpa": codes[index],
                "share": float(share[index]),
                "rank": rank,
                "stratum": stratum,
            }
        )
    return strata, ranks, tuple(sizes), tuple(assignments)  # type: ignore[return-value]


def _load_package(
    root: Path,
) -> tuple[AustrianTables, dict[str, Any]]:
    extract_dir = _extracts_dir(root)
    grids = {
        filename: _load_grid(extract_dir / filename) for filename in EXTRACT_FILES
    }

    axes: dict[str, list[str]] = {}
    axes["table27_rows"], _ = _read_codes(
        grids["E_tab27.xlsx"], "table27", has_column_codes=False
    )
    axes["table29_rows"], axes["table29_columns"] = _read_codes(
        grids["E_tab29.xlsx"], "table29"
    )
    axes["table32_rows"], axes["table32_columns"] = _read_codes(
        grids["E_tab32.xlsx"], "table32"
    )
    axes["table34_rows"], axes["table34_columns"] = _read_codes(
        grids["E_tab34.xlsx"], "table34"
    )
    # Table 27 has product rows only; keep its row axis as the reference.
    codes = tuple(axes["table27_rows"])
    if len(codes) != PRODUCT_COUNT:
        raise ValueError(f"table27 has {len(codes)} product codes, expected {PRODUCT_COUNT}")
    if len(set(codes)) != len(codes):
        raise ValueError("duplicate product codes in table27")
    for axis_name, axis_codes in axes.items():
        if axis_codes != list(codes):
            raise ValueError(f"product code axis mismatch in {axis_name}")

    grid27 = grids["E_tab27.xlsx"]
    table27_self_employed_raw = np.array(
        [
            _number_cell(grid27, row, 9, "table27")
            for row in range(FIRST_PRODUCT_ROW, LAST_PRODUCT_ROW + 1)
        ],
        dtype=float,
    )
    table27_employees_raw = np.array(
        [
            _number_cell(grid27, row, 10, "table27")
            for row in range(FIRST_PRODUCT_ROW, LAST_PRODUCT_ROW + 1)
        ],
        dtype=float,
    )
    table27_total_raw = np.array(
        [
            _number_cell(grid27, row, 11, "table27")
            for row in range(FIRST_PRODUCT_ROW, LAST_PRODUCT_ROW + 1)
        ],
        dtype=float,
    )
    table27_total_row_raw = np.array(
        [
            _number_cell(grid27, 82, 9, "table27"),
            _number_cell(grid27, 82, 10, "table27"),
            _number_cell(grid27, 82, 11, "table27"),
        ],
        dtype=float,
    )

    grid29 = grids["E_tab29.xlsx"]
    table29_D_raw = np.array(
        [
            _numeric_row(
                grid29,
                row,
                FIRST_PRODUCT_COLUMN,
                LAST_PRODUCT_COLUMN,
                "table29",
            )
            for row in range(FIRST_PRODUCT_ROW, LAST_PRODUCT_ROW + 1)
        ],
        dtype=float,
    )
    table29_rows_raw: dict[int, np.ndarray] = {}
    for row in range(82, 95):
        table29_rows_raw[row] = _numeric_row(
            grid29,
            row,
            FIRST_PRODUCT_COLUMN,
            LAST_PRODUCT_COLUMN,
            "table29",
        )
    table29_total_columns = {
        row: _number_cell(grid29, row, 77, "table29") for row in (82, 94)
    }

    grid32 = grids["E_tab32.xlsx"]
    A = np.array(
        [
            _numeric_row(
                grid32,
                row,
                FIRST_PRODUCT_COLUMN,
                LAST_PRODUCT_COLUMN,
                "table32",
            )
            for row in range(FIRST_PRODUCT_ROW, LAST_PRODUCT_ROW + 1)
        ],
        dtype=float,
    )
    grid34 = grids["E_tab34.xlsx"]
    official_inverse = np.array(
        [
            _numeric_row(
                grid34,
                row,
                FIRST_PRODUCT_COLUMN,
                LAST_PRODUCT_COLUMN,
                "table34",
            )
            for row in range(FIRST_PRODUCT_ROW, LAST_PRODUCT_ROW + 1)
        ],
        dtype=float,
    )

    self_employed_hours = table27_self_employed_raw * 1000.0
    employee_hours = table27_employees_raw * 1000.0
    h_hours = table27_total_raw * 1000.0

    row82 = table29_rows_raw[82]
    row86 = table29_rows_raw[86]
    row87 = table29_rows_raw[87]
    row88 = table29_rows_raw[88]
    row89 = table29_rows_raw[89]
    row90 = table29_rows_raw[90]
    row91 = table29_rows_raw[91]
    row92 = table29_rows_raw[92]
    row94 = table29_rows_raw[94]

    P_euros = row94 * 1000.0
    C0 = (row86 + row87 + row88 + row91) * 1000.0
    C_tax = C0 + (row89 + row90) * 1000.0
    impute_comp = ((row87 + row88) * 1000.0 / employee_hours) * self_employed_hours
    C_imp = C0 + impute_comp
    net_production_taxes = (row89 + row90) * 1000.0
    operating_surplus_net = row92 * 1000.0

    ell = h_hours / P_euros
    identity = np.eye(PRODUCT_COUNT, dtype=float)
    L = np.linalg.inv(identity - A)
    G = L.T
    v = G @ ell
    H = P_euros * v
    share = row82 / row94
    strata, strata_rank, stratum_sizes, assignments = build_strata(codes, share)

    tables = AustrianTables(
        codes=codes,
        table27_self_employed_raw=table27_self_employed_raw,
        table27_employees_raw=table27_employees_raw,
        table27_total_raw=table27_total_raw,
        table27_total_row_raw=table27_total_row_raw,
        table29_D_raw=table29_D_raw,
        table29_row82_raw=row82,
        table29_row83_raw=table29_rows_raw[83],
        table29_row84_raw=table29_rows_raw[84],
        table29_row85_raw=table29_rows_raw[85],
        table29_row86_raw=row86,
        table29_row87_raw=row87,
        table29_row88_raw=row88,
        table29_row89_raw=row89,
        table29_row90_raw=row90,
        table29_row91_raw=row91,
        table29_row92_raw=row92,
        table29_row93_raw=table29_rows_raw[93],
        table29_row94_raw=row94,
        A=A,
        official_inverse=official_inverse,
        self_employed_hours=self_employed_hours,
        employee_hours=employee_hours,
        h_hours=h_hours,
        P_euros=P_euros,
        C0=C0,
        C_tax=C_tax,
        C_imp=C_imp,
        impute_comp=impute_comp,
        net_production_taxes=net_production_taxes,
        operating_surplus_net=operating_surplus_net,
        ell=ell,
        L=L,
        G=G,
        v=v,
        H=H,
        share=share,
        strata=strata,
        strata_rank=strata_rank,
        stratum_sizes=stratum_sizes,
        strata_assignments=assignments,
    )
    metadata = {
        "axes": axes,
        "table29_total_columns": table29_total_columns,
    }
    return tables, metadata


def load_tables(data_dir: Path | str | None = None) -> AustrianTables:
    """Load and validate the four stored extracts without writing anything."""
    root = _resolve_root(data_dir)
    tables, _ = _load_package(root)
    return tables


def _build_provenance(root: Path) -> dict[str, Any]:
    manifest_path = _manifest_path(root)
    if not manifest_path.exists():
        raise FileNotFoundError("missing extracts manifest")
    with manifest_path.open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)

    manifest_entries = manifest.get("extracts", [])
    if not isinstance(manifest_entries, list):
        raise ValueError("manifest 'extracts' must be a list")
    entries_by_name: dict[str, dict[str, Any]] = {}
    for entry in manifest_entries:
        if isinstance(entry, dict):
            path_value = str(entry.get("path", ""))
            entries_by_name[Path(path_value).name] = entry

    extract_dir = _extracts_dir(root)
    extract_reports: list[dict[str, Any]] = []
    for filename in EXTRACT_FILES:
        expected_sha = EXPECTED_SHA256[filename]
        expected_member = ARCHIVE_MEMBERS[filename]
        expected_manifest_path = f"{REPO_RELATIVE_EXTRACT_DIR}/{filename}"
        entry = entries_by_name.get(filename, {})
        file_path = extract_dir / filename
        actual_sha = _sha256_file(file_path) if file_path.exists() else None
        manifest_sha = entry.get("sha256")
        sha_matched = (
            actual_sha is not None
            and manifest_sha == expected_sha
            and actual_sha == expected_sha
        )
        path_matched = entry.get("path") == expected_manifest_path
        source_url_matched = entry.get("source_url") == ARCHIVE_URL
        archive_url_matched = entry.get("source_archive_url") == ARCHIVE_URL
        archive_sha_matched = entry.get("archive_sha256") == ARCHIVE_SHA256
        member_matched = entry.get("archive_member") == expected_member
        fetch_date_matched = entry.get("fetch_date_utc") == FETCH_DATE_UTC
        response_format_matched = entry.get("response_format") == "XLSX"
        all_entry_matched = all(
            [
                sha_matched,
                path_matched,
                source_url_matched,
                archive_url_matched,
                archive_sha_matched,
                member_matched,
                fetch_date_matched,
                response_format_matched,
            ]
        )
        extract_reports.append(
            {
                "file": filename,
                "path": entry.get("path"),
                "source_url": entry.get("source_url"),
                "archive_url": entry.get("source_archive_url"),
                "archive_member": entry.get("archive_member"),
                "fetch_date_utc": entry.get("fetch_date_utc"),
                "response_format": entry.get("response_format"),
                "sha256": actual_sha,
                "manifest_sha256": manifest_sha,
                "expected_sha256": expected_sha,
                "archive_sha256": entry.get("archive_sha256"),
                "expected_archive_sha256": ARCHIVE_SHA256,
                "sha256_matched": sha_matched,
                "path_matched": path_matched,
                "source_url_matched": source_url_matched,
                "archive_url_matched": archive_url_matched,
                "archive_sha256_matched": archive_sha_matched,
                "archive_member_matched": member_matched,
                "fetch_date_matched": fetch_date_matched,
                "response_format_matched": response_format_matched,
                "all_matched": all_entry_matched,
            }
        )

    manifest_schema_matched = manifest.get("schema_version") == 1
    unexpected_files = sorted(set(entries_by_name) - set(EXTRACT_FILES))
    all_matched = (
        manifest_schema_matched
        and not unexpected_files
        and all(entry["all_matched"] for entry in extract_reports)
    )
    return {
        "manifest_path": MANIFEST_RELATIVE_PATH,
        "manifest_schema_version": manifest.get("schema_version"),
        "manifest_schema_version_matched": manifest_schema_matched,
        "manifest_entry_count": len(manifest_entries),
        "unexpected_manifest_files": unexpected_files,
        "archive_url": ARCHIVE_URL,
        "archive_sha256": ARCHIVE_SHA256,
        "archive_sha256_expected": ARCHIVE_SHA256,
        "fetch_date_utc_expected": FETCH_DATE_UTC,
        "extracts": extract_reports,
        "all_matched": all_matched,
    }


def _denominator_summary(
    values: np.ndarray, codes: tuple[str, ...]
) -> dict[str, Any]:
    array = np.asarray(values, dtype=float)
    nonpositive_codes: list[str] = []
    unavailable_codes: list[str] = []
    missing_count = 0
    available_count = 0
    for code, value in zip(codes, array):
        if value is None or not np.isfinite(value):
            unavailable_codes.append(code)
            missing_count += 1
        elif value <= 0:
            nonpositive_codes.append(code)
        else:
            available_count += 1
    all_positive_and_available = (
        available_count == len(codes)
        and not nonpositive_codes
        and not unavailable_codes
        and missing_count == 0
    )
    return {
        "available_count": available_count,
        "nonpositive_codes": nonpositive_codes,
        "unavailable_codes": unavailable_codes,
        "missing_count": missing_count,
        "all_positive_and_available": all_positive_and_available,
    }


def build_validation_report(data_dir: Path | str | None = None) -> dict[str, Any]:
    """Build the frozen validation evidence in memory without writing files."""
    root = _resolve_root(data_dir)
    provenance = _build_provenance(root)
    tables, metadata = _load_package(root)
    axes = metadata["axes"]
    codes = tables.codes

    axis_matches = {
        axis_name: axis_codes == list(codes) for axis_name, axis_codes in axes.items()
    }
    cross_table_verified = all(axis_matches.values())
    leading_zero_codes = [code for code in codes if code.startswith("0")]
    leading_zeroes_preserved = (
        set(leading_zero_codes) == {"01", "02", "03", "05-07", "08-09"}
        and all(len(code) > 1 for code in leading_zero_codes)
    )
    includes_11_12 = "11-12" in codes
    includes_19 = "19" in codes
    code_match = {
        "all_codes": list(codes),
        "product_count": len(codes),
        "unique_count": len(set(codes)),
        "tables_checked": ["27", "29", "32", "34"],
        "axes_checked": list(axes.keys()),
        "axis_matches": axis_matches,
        "both_axes_verified": all(
            [
                axis_matches["table29_rows"],
                axis_matches["table29_columns"],
                axis_matches["table32_rows"],
                axis_matches["table32_columns"],
                axis_matches["table34_rows"],
                axis_matches["table34_columns"],
            ]
        ),
        "cross_table_verified": cross_table_verified,
        "all_tables_match": (
            cross_table_verified
            and len(codes) == PRODUCT_COUNT
            and len(set(codes)) == PRODUCT_COUNT
        ),
        "leading_zero_codes": leading_zero_codes,
        "leading_zeroes_preserved": leading_zeroes_preserved,
        "includes_11_12": includes_11_12,
        "includes_19": includes_19,
    }

    inverse_error = float(np.max(np.abs(tables.L - tables.official_inverse)))
    inverse_threshold = 1e-7
    inverse_check = {
        "computed_matrix": "L = (I - A)^-1 from table 32 A",
        "compared_table": "table 34 inverse coefficient matrix",
        "matrix_shape": list(tables.L.shape),
        "max_abs_error": inverse_error,
        "threshold": inverse_threshold,
        "passed": bool(inverse_error <= inverse_threshold),
    }

    table27 = tables
    table27_sums = np.array(
        [
            table27.table27_self_employed_raw.sum(),
            table27.table27_employees_raw.sum(),
            table27.table27_total_raw.sum(),
        ],
        dtype=float,
    )
    table27_total_row = table27.table27_total_row_raw
    table27_sum_error = float(np.max(np.abs(table27_sums - table27_total_row)))
    se_plus_emp_error = float(
        np.max(
            np.abs(
                table27.table27_self_employed_raw
                + table27.table27_employees_raw
                - table27.table27_total_raw
            )
        )
    )
    table27_checks_passed = bool(
        table27_sum_error <= 1e-9 and se_plus_emp_error <= 1e-9
    )

    D_sum_error = float(
        np.max(np.abs(tables.table29_D_raw.sum(axis=0) - tables.table29_row82_raw))
    )
    row86_identity_error = float(
        np.max(
            np.abs(
                tables.table29_row86_raw
                - (
                    tables.table29_row82_raw
                    + tables.table29_row83_raw
                    + tables.table29_row84_raw
                    + tables.table29_row85_raw
                )
            )
        )
    )
    value_added_identity_error = float(
        np.max(
            np.abs(
                tables.table29_row93_raw
                - (
                    tables.table29_row87_raw
                    + tables.table29_row88_raw
                    + tables.table29_row89_raw
                    + tables.table29_row90_raw
                    + tables.table29_row91_raw
                    + tables.table29_row92_raw
                )
            )
        )
    )
    output_identity_error = float(
        np.max(
            np.abs(
                tables.table29_row94_raw
                - (tables.table29_row86_raw + tables.table29_row93_raw)
            )
        )
    )
    A_identity_error = float(
        np.max(
            np.abs(
                tables.A
                - tables.table29_D_raw / tables.table29_row94_raw[np.newaxis, :]
            )
        )
    )
    A_identity_threshold = 1e-9
    row94_total_column_value = metadata["table29_total_columns"][94]
    row82_total_column_value = metadata["table29_total_columns"][82]
    row94_product_sum = float(tables.table29_row94_raw.sum())
    row82_product_sum = float(tables.table29_row82_raw.sum())
    row94_matches_total_column = bool(
        abs(row94_product_sum - row94_total_column_value) <= 1e-6
    )
    row82_matches_total_column = bool(
        abs(row82_product_sum - row82_total_column_value) <= 1e-6
    )

    raw_total_output_thousands = float(tables.table29_row94_raw.sum())
    raw_total_hours_thousands = float(tables.table27_total_raw.sum())
    hours_min_index = int(np.argmin(tables.ell))
    hours_max_index = int(np.argmax(tables.ell))
    hours_per_euro = {
        "formula": "ell = h / P",
        "min": float(tables.ell[hours_min_index]),
        "min_cpa": codes[hours_min_index],
        "max": float(tables.ell[hours_max_index]),
        "max_cpa": codes[hours_max_index],
        "all_positive": bool(np.all(tables.ell > 0)),
    }

    table29_checks_passed = bool(
        D_sum_error <= 1e-9
        and row86_identity_error <= 1e-9
        and value_added_identity_error <= 1e-9
        and output_identity_error <= 1e-9
        and A_identity_error <= A_identity_threshold
        and row94_matches_total_column
        and row82_matches_total_column
    )
    thousands_scaling_check = {
        "table27": {
            "unit": "1000 h",
            "conversion_factor": 1000,
            "raw_total_self_employed_hours_thousands": float(table27_sums[0]),
            "converted_total_self_employed_hours": float(table27_sums[0] * 1000.0),
            "raw_total_employees_hours_thousands": float(table27_sums[1]),
            "converted_total_employees_hours": float(table27_sums[1] * 1000.0),
            "raw_total_hours_thousands": raw_total_hours_thousands,
            "converted_total_hours": raw_total_hours_thousands * 1000.0,
            "total_row_self_employed_thousands": float(table27_total_row[0]),
            "total_row_employees_thousands": float(table27_total_row[1]),
            "total_row_total_hours_thousands": float(table27_total_row[2]),
            "product_sum_vs_total_row_max_abs_error": table27_sum_error,
            "totals_match_product_sums": bool(table27_sum_error <= 1e-9),
            "self_employed_plus_employees_equals_total_max_abs_error": se_plus_emp_error,
            "checks_passed": table27_checks_passed,
        },
        "table29": {
            "unit": "1000 €",
            "conversion_factor": 1000,
            "raw_total_output_thousands": raw_total_output_thousands,
            "converted_total_output_euros": raw_total_output_thousands * 1000.0,
            "row94_product_sum_thousands": row94_product_sum,
            "row94_total_column_thousands": row94_total_column_value,
            "row94_matches_total_column": row94_matches_total_column,
            "row82_product_sum_thousands": row82_product_sum,
            "row82_total_column_thousands": row82_total_column_value,
            "row82_matches_total_column": row82_matches_total_column,
            "D_column_sums_vs_row82_max_abs_error": D_sum_error,
            "row86_equals_row82_plus_imports_plus_taxes_plus_subsidies_max_abs_error": row86_identity_error,
            "value_added_identity_max_abs_error": value_added_identity_error,
            "row94_equals_row86_plus_value_added_max_abs_error": output_identity_error,
            "P_equals_row86_plus_value_added_max_abs_error": output_identity_error,
            "A_equals_D_over_P_max_abs_error": A_identity_error,
            "A_equals_D_over_P_threshold": A_identity_threshold,
            "A_equals_D_over_P_passed": bool(
                A_identity_error <= A_identity_threshold
            ),
            "checks_passed": table29_checks_passed,
        },
        "hours_per_euro": hours_per_euro,
    }

    denominators = {
        "P": _denominator_summary(tables.P_euros, codes),
        "h": _denominator_summary(tables.h_hours, codes),
        "employee_hours": _denominator_summary(tables.employee_hours, codes),
        "C0": _denominator_summary(tables.C0, codes),
        "C_tax": _denominator_summary(tables.C_tax, codes),
        "C_imp": _denominator_summary(tables.C_imp, codes),
    }

    zero_self_employed = [
        code
        for code, hours in zip(codes, tables.self_employed_hours)
        if hours == 0
    ]
    zero_imputation_contribution = bool(
        np.all(tables.impute_comp[tables.self_employed_hours == 0] == 0)
    )

    primary_codes = [code for code in codes if code in PRIMARY_PRODUCT_CODES]
    all_eligible_codes = list(codes)
    exclusions = []
    for code in codes:
        if code in PRIMARY_PRODUCT_CODES:
            continue
        if code in UPSTREAM_COMBINED_GROUPS:
            reason = (
                "combined product group retained upstream for propagation, "
                "cost rows and strata"
            )
        else:
            reason = (
                "outside primary manufacturing scored groups; retained upstream "
                "for propagation, cost rows and strata"
            )
        exclusions.append({"cpa": code, "reason": reason})
    samples = {
        "primary_21": primary_codes,
        "primary_count": len(primary_codes),
        "all_eligible_74": all_eligible_codes,
        "all_eligible_count": len(all_eligible_codes),
        "exclusions_from_primary": exclusions,
        "exclusion_count": len(exclusions),
        "upstream_retained": True,
        "upstream_retained_groups": ["11-12", "19"],
    }

    cost_conventions = {
        "units": "euros after table 29 thousands conversion",
        "primary_cost_proxy": "C0",
        "C0": {"formula": "row86 + row87 + row88 + row91"},
        "C_tax": {"formula": "C0 + row89 + row90"},
        "C_imp": {
            "formula": "C0 + ((row87 + row88) / employee_hours) * self_employed_hours",
            "impute_comp_formula": "((row87 + row88) / employee_hours) * self_employed_hours",
            "zero_self_employed_imputation": "zero contribution where self_employed_hours = 0",
        },
        "net_production_taxes": {
            "formula": "row89 + row90",
            "reported_separately": True,
        },
        "mixed_income_reporting": {
            "row": 92,
            "formula": "row92",
            "description": "operating surplus, net, reported separately for every product and not absorbed into a cost proxy",
        },
    }

    alpha_convention = {
        "formula": "alpha = sum_{i in primary_21} P_i / sum_{i in primary_21} H_i",
        "primary_sample": "primary_21",
        "primary_sample_name": "primary 21-product sample (CPA groups 10, 13-18, 20-33)",
        "frozen_scalar": True,
    }

    sorted_assignment_shares = [
        assignment["share"] for assignment in tables.strata_assignments
    ]
    tie_count = sum(
        1
        for first, second in zip(
            sorted_assignment_shares, sorted_assignment_shares[1:]
        )
        if first == second
    )
    strata = {
        "share_formula": "s_j = table29 row82_j / table29 row94_j",
        "rule": (
            "sort ascending by (s_j, trimmed CPA string); rank r = 0..73; "
            "stratum = 1 + floor(4 * r / 74)"
        ),
        "tie_break": "ascending trimmed CPA string",
        "method": "fixed quartile strata over 74 products",
        "stratum_sizes": list(tables.stratum_sizes),
        "tie_count": tie_count,
        "assignments": list(tables.strata_assignments),
        "assignment_count": len(tables.strata_assignments),
    }
    report: dict[str, Any] = {
        "schema_version": 1,
        "contains_scores": False,
        "provenance": provenance,
        "code_match": code_match,
        "inverse_check": inverse_check,
        "thousands_scaling_check": thousands_scaling_check,
        "denominators": denominators,
        "zero_self_employed_hours": zero_self_employed,
        "zero_self_employed_hours_count": len(zero_self_employed),
        "zero_self_employed_hours_zero_imputation_contribution": zero_imputation_contribution,
        "samples": samples,
        "cost_conventions": cost_conventions,
        "alpha_convention": alpha_convention,
        "strata": strata,
    }
    # Guard against incidental non-finite numbers in the published evidence.
    if not _all_finite(report):
        raise ValueError("validation report contains non-finite numbers")
    return report


def _all_finite(value: Any) -> bool:
    if isinstance(value, dict):
        return all(_all_finite(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return all(_all_finite(item) for item in value)
    if isinstance(value, float):
        return bool(np.isfinite(value))
    return True


def validation_report_json(report: dict[str, Any] | None = None) -> str:
    """Return the deterministic JSON serialization of the validation report."""
    if report is None:
        report = build_validation_report()
    return json.dumps(report, indent=2, sort_keys=False, ensure_ascii=False) + "\n"


def write_validation_report(
    data_dir: Path | str | None = None,
    report_path: Path | str | None = None,
) -> Path:
    """Write the deterministic validation report to disk explicitly."""
    root = _resolve_root(data_dir)
    report = build_validation_report(root)
    target = (
        Path(report_path).resolve()
        if report_path is not None
        else root / "validation_report.json"
    )
    target.write_text(validation_report_json(report), encoding="utf-8")
    return target


def load_validation_report(
    report_path: Path | str | None = None,
) -> dict[str, Any]:
    """Read the stored validation report without modifying it."""
    target = (
        Path(report_path).resolve()
        if report_path is not None
        else DEFAULT_REPORT_PATH
    )
    with target.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _report_valid(report: dict[str, Any]) -> bool:
    code_match = report["code_match"]
    inverse = report["inverse_check"]
    scaling = report["thousands_scaling_check"]
    denominators = report["denominators"]
    return bool(
        report["provenance"]["all_matched"]
        and code_match["all_tables_match"]
        and code_match["leading_zeroes_preserved"]
        and code_match["includes_11_12"]
        and code_match["includes_19"]
        and inverse["passed"]
        and scaling["table27"]["checks_passed"]
        and scaling["table29"]["checks_passed"]
        and scaling["hours_per_euro"]["all_positive"]
        and all(
            denominator["all_positive_and_available"]
            for denominator in denominators.values()
        )
        and report["zero_self_employed_hours_count"] == 21
        and report["zero_self_employed_hours_zero_imputation_contribution"]
        and report["samples"]["primary_count"] == 21
        and report["samples"]["all_eligible_count"] == 74
        and report["samples"]["exclusion_count"] == 53
        and report["samples"]["upstream_retained"]
        and report["strata"]["stratum_sizes"] == [19, 18, 19, 18]
        and report["strata"]["tie_count"] == 0
        and report["strata"]["assignment_count"] == 74
        and report["contains_scores"] is False
    )


def _print_summary(
    report: dict[str, Any],
    stored_report: Path,
    stored_matched: bool | None,
) -> None:
    print(f"schema_version={report['schema_version']}")
    print(f"contains_scores={report['contains_scores']}")
    print(f"product_count={report['code_match']['product_count']}")
    print(f"provenance_all_matched={report['provenance']['all_matched']}")
    print(f"code_match_all_tables={report['code_match']['all_tables_match']}")
    print(f"leading_zeroes_preserved={report['code_match']['leading_zeroes_preserved']}")
    print(
        "inverse_max_abs_error="
        f"{report['inverse_check']['max_abs_error']!r}"
    )
    print(f"inverse_passed={report['inverse_check']['passed']}")
    print(
        "scaling_table27_passed="
        f"{report['thousands_scaling_check']['table27']['checks_passed']}"
    )
    print(
        "scaling_table29_passed="
        f"{report['thousands_scaling_check']['table29']['checks_passed']}"
    )
    print(
        "denominators_all_positive_and_available="
        f"{all(item['all_positive_and_available'] for item in report['denominators'].values())}"
    )
    print(f"zero_self_employed_hours={report['zero_self_employed_hours_count']}")
    print(f"primary_sample={report['samples']['primary_count']}")
    print(f"all_eligible={report['samples']['all_eligible_count']}")
    print(f"exclusions_from_primary={report['samples']['exclusion_count']}")
    print(f"stratum_sizes={report['strata']['stratum_sizes']}")
    print(f"strata_tie_count={report['strata']['tie_count']}")
    print(f"stored_report_present={stored_report.exists()}")
    if stored_matched is None:
        print("stored_report_matches=not_checked")
    else:
        print(f"stored_report_matches={stored_matched}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Validate the stored Austrian input-output extracts and print "
            "deterministic evidence without rewriting files unless --write-report is given."
        )
    )
    parser.add_argument(
        "--data-dir",
        default=None,
        help="directory containing extracts/ (default: directory of this module)",
    )
    parser.add_argument(
        "--report-path",
        default=None,
        help="validation report path to check or write (default: validation_report.json in data directory)",
    )
    parser.add_argument(
        "--write-report",
        action="store_true",
        help="write validation_report.json explicitly",
    )
    parser.add_argument(
        "--print-report",
        action="store_true",
        help="print the full deterministic validation report JSON to stdout",
    )
    args = parser.parse_args(argv)
    root = _resolve_root(args.data_dir)
    report = build_validation_report(root)
    rendered = validation_report_json(report)
    target = (
        Path(args.report_path).resolve()
        if args.report_path is not None
        else root / "validation_report.json"
    )
    if args.write_report:
        target.write_text(rendered, encoding="utf-8")
    stored_matched: bool | None = None
    if target.exists():
        stored_text = target.read_text(encoding="utf-8")
        if stored_text == rendered:
            stored_matched = True
        else:
            try:
                stored_matched = json.loads(stored_text) == report
            except json.JSONDecodeError:
                stored_matched = False
    if args.print_report:
        print(rendered, end="")
    _print_summary(report, target, stored_matched)
    valid = _report_valid(report)
    if stored_matched is False:
        print("error: stored validation_report.json differs from regenerated report", file=sys.stderr)
        return 1
    if not valid:
        print("error: validation checks failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
