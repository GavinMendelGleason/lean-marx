"""Reader for stored Eurostat dissemination JSON-stat 2.0 monthly extracts.

The reader parses one stored JSON response from an explicit local path, decodes
the flat ``value`` map as mixed-radix coordinates over the dimensions in ``id``
order, and groups the cells into one ``EurostatRow`` per combination of
non-time dimensions.  Missing, null, status-flagged and non-numeric cells are
omitted without interpolation.
"""

from __future__ import annotations

import itertools
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Union

TIME_DIMENSION = "time"
MONTH_COUNT = 12


def annual_mean(values: Mapping[str, float], year: Union[int, str]) -> float:
    """Return the arithmetic mean of the twelve monthly values for ``year``.

    All twelve ``"YYYY-01"``..``"YYYY-12"`` keys must be present with finite
    numeric values; otherwise a ``ValueError`` naming the year and the missing
    months is raised.  No interpolation is performed.
    """

    year_text = str(year).strip()
    if len(year_text) != 4 or not year_text.isdigit():
        raise ValueError(f"year must be a four-digit year, got {year!r}")
    months = [f"{year_text}-{month:02d}" for month in range(1, MONTH_COUNT + 1)]
    missing: list[str] = []
    total = 0.0
    for month in months:
        if month not in values:
            missing.append(month)
            continue
        value = values[month]
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(float(value))
        ):
            missing.append(month)
            continue
        total += float(value)
    if missing:
        raise ValueError(
            f"annual mean for {year_text} requires all twelve months; "
            f"missing: {', '.join(missing)}"
        )
    return total / MONTH_COUNT


@dataclass(frozen=True)
class EurostatRow:
    """One monthly series: non-time dimension codes and period values."""

    dimensions: dict[str, str]
    values: dict[str, float]

    def annual_mean(self, year: Union[int, str]) -> float:
        return annual_mean(self.values, year)


@dataclass(frozen=True)
class EurostatExtract:
    """Parsed JSON-stat extract with its dimension names and rows in order."""

    dimensions: tuple[str, ...]
    rows: tuple[EurostatRow, ...]

    def series(self, **filters: str) -> tuple[EurostatRow, ...]:
        """Return the rows matching every given non-time dimension code."""

        allowed = set(self.dimensions) - {TIME_DIMENSION}
        for name in filters:
            if name == TIME_DIMENSION:
                raise ValueError(
                    "series filters select non-time dimensions; periods are "
                    "keys of EurostatRow.values"
                )
            if name not in allowed:
                raise ValueError(
                    f"unknown dimension {name!r}; available dimensions: "
                    f"{sorted(allowed)}"
                )
        matches = tuple(
            row
            for row in self.rows
            if all(row.dimensions.get(name) == value for name, value in filters.items())
        )
        if not matches:
            raise ValueError(f"no series matches filters {filters!r}")
        return matches


def _category_codes(
    dimension_name: str,
    dimension_data: object,
    size: int,
    extract_path: Path,
) -> list[str]:
    if not isinstance(dimension_data, dict):
        raise ValueError(
            f"{extract_path}: dimension {dimension_name!r} is not a JSON object"
        )
    category = dimension_data.get("category")
    if not isinstance(category, dict):
        raise ValueError(
            f"{extract_path}: dimension {dimension_name!r} has no category object"
        )
    index = category.get("index")
    codes: list[str | None] = [None] * size
    if isinstance(index, list):
        if len(index) != size:
            raise ValueError(
                f"{extract_path}: dimension {dimension_name!r} index list has "
                f"{len(index)} entries, expected {size}"
            )
        for ordinal, code in enumerate(index):
            codes[ordinal] = str(code)
    elif isinstance(index, dict):
        for code, ordinal in index.items():
            if isinstance(ordinal, bool) or not isinstance(ordinal, int):
                raise ValueError(
                    f"{extract_path}: dimension {dimension_name!r} category "
                    f"position for {code!r} is not an integer: {ordinal!r}"
                )
            if ordinal < 0 or ordinal >= size:
                raise ValueError(
                    f"{extract_path}: dimension {dimension_name!r} category "
                    f"position {ordinal} for {code!r} is outside 0..{size - 1}"
                )
            if codes[ordinal] is not None:
                raise ValueError(
                    f"{extract_path}: dimension {dimension_name!r} has duplicate "
                    f"category position {ordinal}"
                )
            codes[ordinal] = str(code)
    else:
        raise ValueError(
            f"{extract_path}: dimension {dimension_name!r} category index has "
            f"unsupported form {type(index).__name__}"
        )
    if any(code is None for code in codes):
        raise ValueError(
            f"{extract_path}: dimension {dimension_name!r} category index does "
            f"not cover all {size} positions"
        )
    return [str(code) for code in codes]


def _parse_status_indices(
    raw_status: object,
    total_cells: int,
    extract_path: Path,
) -> set[int]:
    flagged: set[int] = set()
    if raw_status is None:
        return flagged
    if isinstance(raw_status, str):
        if raw_status:
            flagged.update(range(total_cells))
        return flagged
    if isinstance(raw_status, list):
        if len(raw_status) != total_cells:
            raise ValueError(
                f"{extract_path}: status array has {len(raw_status)} entries, "
                f"expected {total_cells}"
            )
        items = enumerate(raw_status)
    elif isinstance(raw_status, dict):
        items = []
        for key, code in raw_status.items():
            try:
                index = int(key)
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"{extract_path}: status key {key!r} is not an integer index"
                ) from exc
            if index < 0 or index >= total_cells:
                raise ValueError(
                    f"{extract_path}: status index {index} is outside "
                    f"0..{total_cells - 1}"
                )
            items.append((index, code))
    else:
        raise ValueError(
            f"{extract_path}: status must be a string, array or object, got "
            f"{type(raw_status).__name__}"
        )
    for index, code in items:
        if code is None:
            continue
        if not isinstance(code, str):
            raise ValueError(
                f"{extract_path}: status at index {index} is not a string: "
                f"{code!r}"
            )
        if code:
            flagged.add(index)
    return flagged


