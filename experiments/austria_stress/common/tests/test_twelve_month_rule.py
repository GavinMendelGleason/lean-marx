#!/usr/bin/env python3
"""The Eurostat reader decodes stored JSON-stat cells and annual means require all twelve months."""

import json
import math
import sys
import tempfile
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.austria_stress.common import (
    EurostatExtract,
    EurostatRow,
    annual_mean,
    read_eurostat_extract,
)


EXTRACT_FILES = ("sts_inppd_m.json", "sts_inpr_m.json")

EXPECTED_DIMENSIONS = (
    "freq",
    "indic_bt",
    "nace_r2",
    "s_adj",
    "unit",
    "geo",
    "time",
)

EXPECTED_C10_DIMENSIONS = {
    "sts_inppd_m.json": {
        "freq": "M",
        "indic_bt": "PRC_PRR_DOM",
        "nace_r2": "C10",
        "s_adj": "NSA",
        "unit": "I21",
        "geo": "AT",
    },
    "sts_inpr_m.json": {
        "freq": "M",
        "indic_bt": "PRD",
        "nace_r2": "C10",
        "s_adj": "CA",
        "unit": "I21",
        "geo": "AT",
    },
}

CONCRETE_ANCHORS = {
    "sts_inppd_m.json": {"2016-01": 91.2, "2022-01": 104.8},
    "sts_inpr_m.json": {"2016-01": 92.0},
}

SELECTED_PERIODS = (
    "2016-01",
    "2021-12",
    "2022-01",
    "2022-12",
    "2023-12",
)

COMPLETE_YEARS = tuple(range(2016, 2024))

TOLERANCE = 1e-12


def stored_extract_path(filename):
    return (
        REPO_ROOT
        / "experiments"
        / "austria_stress"
        / "pilot"
        / "extracts"
        / "eurostat"
        / filename
    )


def expected_periods():
    periods = []
    for year in range(2016, 2024):
        for month in range(1, 13):
            period = f"{year}-{month:02d}"
            if "2016-01" <= period <= "2023-12":
                periods.append(period)
    return tuple(periods)


def raw_metadata_codes(data, name):
    index = data["dimension"][name]["category"]["index"]
    size = data["size"][data["id"].index(name)]
    if isinstance(index, dict):
        codes = [None] * size
        for code, ordinal in index.items():
            codes[ordinal] = str(code)
    else:
        codes = [str(code) for code in index]
    assert all(code is not None for code in codes), (
        f"stored JSON-stat dimension {name!r} does not cover all {size} positions"
    )
    return codes


def raw_metadata(data):
    return {name: raw_metadata_codes(data, name) for name in data["id"]}


def flat_strides(data):
    sizes = data["size"]
    strides = [1] * len(sizes)
    for position in range(len(sizes) - 2, -1, -1):
        strides[position] = strides[position + 1] * sizes[position + 1]
    return strides


def flat_cell_index(data, codes, nace_code, period):
    ids = data["id"]
    strides = flat_strides(data)
    total = 0
    for position, name in enumerate(ids):
        if name == "time":
            ordinal = codes["time"].index(period)
        elif name == "nace_r2":
            ordinal = codes["nace_r2"].index(nace_code)
        else:
            assert data["size"][position] == 1, (
                f"stored JSON-stat dimension {name!r} has unexpected size "
                f"{data['size'][position]}"
            )
            ordinal = 0
        total += ordinal * strides[position]
    return total


def raw_cell_value(data, index):
    values = data["value"]
    if isinstance(values, list):
        return values[index]
    if str(index) in values:
        return values[str(index)]
    if index in values:
        return values[index]
    return None


def status_flagged_indices(data):
    raw_status = data.get("status")
    if raw_status is None:
        return {}
    if isinstance(raw_status, str):
        if not raw_status:
            return {}
        total = math.prod(data["size"])
        return {index: raw_status for index in range(total)}
    if isinstance(raw_status, list):
        return {
            index: code
            for index, code in enumerate(raw_status)
            if isinstance(code, str) and code
        }
    if isinstance(raw_status, dict):
        return {
            int(key): code
            for key, code in raw_status.items()
            if isinstance(code, str) and code
        }
    raise AssertionError(f"unexpected stored status form {type(raw_status).__name__}")


