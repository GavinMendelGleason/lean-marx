#!/usr/bin/env python3
"""Offline reader for the stored Austria monthly producer price panel.

This module reads only local stored files.  It verifies the manifest hash,
parses the JSON-stat extract through the shared reader without interpolation,
and exposes frozen origin slices and supplier terms defined in DESIGN.md.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib
import json
import math
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping, Union

PANEL_DIR = Path(__file__).resolve().parent
REPO_ROOT = PANEL_DIR.parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.austria_stress.common import (
    MANUFACTURING_DIVISIONS,
    load_product_table,
    manufacturing_crosswalk,
    read_eurostat_extract,
)

DATA_PATH = PANEL_DIR / "data" / "sts_inppd_m.json"
MANIFEST_PATH = PANEL_DIR / "data" / "manifest.json"
DIVISIONS = MANUFACTURING_DIVISIONS
UTILITY_DIVISION = "D35"
PERIOD_START = "2016-01"
PERIOD_END = "2025-12"
TABLE32_PATH = (
    REPO_ROOT
    / "experiments"
    / "austria_stress"
    / "pilot"
    / "extracts"
    / "statistik_austria"
    / "E_tab32.xlsx"
)

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_PERIOD_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


@dataclass(frozen=True)
class MonthlyPanel:
    """Monthly price values by division and period."""

    values: Mapping[str, Mapping[str, float]]
    periods: tuple[str, ...]

    def series(self, division: str) -> Mapping[str, float]:
        try:
            return self.values[division]
        except KeyError:
            raise KeyError(f"unknown division {division!r}") from None

    def value(self, division: str, period: str) -> float:
        series = self.series(division)
        try:
            return series[period]
        except KeyError:
            raise KeyError(
                f"missing period {period!r} for division {division!r}"
            ) from None


@dataclass(frozen=True)
class OriginSlice:
    """Predictors and target for one customer division at one forecast origin."""

    origin: str
    division: str
    predictors: Mapping[str, float]
    predictor_months: tuple[str, str]
    target_month: str
    target_value: float


def month_shift(period: str, months: int) -> str:
    """Shift a ``YYYY-MM`` calendar month by ``months`` months."""

    match = _PERIOD_RE.match(period)
    if match is None:
        raise ValueError(f"invalid period {period!r}; expected YYYY-MM")
    year = int(match.group(1))
    month = int(match.group(2))
    total = year * 12 + (month - 1) + int(months)
    if total < 0:
        raise ValueError(f"period {period!r} shifted by {months} is out of range")
    shifted_year, month_index = divmod(total, 12)
    return f"{shifted_year:04d}-{month_index + 1:02d}"


def _month_sequence(start: str, end: str) -> tuple[str, ...]:
    current = month_shift(start, 0)
    stop = month_shift(end, 0)
    if current > stop:
        raise ValueError(f"period start {start!r} is after end {end!r}")
    periods = [current]
    while current < stop:
        current = month_shift(current, 1)
        periods.append(current)
    return tuple(periods)


def load_manifest(path: Union[str, Path] = MANIFEST_PATH) -> dict:
    """Load and validate the extract manifest."""

    manifest_path = Path(path)
    if not manifest_path.is_file():
        raise FileNotFoundError(f"manifest is not a readable file: {manifest_path}")
    with manifest_path.open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    if not isinstance(manifest, dict):
        raise ValueError(f"{manifest_path}: manifest JSON root is not an object")
    if manifest.get("schema_version") != 1:
        raise ValueError(
            f"{manifest_path}: expected schema_version 1, got "
            f"{manifest.get('schema_version')!r}"
        )
    extracts = manifest.get("extracts")
    if not isinstance(extracts, list) or len(extracts) != 1:
        raise ValueError(
            f"{manifest_path}: expected exactly one extract entry in 'extracts'"
        )
    entry = extracts[0]
    if not isinstance(entry, dict):
        raise ValueError(f"{manifest_path}: extract entry is not an object")
    for key in ("source_url", "fetch_date_utc", "response_format"):
        value = entry.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{manifest_path}: extract entry missing {key!r}")
    try:
        parsed_date = datetime.fromisoformat(
            entry["fetch_date_utc"].replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise ValueError(
            f"{manifest_path}: fetch_date_utc is not an ISO timestamp: "
            f"{entry['fetch_date_utc']!r}"
        ) from exc
    if parsed_date.tzinfo is None or parsed_date.utcoffset() != timezone.utc.utcoffset(
        parsed_date
    ):
        raise ValueError(
            f"{manifest_path}: fetch_date_utc must be a UTC timestamp: "
            f"{entry['fetch_date_utc']!r}"
        )
    sha256 = entry.get("sha256")
    if not isinstance(sha256, str) or _SHA256_RE.match(sha256) is None:
        raise ValueError(
            f"{manifest_path}: sha256 must be lowercase 64-hex, got {sha256!r}"
        )
    metadata = entry.get("response_metadata")
    if not isinstance(metadata, dict):
        raise ValueError(
            f"{manifest_path}: extract entry missing response_metadata object"
        )
    limit_text = entry.get("publication_revision_limits")
    if not isinstance(limit_text, str) or not limit_text.strip():
        limit_text = entry.get("not_exposed")
    if not isinstance(limit_text, str) or not limit_text.strip():
        raise ValueError(
            f"{manifest_path}: extract entry missing publication_revision_limits "
            "or not_exposed statement"
        )
    return manifest


def verify_extract(
    manifest: Union[dict, str, Path, None] = None,
    data_path: Union[str, Path] = DATA_PATH,
) -> bytes:
    """Verify the stored extract bytes against the manifest SHA-256."""

    if manifest is None:
        manifest = load_manifest()
    elif isinstance(manifest, (str, Path)):
        manifest = load_manifest(manifest)
    entry = manifest["extracts"][0]
    extract_path = Path(data_path)
    if not extract_path.is_file():
        raise FileNotFoundError(
            f"Eurostat extract is not a readable file: {extract_path}"
        )
    raw = extract_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    expected = entry["sha256"]
    if digest != expected:
        raise ValueError(
            f"{extract_path}: sha256 {digest} does not match manifest {expected}"
        )
    return raw


def load_panel(
    manifest_path: Union[str, Path] = MANIFEST_PATH,
    data_path: Union[str, Path] = DATA_PATH,
) -> MonthlyPanel:
    """Verify and load the complete 22-division monthly panel offline."""

    manifest = load_manifest(manifest_path)
    verify_extract(manifest=manifest, data_path=data_path)
    extract = read_eurostat_extract(Path(data_path))

    expected_divisions = tuple(MANUFACTURING_DIVISIONS) + (UTILITY_DIVISION,)
    expected_periods = _month_sequence(PERIOD_START, PERIOD_END)
    expected_period_set = set(expected_periods)
    rows_by_division = {}
    for row in extract.rows:
        division = row.dimensions.get("nace_r2")
        if division is None:
            raise ValueError("extract row is missing the nace_r2 dimension")
        if division not in expected_divisions:
            raise ValueError(f"unexpected nace_r2 division {division!r} in extract")
        if division in rows_by_division:
            raise ValueError(f"duplicate extract row for division {division!r}")
        rows_by_division[division] = row

    missing_divisions = [
        division
        for division in expected_divisions
        if division not in rows_by_division
    ]
    if missing_divisions:
        raise ValueError(
            "extract is missing divisions: " + ", ".join(missing_divisions)
        )

    values: dict[str, dict[str, float]] = {}
    for division in expected_divisions:
        row = rows_by_division[division]
        extra_periods = sorted(set(row.values) - expected_period_set)
        if extra_periods:
            raise ValueError(
                f"division {division} has unexpected periods: "
                + ", ".join(extra_periods)
            )
        monthly: dict[str, float] = {}
        missing_cells: list[str] = []
        nonfinite_cells: list[str] = []
        for period in expected_periods:
            if period not in row.values:
                missing_cells.append(f"{division}@{period}")
                continue
            value = row.values[period]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
            ):
                nonfinite_cells.append(f"{division}@{period}")
                continue
            monthly[period] = float(value)
        if missing_cells or nonfinite_cells:
            parts = []
            if missing_cells:
                parts.append("missing " + ", ".join(missing_cells))
            if nonfinite_cells:
                parts.append("non-finite " + ", ".join(nonfinite_cells))
            raise ValueError(
                f"incomplete panel for {division}: " + "; ".join(parts)
            )
        values[division] = monthly

    return MonthlyPanel(values=values, periods=expected_periods)


def _require_value(panel: MonthlyPanel, division: str, period: str) -> float:
    try:
        value = panel.value(division, period)
    except KeyError:
        raise ValueError(
            f"missing observation for {division} at {period}"
        ) from None
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
    ):
        raise ValueError(f"non-finite observation for {division} at {period}")
    return float(value)


def growth(panel: MonthlyPanel, division: str, origin: str) -> float:
    """Three-month log price growth in percentage points at ``origin``."""

    prior = month_shift(origin, -3)
    current_value = _require_value(panel, division, origin)
    prior_value = _require_value(panel, division, prior)
    if current_value <= 0 or prior_value <= 0:
        raise ValueError(
            f"non-positive observation for {division} at {origin} or {prior}"
        )
    return 100.0 * math.log(current_value / prior_value)


def load_supplier_terms(
    table32_path: Union[str, Path] = TABLE32_PATH,
) -> dict:
    """Read 2019 table 32 supplier weights and utility shares."""

    table = load_product_table(table32_path)
    crosswalk = manufacturing_crosswalk(table.product_codes)
    codes = [str(code).strip() for code in table.product_codes]
    utility_matches = [
        index for index, code in enumerate(codes) if code == "35"
    ]
    if len(utility_matches) != 1:
        raise ValueError(
            f"utility product code '35' must match exactly one row; "
            f"matches: {utility_matches}"
        )
    utility_index = utility_matches[0]
    coefficients = table.coefficients
    supplier_weights: dict[str, dict[str, float]] = {}
    d_utility: dict[str, float] = {}
    m: dict[str, float] = {}
    for customer in MANUFACTURING_DIVISIONS:
        customer_index = crosswalk[customer]
        weights: dict[str, float] = {}
        for supplier in MANUFACTURING_DIVISIONS:
            if supplier == customer:
                continue
            weight = float(coefficients[crosswalk[supplier], customer_index])
            if not math.isfinite(weight):
                raise ValueError(
                    f"non-finite supplier weight for {supplier} -> {customer}"
                )
            weights[supplier] = weight
        supplier_weights[customer] = weights
        utility_share = float(coefficients[utility_index, customer_index])
        if not math.isfinite(utility_share):
            raise ValueError(f"non-finite utility share for {customer}")
        d_utility[customer] = utility_share
        m[customer] = math.fsum(weights.values())
    return {
        "supplier_weights": supplier_weights,
        "d_utility": d_utility,
        "m": m,
    }


def origin_slice(
    panel: MonthlyPanel,
    origin: str,
    division: str,
    terms: Union[dict, None] = None,
) -> OriginSlice:
    """Build predictors using prices through ``origin`` and the t+3 target."""

    if division not in MANUFACTURING_DIVISIONS:
        raise ValueError(f"unknown customer division {division!r}")
    if terms is None:
        terms = load_supplier_terms()
    origin = month_shift(origin, 0)
    prior = month_shift(origin, -3)
    target_month = month_shift(origin, 3)

    weights = terms["supplier_weights"].get(division)
    if not isinstance(weights, Mapping):
        raise ValueError(f"supplier terms missing customer division {division!r}")
    expected_suppliers = [
        supplier
        for supplier in MANUFACTURING_DIVISIONS
        if supplier != division
    ]
    if list(weights.keys()) != expected_suppliers:
        raise ValueError(
            f"supplier set for {division} does not match the 20 other divisions"
        )

    own_growth = growth(panel, division, origin)
    supplier_growths = {
        supplier: growth(panel, supplier, origin)
        for supplier in expected_suppliers
    }
    leave_customer_out_mean = math.fsum(
        supplier_growths.values()
    ) / len(expected_suppliers)
    utility_growth = growth(panel, UTILITY_DIVISION, origin)
    d_value = float(terms["d_utility"][division])
    m_value = float(terms["m"][division])
    network_term = math.fsum(
        weights[supplier] * (supplier_growths[supplier] - leave_customer_out_mean)
        for supplier in expected_suppliers
    )
    predictors = {
        "own_growth": own_growth,
        "leave_customer_out_mean": leave_customer_out_mean,
        "utility_growth": utility_growth,
        "utility_interaction": d_value * utility_growth,
        "pooled_supplier_term": m_value * leave_customer_out_mean,
        "network_term": network_term,
    }
    current_value = _require_value(panel, division, origin)
    target_value_at_month = _require_value(panel, division, target_month)
    if current_value <= 0 or target_value_at_month <= 0:
        raise ValueError(
            f"non-positive observation for {division} at {origin} or "
            f"{target_month}"
        )
    target_value = 100.0 * math.log(target_value_at_month / current_value)
    return OriginSlice(
        origin=origin,
        division=division,
        predictors=predictors,
        predictor_months=(prior, origin),
        target_month=target_month,
        target_value=target_value,
    )