def _parse_value_map(
    raw_values: object,
    total_cells: int,
    extract_path: Path,
    status_flagged: set[int],
) -> dict[int, float]:
    parsed: dict[int, float] = {}
    if isinstance(raw_values, list):
        if len(raw_values) != total_cells:
            raise ValueError(
                f"{extract_path}: value array has {len(raw_values)} entries, "
                f"expected {total_cells}"
            )
        items = enumerate(raw_values)
    elif isinstance(raw_values, dict):
        items = []
        for key, value in raw_values.items():
            try:
                index = int(key)
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"{extract_path}: value key {key!r} is not an integer index"
                ) from exc
            if index < 0 or index >= total_cells:
                raise ValueError(
                    f"{extract_path}: value index {index} is outside "
                    f"0..{total_cells - 1}"
                )
            items.append((index, value))
    else:
        raise ValueError(
            f"{extract_path}: value must be an array or object, got "
            f"{type(raw_values).__name__}"
        )
    for index, value in items:
        if index in status_flagged:
            continue
        if value is None or isinstance(value, bool):
            continue
        if not isinstance(value, (int, float)):
            continue
        number = float(value)
        if not math.isfinite(number):
            continue
        parsed[index] = number
    return parsed


def read_eurostat_extract(path: Union[str, Path]) -> EurostatExtract:
    """Parse one stored Eurostat JSON-stat 2.0 response from a local path."""

    extract_path = Path(path)
    if not extract_path.is_file():
        raise FileNotFoundError(f"Eurostat extract is not a readable file: {extract_path}")
    with extract_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)

    if not isinstance(data, dict):
        raise ValueError(f"{extract_path}: JSON root is not an object")
    if data.get("class") != "dataset":
        raise ValueError(
            f"{extract_path}: expected JSON-stat dataset class, got "
            f"{data.get('class')!r}"
        )
    version = data.get("version")
    if not isinstance(version, str) or not version.startswith("2."):
        raise ValueError(
            f"{extract_path}: expected JSON-stat version 2.x, got {version!r}"
        )

    ids = data.get("id")
    sizes = data.get("size")
    dimension_data = data.get("dimension")
    if not isinstance(ids, list) or not all(isinstance(name, str) for name in ids):
        raise ValueError(f"{extract_path}: 'id' must be a list of dimension names")
    if not isinstance(sizes, list) or not all(
        isinstance(size, int) and not isinstance(size, bool) and size > 0
        for size in sizes
    ):
        raise ValueError(f"{extract_path}: 'size' must be a list of positive integers")
    if len(ids) != len(sizes):
        raise ValueError(
            f"{extract_path}: 'id' has {len(ids)} dimensions but 'size' has "
            f"{len(sizes)}"
        )
    if len(set(ids)) != len(ids):
        raise ValueError(f"{extract_path}: duplicate dimension names in 'id'")
    if not isinstance(dimension_data, dict):
        raise ValueError(f"{extract_path}: 'dimension' must be an object")
    if TIME_DIMENSION not in ids:
        raise ValueError(
            f"{extract_path}: JSON-stat extract has no {TIME_DIMENSION!r} dimension"
        )

    category_codes = []
    for name, size in zip(ids, sizes):
        if name not in dimension_data:
            raise ValueError(f"{extract_path}: missing dimension {name!r} metadata")
        category_codes.append(
            _category_codes(name, dimension_data[name], size, extract_path)
        )

    total_cells = math.prod(sizes)
    status_flagged = _parse_status_indices(
        data.get("status"), total_cells, extract_path
    )
    values_by_index = _parse_value_map(
        data.get("value"), total_cells, extract_path, status_flagged
    )

    strides: list[int] = [1] * len(sizes)
    for position in range(len(sizes) - 2, -1, -1):
        strides[position] = strides[position + 1] * sizes[position + 1]

    time_position = ids.index(TIME_DIMENSION)
    time_codes = category_codes[time_position]
    time_stride = strides[time_position]
    non_time_positions = [
        position for position in range(len(ids)) if position != time_position
    ]

    rows: list[EurostatRow] = []
    ranges = [range(sizes[position]) for position in non_time_positions]
    for ordinals in itertools.product(*ranges):
        base_index = 0
        dimensions: dict[str, str] = {}
        for position, ordinal in zip(non_time_positions, ordinals):
            base_index += ordinal * strides[position]
            dimensions[ids[position]] = category_codes[position][ordinal]
        monthly: dict[str, float] = {}
        for time_ordinal, period in enumerate(time_codes):
            cell_index = base_index + time_ordinal * time_stride
            if cell_index in values_by_index:
                monthly[period] = values_by_index[cell_index]
        rows.append(EurostatRow(dimensions=dimensions, values=monthly))

    return EurostatExtract(dimensions=tuple(ids), rows=tuple(rows))