def raw_monthly_value(data, codes, flagged, nace_code, period):
    index = flat_cell_index(data, codes, nace_code, period)
    assert index not in flagged, (
        f"raw cell for {nace_code} {period} is status-flagged and must be omitted"
    )
    value = raw_cell_value(data, index)
    assert value is not None, (
        f"raw cell for {nace_code} {period} is unexpectedly absent"
    )
    return float(value)


def check_stored_window(filename, data, codes):
    periods = expected_periods()
    assert len(periods) == 96, (
        f"expected 96 complete stored months, got {len(periods)}"
    )
    stored_time = codes["time"]
    assert len(stored_time) == 96, (
        f"{filename}: stored time dimension has {len(stored_time)} codes, "
        "expected 96 months 2016-01..2023-12"
    )
    assert tuple(stored_time) == periods, (
        f"{filename}: stored time codes {stored_time!r} do not equal the "
        "96 periods 2016-01..2023-12"
    )
    assert all(code < "2024-01" for code in stored_time), (
        f"{filename}: stored time codes contain a period at or after 2024-01: "
        f"{sorted(code for code in stored_time if code >= '2024-01')!r}"
    )
    assert "status" not in data, (
        f"{filename}: stored extract unexpectedly has a status map"
    )
    values = data["value"]
    assert len(values) == 22 * 96, (
        f"{filename}: stored value map has {len(values)} cells, expected 2112"
    )


def check_parsed_structure(filename, extract, data, codes):
    check_stored_window(filename, data, codes)
    assert isinstance(extract, EurostatExtract), (
        f"{filename}: read_eurostat_extract returned {type(extract).__name__}, "
        "expected EurostatExtract"
    )
    assert extract.dimensions == EXPECTED_DIMENSIONS, (
        f"{filename}: dimensions are {extract.dimensions!r}, "
        f"expected {EXPECTED_DIMENSIONS!r}"
    )
    assert len(extract.rows) == 22, (
        f"{filename}: expected 22 EurostatRows, got {len(extract.rows)}"
    )
    stored_nace = codes["nace_r2"]
    assert len(stored_nace) == 22, (
        f"{filename}: stored nace_r2 dimension has {len(stored_nace)} codes, expected 22"
    )
    row_nace = [row.dimensions.get("nace_r2") for row in extract.rows]
    assert len(set(row_nace)) == 22 and set(row_nace) == set(stored_nace), (
        f"{filename}: row nace_r2 codes {sorted(row_nace)} do not equal the "
        f"stored 22-row set {sorted(stored_nace)}"
    )

    expected_c10 = EXPECTED_C10_DIMENSIONS[filename]
    c10_rows = [
        row for row in extract.rows if row.dimensions.get("nace_r2") == "C10"
    ]
    assert len(c10_rows) == 1, (
        f"{filename}: expected one C10 row, got {len(c10_rows)}"
    )
    c10 = c10_rows[0]
    assert isinstance(c10, EurostatRow), (
        f"{filename}: C10 row is {type(c10).__name__}, expected EurostatRow"
    )
    assert c10.dimensions == expected_c10, (
        f"{filename}: C10 dimensions are {c10.dimensions!r}, expected {expected_c10!r}"
    )
    for name, value in c10.dimensions.items():
        assert value in codes[name], (
            f"{filename}: C10 dimension {name!r} value {value!r} is not in the "
            f"stored category codes {codes[name]!r}"
        )
    for period, expected_value in CONCRETE_ANCHORS[filename].items():
        assert abs(c10.values[period] - expected_value) <= TOLERANCE, (
            f"{filename}: C10 values[{period!r}] is {c10.values[period]!r}, "
            f"expected stored value {expected_value!r}"
        )
        raw_value = raw_monthly_value(data, codes, status_flagged_indices(data), "C10", period)
        assert abs(c10.values[period] - raw_value) <= TOLERANCE, (
            f"{filename}: C10 values[{period!r}] is {c10.values[period]!r}, "
            f"raw stored cell is {raw_value!r}"
        )


def check_reader_binding_and_omissions(filename, extract, data, codes):
    periods = expected_periods()
    assert len(periods) == 96, f"expected 96 complete stored months, got {len(periods)}"
    flagged = status_flagged_indices(data)

    for row in extract.rows:
        nace = row.dimensions["nace_r2"]
        assert len(row.values) == 96, (
            f"{filename} {nace}: expected 96 period values, got {len(row.values)}"
        )
        assert set(row.values) == set(periods), (
            f"{filename} {nace}: period keys differ from 2016-01..2023-12; "
            f"missing {sorted(set(periods) - set(row.values))}, "
            f"extra {sorted(set(row.values) - set(periods))}"
        )
        for period in row.values:
            assert period < "2024-01", (
                f"{filename} {nace}: reader returned post-2023 period {period}"
            )
        for period in ("2024-01", "2025-12", "2026-09", "2026-10"):
            assert period not in row.values, (
                f"{filename} {nace}: later period {period} must be absent"
            )

        for period, value in row.values.items():
            assert isinstance(value, (int, float)) and not isinstance(value, bool), (
                f"{filename} {nace} {period}: value {value!r} is not numeric"
            )
            assert math.isfinite(float(value)), (
                f"{filename} {nace} {period}: value {value!r} is not finite"
            )
            index = flat_cell_index(data, codes, nace, period)
            raw_value = raw_monthly_value(data, codes, flagged, nace, period)
            assert float(value) == raw_value, (
                f"{filename} {nace} {period}: reader value {value!r} differs from "
                f"raw JSON-stat cell {raw_value!r} at flat index {index}"
            )

        for period in SELECTED_PERIODS:
            index = flat_cell_index(data, codes, nace, period)
            raw_value = raw_monthly_value(data, codes, flagged, nace, period)
            assert period in row.values, (
                f"{filename} {nace}: selected stored period {period} is missing"
            )
            assert float(row.values[period]) == raw_value, (
                f"{filename} {nace} {period}: reader value {row.values[period]!r} "
                f"differs from raw JSON-stat cell {raw_value!r} at flat index {index}"
            )


def check_complete_annual_means(filename, extract, data, codes):
    flagged = status_flagged_indices(data)
    for row in extract.rows:
        nace = row.dimensions["nace_r2"]
        for year in COMPLETE_YEARS:
            monthly = [
                raw_monthly_value(
                    data, codes, flagged, nace, f"{year}-{month:02d}"
                )
                for month in range(1, 13)
            ]
            expected_mean = sum(monthly) / 12.0
            row_mean = row.annual_mean(year)
            free_mean = annual_mean(row.values, year)
            assert abs(row_mean - expected_mean) <= TOLERANCE, (
                f"{filename} {nace} {year}: row.annual_mean is {row_mean!r}, "
                f"expected raw stored mean {expected_mean!r}"
            )
            assert abs(free_mean - expected_mean) <= TOLERANCE, (
                f"{filename} {nace} {year}: annual_mean(values, year) is "
                f"{free_mean!r}, expected raw stored mean {expected_mean!r}"
            )
            string_mean = row.annual_mean(str(year))
            assert abs(string_mean - row_mean) <= TOLERANCE, (
                f"{filename} {nace} {year}: string year mean {string_mean!r} "
                f"differs from integer year mean {row_mean!r}"
            )
            assert abs(annual_mean(row.values, str(year)) - free_mean) <= TOLERANCE, (
                f"{filename} {nace} {year}: free annual_mean string year differs "
                "from integer year"
            )

    c10 = next(row for row in extract.rows if row.dimensions["nace_r2"] == "C10")
    anchor = c10.annual_mean(2022)
    raw_expected = (
        sum(
            raw_monthly_value(data, codes, flagged, "C10", f"2022-{month:02d}")
            for month in range(1, 13)
        )
        / 12.0
    )
    if filename == "sts_inppd_m.json":
        assert abs(anchor - 114.70833333333333) <= 1e-9, (
            f"{filename}: C10 2022 annual mean is {anchor!r}, "
            "expected 114.70833333333333"
        )
    assert abs(anchor - raw_expected) <= TOLERANCE, (
        f"{filename}: C10 2022 annual mean {anchor!r} differs from raw stored "
        f"mean {raw_expected!r}"
    )


def expect_missing_year_error(callable_, year_text, missing_months):
    try:
        value = callable_()
    except ValueError as exc:
        message = str(exc)
        assert year_text in message, (
            f"incomplete-year ValueError must name year {year_text}, got {message!r}"
        )
        for month in missing_months:
            assert month in message, (
                f"incomplete-year ValueError must name missing month {month}, "
                f"got {message!r}"
            )
    else:
        raise AssertionError(
            f"annual_mean for {year_text} returned {value!r} instead of raising "
            f"ValueError naming missing months {missing_months}"
        )


def check_incomplete_year_rule():
    complete_mapping = {f"2022-{month:02d}": float(month) for month in range(1, 13)}
    complete_mean = annual_mean(complete_mapping, 2022)
    assert complete_mean == 6.5, (
        f"annual_mean on twelve months 1..12 returned {complete_mean!r}, expected 6.5"
    )

    incomplete_mapping = dict(complete_mapping)
    del incomplete_mapping["2022-07"]
    expect_missing_year_error(
        lambda: annual_mean(incomplete_mapping, 2022),
        "2022",
        ("2022-07",),
    )
    synthetic_row = EurostatRow(
        dimensions={"nace_r2": "C10"}, values=incomplete_mapping
    )
    expect_missing_year_error(
        lambda: synthetic_row.annual_mean(2022),
        "2022",
        ("2022-07",),
    )


def check_synthetic_omission_fixture():
    fixture = {
        "version": "2.0",
        "class": "dataset",
        "id": ["nace_r2", "time"],
        "size": [1, 6],
        "dimension": {
            "nace_r2": {"category": {"index": {"C10": 0}}},
            "time": {
                "category": {
                    "index": {
                        "2022-01": 0,
                        "2022-02": 1,
                        "2022-03": 2,
                        "2022-04": 3,
                        "2022-05": 4,
                        "2022-06": 5,
                    }
                }
            },
        },
        "value": {"0": 100.0, "1": 101.0, "2": None, "3": "n/a", "4": 104.0},
        "status": {"1": "p"},
    }
    with tempfile.TemporaryDirectory() as temp_dir:
        fixture_path = Path(temp_dir) / "synthetic_omissions.json"
        fixture_path.write_text(json.dumps(fixture), encoding="utf-8")
        extract = read_eurostat_extract(fixture_path)
        temp_path = Path(temp_dir)
    assert not temp_path.exists(), (
        f"synthetic fixture temporary directory {temp_path} was not removed on exit"
    )
    assert isinstance(extract, EurostatExtract), (
        f"synthetic fixture: read_eurostat_extract returned "
        f"{type(extract).__name__}, expected EurostatExtract"
    )
    assert extract.dimensions == ("nace_r2", "time"), (
        f"synthetic fixture: dimensions are {extract.dimensions!r}, "
        "expected ('nace_r2', 'time')"
    )
    assert len(extract.rows) == 1, (
        f"synthetic fixture: expected 1 row, got {len(extract.rows)}"
    )
    row = extract.rows[0]
    assert row.dimensions == {"nace_r2": "C10"}, (
        f"synthetic fixture: row dimensions are {row.dimensions!r}, "
        "expected {'nace_r2': 'C10'}"
    )
    assert row.values == {"2022-01": 100.0, "2022-05": 104.0}, (
        f"synthetic fixture: row values are {row.values!r}, expected "
        "{'2022-01': 100.0, '2022-05': 104.0}"
    )
    for period in ("2022-02", "2022-03", "2022-04", "2022-06"):
        assert period not in row.values, (
            f"synthetic fixture: omitted period {period} is present in row values"
        )
    expect_missing_year_error(
        lambda: annual_mean(row.values, 2022),
        "2022",
        ("2022-02", "2022-03", "2022-04", "2022-06"),
    )


def main():
    extracts = {}
    raw_data = {}
    raw_codes = {}
    for filename in EXTRACT_FILES:
        path = stored_extract_path(filename)
        raw = json.loads(path.read_text(encoding="utf-8"))
        data_codes = raw_metadata(raw)
        extract = read_eurostat_extract(path)
        check_parsed_structure(filename, extract, raw, data_codes)
        check_reader_binding_and_omissions(filename, extract, raw, data_codes)
        check_complete_annual_means(filename, extract, raw, data_codes)
        extracts[filename] = extract
        raw_data[filename] = raw
        raw_codes[filename] = data_codes
    check_incomplete_year_rule()
    check_synthetic_omission_fixture()
    print(
        "ok: both stored Eurostat extracts decode 22 rows of 96 month cells (2016-01..2023-12) with no later periods, complete 2016-2023 annual means, synthetic absent/null/status-flagged/non-numeric cells omitted, and a synthetic incomplete year rejected by ValueError"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
