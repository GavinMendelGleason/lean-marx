#!/usr/bin/env python3
"""Offline deterministic supplier-identity timing scorecard.

Implements the frozen design in ``../panel/DESIGN.md`` using the stored panel
and supplier terms through ``../panel/panel.py``.  No network, no LLM, no Lean.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import csv
import hashlib
import io
import json
import math
import random
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.austria_stress.common import MANUFACTURING_DIVISIONS
from experiments.austria_stress.timing.panel import panel as panel_module

DIVISIONS = tuple(MANUFACTURING_DIVISIONS)
UTILITY_DIVISION = panel_module.UTILITY_DIVISION
SCHEMA_VERSION = 1
SHUFFLE_SEED = 3519
SHUFFLE_DRAWS = 1000
RELATIVE_IMPROVEMENT_MIN = 0.05
SHUFFLE_BEATS_MIN = 950

INITIAL_FIT_TARGET_CUTOFF = "2021-12"
FRESH_FIT_TARGET_CUTOFF = "2023-12"
EPISODE_EVAL_ORIGIN_START = "2021-10"
EPISODE_EVAL_ORIGIN_END = "2023-09"
FRESH_EVAL_ORIGIN_START = "2024-01"
FRESH_EVAL_ORIGIN_END = "2025-09"

WINDOW_NAMES = (
    "fit_through_2021_12",
    "fit_through_2023_12",
    "episode_2022_23_eval",
    "fresh_eval",
)
WINDOW_RANGES = {
    "fit_through_2021_12": (
        panel_module.month_shift(panel_module.PERIOD_START, 3),
        panel_module.month_shift(INITIAL_FIT_TARGET_CUTOFF, -3),
    ),
    "fit_through_2023_12": (
        panel_module.month_shift(panel_module.PERIOD_START, 3),
        panel_module.month_shift(FRESH_FIT_TARGET_CUTOFF, -3),
    ),
    "episode_2022_23_eval": (
        EPISODE_EVAL_ORIGIN_START,
        EPISODE_EVAL_ORIGIN_END,
    ),
    "fresh_eval": (
        FRESH_EVAL_ORIGIN_START,
        FRESH_EVAL_ORIGIN_END,
    ),
}
SCORED_WINDOW_ORDER = ("fresh_eval", "episode_2022_23_eval")
FRESH_QUARTERS = (
    "2024Q1",
    "2024Q2",
    "2024Q3",
    "2024Q4",
    "2025Q1",
    "2025Q2",
    "2025Q3",
)
NAMED_TERM_PAIRS = (
    ("C17", "C18"),
    ("C24", "C25"),
)

SLOPE_ORDER = {
    0: (
        "own_growth",
        "leave_customer_out_mean",
        "utility_growth",
        "utility_interaction",
    ),
    1: (
        "own_growth",
        "leave_customer_out_mean",
        "utility_growth",
        "utility_interaction",
        "pooled_supplier_term",
    ),
    2: (
        "own_growth",
        "leave_customer_out_mean",
        "utility_growth",
        "utility_interaction",
        "pooled_supplier_term",
        "network_term",
    ),
}

RESULT_FILES = (
    "valid_rows_by_origin.csv",
    "valid_row_counts.csv",
    "mae_summary.csv",
    "yearly_mae.csv",
    "paired_rows_fresh.csv",
    "paired_rows_episode.csv",
    "paired_by_origin_month.csv",
    "paired_by_sector.csv",
    "sensitivity_drop_sector.csv",
    "sensitivity_drop_quarter.csv",
    "named_terms.csv",
    "shuffle_mae.csv",
    "scorecard.json",
    "scorecard.md",
)


def suppliers_for(division: str) -> tuple[str, ...]:
    """Return S_j in fixed MANUFACTURING_DIVISIONS order."""

    if division not in DIVISIONS:
        raise ValueError(f"unknown customer division {division!r}")
    return tuple(other for other in DIVISIONS if other != division)


def _month_range(start: str, end: str) -> tuple[str, ...]:
    current = panel_module.month_shift(start, 0)
    stop = panel_module.month_shift(end, 0)
    if current > stop:
        raise ValueError(f"month range start {start!r} is after end {end!r}")
    months = [current]
    while current < stop:
        current = panel_module.month_shift(current, 1)
        months.append(current)
    return tuple(months)


def _lookup(panel, division: str, period: str) -> float | None:
    try:
        value = panel.value(division, period)
    except KeyError:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        return None
    return number


def is_valid_row(panel, terms: Mapping, division: str, origin: str) -> bool:
    """General DESIGN.md §2 validity predicate for row (division, origin)."""

    if division not in DIVISIONS:
        raise ValueError(f"unknown customer division {division!r}")
    prior = panel_module.month_shift(origin, -3)
    target = panel_module.month_shift(origin, 3)
    required: list[tuple[str, str]] = [
        (division, prior),
        (division, origin),
        (division, target),
    ]
    for supplier in suppliers_for(division):
        required.append((supplier, prior))
        required.append((supplier, origin))
    required.append((UTILITY_DIVISION, prior))
    required.append((UTILITY_DIVISION, origin))
    for required_division, period in required:
        if _lookup(panel, required_division, period) is None:
            return False
    return True


def _build_row(panel, terms: Mapping, division: str, origin: str) -> dict:
    """Build one valid row using the same formulas as panel.origin_slice()."""

    prior = panel_module.month_shift(origin, -3)
    target_month = panel_module.month_shift(origin, 3)
    suppliers = suppliers_for(division)
    weights = terms["supplier_weights"][division]
    if list(weights.keys()) != list(suppliers):
        raise ValueError(
            f"supplier set for {division} does not match the 20 other divisions"
        )

    own_growth = panel_module.growth(panel, division, origin)
    supplier_growths = {
        supplier: panel_module.growth(panel, supplier, origin)
        for supplier in suppliers
    }
    leave_customer_out_mean = (
        math.fsum(supplier_growths.values()) / len(suppliers)
    )
    utility_growth = panel_module.growth(panel, UTILITY_DIVISION, origin)
    d_value = float(terms["d_utility"][division])
    m_value = float(terms["m"][division])
    network_term = math.fsum(
        weights[supplier]
        * (supplier_growths[supplier] - leave_customer_out_mean)
        for supplier in suppliers
    )
    predictors = {
        "own_growth": own_growth,
        "leave_customer_out_mean": leave_customer_out_mean,
        "utility_growth": utility_growth,
        "utility_interaction": d_value * utility_growth,
        "pooled_supplier_term": m_value * leave_customer_out_mean,
        "network_term": network_term,
    }
    current_value = _lookup(panel, division, origin)
    target_value = _lookup(panel, division, target_month)
    if current_value is None or target_value is None:
        raise ValueError(f"invalid values for {division} at {origin}")
    y_value = 100.0 * math.log(target_value / current_value)
    supplier_deviations = tuple(
        supplier_growths[supplier] - leave_customer_out_mean
        for supplier in suppliers
    )

    reference = panel_module.origin_slice(panel, origin, division, terms)
    if reference.origin != origin or reference.division != division:
        raise ValueError(f"origin_slice identity mismatch for {division}@{origin}")
    if reference.target_month != target_month:
        raise ValueError(f"origin_slice target month mismatch for {division}@{origin}")
    if reference.target_value != y_value:
        raise ValueError(f"origin_slice target value mismatch for {division}@{origin}")
    if dict(reference.predictors) != predictors:
        raise ValueError(
            f"origin_slice predictor mismatch for {division}@{origin}"
        )

    return {
        "origin": origin,
        "division": division,
        "target_month": target_month,
        "y": float(y_value),
        "predictors": predictors,
        "_supplier_deviations": supplier_deviations,
    }


def build_windows(panel, terms: Mapping) -> tuple[dict[str, list[dict]], list[dict], list[dict]]:
    """Build valid rows, per-window counts, and by-origin counts."""

    cache: dict[tuple[str, str], dict | None] = {}
    rows_by_window: dict[str, list[dict]] = {}
    valid_by_origin: list[dict] = []
    valid_counts: list[dict] = []

    for window in WINDOW_NAMES:
        start, end = WINDOW_RANGES[window]
        rows: list[dict] = []
        window_origin_count = 0
        window_total = 0
        for origin in _month_range(start, end):
            count = 0
            for division in DIVISIONS:
                key = (origin, division)
                if key not in cache:
                    if is_valid_row(panel, terms, division, origin):
                        cache[key] = _build_row(panel, terms, division, origin)
                    else:
                        cache[key] = None
                row = cache[key]
                if row is not None:
                    rows.append(row)
                    count += 1
            if count > 0:
                window_origin_count += 1
            window_total += count
            valid_by_origin.append(
                {
                    "window": window,
                    "origin": origin,
                    "target_month": panel_module.month_shift(origin, 3),
                    "valid_rows": count,
                }
            )
        rows_by_window[window] = rows
        valid_counts.append(
            {
                "window": window,
                "total_valid_rows": window_total,
                "origin_count": window_origin_count,
            }
        )

    return rows_by_window, valid_counts, valid_by_origin


def _division_indices(
    row_divisions: Sequence[str],
    division_names: Sequence[str],
) -> list[np.ndarray]:
    groups: list[np.ndarray] = []
    for division in division_names:
        indices = [
            index
            for index, value in enumerate(row_divisions)
            if value == division
        ]
        if not indices:
            raise ValueError(f"fit sample has no rows for division {division}")
        groups.append(np.asarray(indices, dtype=int))
    return groups


def _solve_demeaned(
    y_values: np.ndarray,
    x_matrix: np.ndarray,
    division_names: Sequence[str],
    groups: Sequence[np.ndarray],
) -> tuple[np.ndarray, dict[str, float], int]:
    y_demeaned = y_values.astype(float, copy=True)
    x_demeaned = x_matrix.astype(float, copy=True)
    mean_y: dict[str, float] = {}
    mean_x: dict[str, np.ndarray] = {}
    for division, indices in zip(division_names, groups):
        y_mean = float(np.mean(y_values[indices]))
        x_mean = np.mean(x_matrix[indices], axis=0)
        mean_y[division] = y_mean
        mean_x[division] = x_mean
        y_demeaned[indices] -= y_mean
        x_demeaned[indices] -= x_mean
    slopes, _, rank, _ = np.linalg.lstsq(x_demeaned, y_demeaned, rcond=None)
    if int(rank) != x_matrix.shape[1]:
        raise ValueError(
            f"fit matrix rank {rank} does not equal slope count "
            f"{x_matrix.shape[1]}"
        )
    slopes = np.asarray(slopes, dtype=float)
    if not np.all(np.isfinite(slopes)):
        raise ValueError("fit produced non-finite slopes")
    intercepts: dict[str, float] = {}
    for division in division_names:
        intercepts[division] = float(
            mean_y[division] - float(np.dot(slopes, mean_x[division]))
        )
    return slopes, intercepts, int(rank)


def fit_model(rows: Sequence[dict], model_index: int) -> dict:
    """Fit Model 0, 1, or 2 by within-division-demeaned pooled OLS."""

    if model_index not in SLOPE_ORDER:
        raise ValueError(f"unknown model index {model_index!r}")
    if not rows:
        raise ValueError("cannot fit a model on an empty sample")
    columns = SLOPE_ORDER[model_index]
    y_values = np.asarray([row["y"] for row in rows], dtype=float)
    x_matrix = np.asarray(
        [
            [row["predictors"][column] for column in columns]
            for row in rows
        ],
        dtype=float,
    )
    row_divisions = [row["division"] for row in rows]
    groups = _division_indices(row_divisions, DIVISIONS)
    slopes, intercepts, rank = _solve_demeaned(
        y_values, x_matrix, DIVISIONS, groups
    )
    return {
        "intercepts": {division: intercepts[division] for division in DIVISIONS},
        "slopes": {
            column: float(slopes[index])
            for index, column in enumerate(columns)
        },
        "slope_order": list(columns),
        "fit_row_count": len(rows),
        "rank": rank,
    }


def predict_row(fit: Mapping, row: Mapping) -> float:
    total = float(fit["intercepts"][row["division"]])
    predictors = row["predictors"]
    slopes = fit["slopes"]
    for column in fit["slope_order"]:
        total += float(slopes[column]) * float(predictors[column])
    return float(total)


def predict_rows(fit: Mapping, rows: Sequence[Mapping]) -> list[float]:
    return [predict_row(fit, row) for row in rows]


def primary_mae(rows: Sequence[Mapping], errors: Sequence[float]) -> float:
    """Equal-division-within-origin, then equal-origin MAE."""

    if len(rows) != len(errors):
        raise ValueError("rows and errors must have the same length")
    by_origin: dict[str, list[float]] = {}
    for row, error in zip(rows, errors):
        by_origin.setdefault(row["origin"], []).append(float(error))
    if not by_origin:
        raise ValueError("cannot compute MAE over no rows")
    origin_means = [
        math.fsum(by_origin[origin]) / len(by_origin[origin])
        for origin in sorted(by_origin)
    ]
    return float(math.fsum(origin_means) / len(origin_means))


def _mean(values: Sequence[float]) -> float:
    if not values:
        raise ValueError("cannot average an empty sequence")
    return float(math.fsum(values) / len(values))


def make_paired_rows(
    rows: Sequence[Mapping],
    predictions: Mapping[int, Sequence[float]],
) -> list[dict]:
    paired: list[dict] = []
    for index, row in enumerate(rows):
        y_value = float(row["y"])
        pred0 = float(predictions[0][index])
        pred1 = float(predictions[1][index])
        pred2 = float(predictions[2][index])
        err0 = abs(pred0 - y_value)
        err1 = abs(pred1 - y_value)
        err2 = abs(pred2 - y_value)
        paired.append(
            {
                "origin": row["origin"],
                "division": row["division"],
                "target_month": row["target_month"],
                "y": y_value,
                "pred0": pred0,
                "pred1": pred1,
                "pred2": pred2,
                "err0": err0,
                "err1": err1,
                "err2": err2,
                "D_jt": err1 - err2,
            }
        )
    return paired


def summarize_mae(window: str, paired_rows: Sequence[Mapping]) -> list[dict]:
    summary: list[dict] = []
    origin_count = len({row["origin"] for row in paired_rows})
    for model in (0, 1, 2):
        errors = [row[f"err{model}"] for row in paired_rows]
        summary.append(
            {
                "window": window,
                "model": model,
                "mae": primary_mae(paired_rows, errors),
                "origin_count": origin_count,
                "row_count": len(paired_rows),
            }
        )
    return summary


def yearly_mae(paired_rows: Sequence[Mapping]) -> list[dict]:
    summary: list[dict] = []
    for year in (2024, 2025):
        rows_year = [
            row for row in paired_rows if row["origin"].startswith(f"{year}-")
        ]
        origin_count = len({row["origin"] for row in rows_year})
        for model in (0, 1, 2):
            errors = [row[f"err{model}"] for row in rows_year]
            summary.append(
                {
                    "year": year,
                    "model": model,
                    "mae": primary_mae(rows_year, errors),
                    "origin_count": origin_count,
                }
            )
    return summary


def paired_by_origin_month(
    window: str, paired_rows: Sequence[Mapping]
) -> list[dict]:
    by_origin: dict[str, list[Mapping]] = {}
    for row in paired_rows:
        by_origin.setdefault(row["origin"], []).append(row)
    result: list[dict] = []
    for origin in sorted(by_origin):
        rows = by_origin[origin]
        result.append(
            {
                "window": window,
                "key": origin,
                "mean_D": _mean([row["D_jt"] for row in rows]),
                "mae1": _mean([row["err1"] for row in rows]),
                "mae2": _mean([row["err2"] for row in rows]),
                "n_rows": len(rows),
            }
        )
    return result


def paired_by_sector(
    window: str, paired_rows: Sequence[Mapping]
) -> list[dict]:
    by_division: dict[str, list[Mapping]] = {}
    for row in paired_rows:
        by_division.setdefault(row["division"], []).append(row)
    result: list[dict] = []
    for division in DIVISIONS:
        rows = by_division.get(division, [])
        if not rows:
            continue
        result.append(
            {
                "window": window,
                "key": division,
                "mean_D": _mean([row["D_jt"] for row in rows]),
                "mae1": _mean([row["err1"] for row in rows]),
                "mae2": _mean([row["err2"] for row in rows]),
                "n_rows": len(rows),
            }
        )
    return result


def sensitivity_drop_sector(paired_rows: Sequence[Mapping]) -> list[dict]:
    result: list[dict] = []
    for dropped in DIVISIONS:
        subset = [row for row in paired_rows if row["division"] != dropped]
        origin_count = len({row["origin"] for row in subset})
        for model in (0, 1, 2):
            errors = [row[f"err{model}"] for row in subset]
            result.append(
                {
                    "dropped_sector": dropped,
                    "model": model,
                    "mae": primary_mae(subset, errors),
                    "origin_count": origin_count,
                    "row_count": len(subset),
                }
            )
    return result


def origin_quarter(origin: str) -> str:
    year_text, month_text = origin.split("-")
    month = int(month_text)
    return f"{year_text}Q{(month - 1) // 3 + 1}"


def sensitivity_drop_quarter(paired_rows: Sequence[Mapping]) -> list[dict]:
    quarters = sorted({origin_quarter(row["origin"]) for row in paired_rows})
    if tuple(quarters) != FRESH_QUARTERS:
        raise ValueError(
            f"fresh origin quarters {quarters!r} do not match {FRESH_QUARTERS!r}"
        )
    result: list[dict] = []
    for dropped in FRESH_QUARTERS:
        subset = [
            row
            for row in paired_rows
            if origin_quarter(row["origin"]) != dropped
        ]
        origin_count = len({row["origin"] for row in subset})
        for model in (0, 1, 2):
            errors = [row[f"err{model}"] for row in subset]
            result.append(
                {
                    "dropped_quarter": dropped,
                    "model": model,
                    "mae": primary_mae(subset, errors),
                    "origin_count": origin_count,
                    "row_count": len(subset),
                }
            )
    return result


def named_terms(panel, terms: Mapping) -> list[dict]:
    result: list[dict] = []
    for window in SCORED_WINDOW_ORDER:
        start, end = WINDOW_RANGES[window]
        origins = _month_range(start, end)
        for supplier, customer in NAMED_TERM_PAIRS:
            pair_name = f"{supplier}->{customer}"
            suppliers = suppliers_for(customer)
            weights = terms["supplier_weights"][customer]
            for origin in origins:
                supplier_growths = {
                    other: panel_module.growth(panel, other, origin)
                    for other in suppliers
                }
                leave_mean = (
                    math.fsum(supplier_growths.values()) / len(suppliers)
                )
                supplier_growth = supplier_growths[supplier]
                weight = float(weights[supplier])
                component = weight * (supplier_growth - leave_mean)
                result.append(
                    {
                        "window": window,
                        "pair": pair_name,
                        "origin": origin,
                        "supplier_division": supplier,
                        "customer_division": customer,
                        "weight": weight,
                        "supplier_growth": float(supplier_growth),
                        "leave_customer_out_mean": float(leave_mean),
                        "network_term_component": float(component),
                    }
                )
    return result


def apply_decision_rule(
    mae1: float,
    mae2: float,
    shuffled_maes: Sequence[float],
    mae1_2024: float,
    mae2_2024: float,
    mae1_2025: float,
    mae2_2025: float,
) -> dict:
    """Pure decision-rule helper for DESIGN.md §8.

    Conditions use full double-precision values with no rounding:
    relative improvement >= 0.05 inclusive; strictly greater shuffled MAE
    beats >= 950 (ties excluded); strictly lower Model 2 MAE in both 2024 and
    2025 forecast origins.
    """

    mae1 = float(mae1)
    mae2 = float(mae2)
    mae1_2024 = float(mae1_2024)
    mae2_2024 = float(mae2_2024)
    mae1_2025 = float(mae1_2025)
    mae2_2025 = float(mae2_2025)
    relative_improvement = (mae1 - mae2) / mae1
    relative_improvement_pass = relative_improvement >= RELATIVE_IMPROVEMENT_MIN
    shuffle_beats = sum(
        1 for shuffled in shuffled_maes if float(shuffled) > mae2
    )
    shuffle_benchmark_pass = shuffle_beats >= SHUFFLE_BEATS_MIN
    year_2024_pass = mae2_2024 < mae1_2024
    year_2025_pass = mae2_2025 < mae1_2025
    both_years_pass = year_2024_pass and year_2025_pass
    all_conditions_pass = (
        relative_improvement_pass and shuffle_benchmark_pass and both_years_pass
    )
    verdict = "advance_to_model_2" if all_conditions_pass else "keep_model_1"
    return {
        "mae1": mae1,
        "mae2": mae2,
        "relative_improvement": float(relative_improvement),
        "relative_improvement_min": RELATIVE_IMPROVEMENT_MIN,
        "relative_improvement_pass": bool(relative_improvement_pass),
        "shuffle_beats": int(shuffle_beats),
        "shuffle_draws": len(shuffled_maes),
        "shuffle_beats_min": SHUFFLE_BEATS_MIN,
        "shuffle_benchmark_pass": bool(shuffle_benchmark_pass),
        "year_2024": {
            "mae1": mae1_2024,
            "mae2": mae2_2024,
            "pass": bool(year_2024_pass),
        },
        "year_2025": {
            "mae1": mae1_2025,
            "mae2": mae2_2025,
            "pass": bool(year_2025_pass),
        },
        "both_years_pass": bool(both_years_pass),
        "all_conditions_pass": bool(all_conditions_pass),
        "verdict": verdict,
    }


def _network_setup(rows: Sequence[Mapping]) -> dict[str, list[tuple[int, tuple[float, ...]]]]:
    setup: dict[str, list[tuple[int, tuple[float, ...]]]] = {
        division: [] for division in DIVISIONS
    }
    for index, row in enumerate(rows):
        setup[row["division"]].append((index, row["_supplier_deviations"]))
    return setup


def _network_values(
    setup: Mapping[str, Sequence[tuple[int, tuple[float, ...]]]],
    row_count: int,
    draw_weights: Mapping[str, Sequence[float]],
) -> list[float]:
    values = [0.0] * row_count
    for division in DIVISIONS:
        weights = draw_weights[division]
        for index, deviations in setup[division]:
            values[index] = math.fsum(
                [weights[k] * deviations[k] for k in range(20)]
            )
    return values


def run_shuffle(
    fresh_fit_rows: Sequence[Mapping],
    fresh_eval_rows: Sequence[Mapping],
    terms: Mapping,
    real_model2_mae: float,
    seed: int = SHUFFLE_SEED,
    draws: int = SHUFFLE_DRAWS,
) -> tuple[list[dict], dict]:
    """Sequential within-customer shuffle of supplier weights (DESIGN.md §7)."""

    original_weights: dict[str, list[float]] = {}
    for division in DIVISIONS:
        weights = terms["supplier_weights"][division]
        original_weights[division] = [
            float(weights[supplier]) for supplier in suppliers_for(division)
        ]

    fit_n = len(fresh_fit_rows)
    eval_n = len(fresh_eval_rows)
    fit_setup = _network_setup(fresh_fit_rows)
    eval_setup = _network_setup(fresh_eval_rows)

    base_columns = SLOPE_ORDER[2][:5]
    y_fit = np.asarray([row["y"] for row in fresh_fit_rows], dtype=float)
    x_fit_base = np.asarray(
        [
            [row["predictors"][column] for column in base_columns]
            for row in fresh_fit_rows
        ],
        dtype=float,
    )
    fit_row_divisions = [row["division"] for row in fresh_fit_rows]
    fit_groups = _division_indices(fit_row_divisions, DIVISIONS)

    y_means: list[float] = []
    base_means: list[np.ndarray] = []
    y_demeaned = y_fit.copy()
    base_demeaned = x_fit_base.copy()
    for division, indices in zip(DIVISIONS, fit_groups):
        y_mean = float(np.mean(y_fit[indices]))
        base_mean = np.mean(x_fit_base[indices], axis=0)
        y_means.append(y_mean)
        base_means.append(base_mean)
        y_demeaned[indices] -= y_mean
        base_demeaned[indices] -= base_mean

    x_eval_base = np.asarray(
        [
            [row["predictors"][column] for column in base_columns]
            for row in fresh_eval_rows
        ],
        dtype=float,
    )
    y_eval = np.asarray([row["y"] for row in fresh_eval_rows], dtype=float)
    division_index = {division: index for index, division in enumerate(DIVISIONS)}
    eval_division_indices = np.asarray(
        [division_index[row["division"]] for row in fresh_eval_rows], dtype=int
    )

    rng = random.Random(seed)
    shuffle_rows: list[dict] = []
    shuffled_maes: list[float] = []
    for draw in range(1, draws + 1):
        draw_weights: dict[str, list[float]] = {}
        for division in DIVISIONS:
            permuted = list(original_weights[division])
            rng.shuffle(permuted)
            draw_weights[division] = permuted

        network_fit = np.asarray(
            _network_values(fit_setup, fit_n, draw_weights), dtype=float
        )
        network_fit_demeaned = network_fit.copy()
        network_means: list[float] = []
        for indices in fit_groups:
            network_mean = float(np.mean(network_fit[indices]))
            network_means.append(network_mean)
            network_fit_demeaned[indices] -= network_mean

        x_demeaned = np.empty((fit_n, 6), dtype=float)
        x_demeaned[:, :5] = base_demeaned
        x_demeaned[:, 5] = network_fit_demeaned
        slopes, _, rank, _ = np.linalg.lstsq(
            x_demeaned, y_demeaned, rcond=None
        )
        if int(rank) != 6:
            raise ValueError(
                f"shuffle draw {draw} fit rank {rank} does not equal 6"
            )
        slopes = np.asarray(slopes, dtype=float)
        if not np.all(np.isfinite(slopes)):
            raise ValueError(f"shuffle draw {draw} produced non-finite slopes")

        alpha = np.empty(len(DIVISIONS), dtype=float)
        for index in range(len(DIVISIONS)):
            mean_x = np.empty(6, dtype=float)
            mean_x[:5] = base_means[index]
            mean_x[5] = network_means[index]
            alpha[index] = y_means[index] - float(np.dot(slopes, mean_x))

        network_eval = np.asarray(
            _network_values(eval_setup, eval_n, draw_weights), dtype=float
        )
        predictions = (
            alpha[eval_division_indices]
            + x_eval_base.dot(slopes[:5])
            + slopes[5] * network_eval
        )
        errors = np.abs(predictions - y_eval)
        mae = primary_mae(fresh_eval_rows, errors.tolist())
        shuffled_maes.append(float(mae))
        shuffle_rows.append(
            {
                "draw": draw,
                "real_model2_mae": float(real_model2_mae),
                "shuffled_model2_mae": float(mae),
            }
        )

    shuffle_info = {
        "seed": seed,
        "draws": draws,
        "real_model2_mae": float(real_model2_mae),
        "shuffled_model2_maes": shuffled_maes,
        "beats_count": sum(
            1 for value in shuffled_maes if value > float(real_model2_mae)
        ),
    }
    return shuffle_rows, shuffle_info


def _decision_lookup(summary: Sequence[Mapping], window: str, model: int) -> float:
    for row in summary:
        if row["window"] == window and row["model"] == model:
            return float(row["mae"])
    raise KeyError(f"missing MAE for {window} model {model}")


def _yearly_lookup(rows: Sequence[Mapping], year: int, model: int) -> float:
    for row in rows:
        if row["year"] == year and row["model"] == model:
            return float(row["mae"])
    raise KeyError(f"missing yearly MAE for {year} model {model}")


def compute_scorecard() -> tuple[dict, dict[str, bytes]]:
    panel = panel_module.load_panel()
    terms = panel_module.load_supplier_terms()
    manifest = panel_module.load_manifest()
    extract_raw = panel_module.verify_extract(
        manifest=manifest, data_path=panel_module.DATA_PATH
    )
    extract_sha256 = hashlib.sha256(extract_raw).hexdigest()

    rows_by_window, valid_counts, valid_by_origin = build_windows(panel, terms)

    initial_fit_rows = rows_by_window["fit_through_2021_12"]
    fresh_fit_rows = rows_by_window["fit_through_2023_12"]
    episode_rows = rows_by_window["episode_2022_23_eval"]
    fresh_eval_rows = rows_by_window["fresh_eval"]

    initial_fits = {
        model: fit_model(initial_fit_rows, model) for model in (0, 1, 2)
    }
    fresh_fits = {
        model: fit_model(fresh_fit_rows, model) for model in (0, 1, 2)
    }

    fresh_predictions = {
        model: predict_rows(fresh_fits[model], fresh_eval_rows)
        for model in (0, 1, 2)
    }
    episode_predictions = {
        model: predict_rows(initial_fits[model], episode_rows)
        for model in (0, 1, 2)
    }

    paired_rows_fresh = make_paired_rows(fresh_eval_rows, fresh_predictions)
    paired_rows_episode = make_paired_rows(episode_rows, episode_predictions)

    mae_summary: list[dict] = []
    for window, paired in (
        ("fresh_eval", paired_rows_fresh),
        ("episode_2022_23_eval", paired_rows_episode),
    ):
        mae_summary.extend(summarize_mae(window, paired))

    yearly_summary = yearly_mae(paired_rows_fresh)

    paired_by_origin: list[dict] = []
    paired_by_sector_rows: list[dict] = []
    for window, paired in (
        ("fresh_eval", paired_rows_fresh),
        ("episode_2022_23_eval", paired_rows_episode),
    ):
        paired_by_origin.extend(paired_by_origin_month(window, paired))
        paired_by_sector_rows.extend(paired_by_sector(window, paired))

    drop_sector = sensitivity_drop_sector(paired_rows_fresh)
    drop_quarter = sensitivity_drop_quarter(paired_rows_fresh)
    named_term_rows = named_terms(panel, terms)

    fresh_mae1 = _decision_lookup(mae_summary, "fresh_eval", 1)
    fresh_mae2 = _decision_lookup(mae_summary, "fresh_eval", 2)
    shuffle_table, shuffle_info = run_shuffle(
        fresh_fit_rows,
        fresh_eval_rows,
        terms,
        fresh_mae2,
        seed=SHUFFLE_SEED,
        draws=SHUFFLE_DRAWS,
    )
    shuffle_maes = shuffle_info["shuffled_model2_maes"]

    decision = apply_decision_rule(
        fresh_mae1,
        fresh_mae2,
        shuffle_maes,
        _yearly_lookup(yearly_summary, 2024, 1),
        _yearly_lookup(yearly_summary, 2024, 2),
        _yearly_lookup(yearly_summary, 2025, 1),
        _yearly_lookup(yearly_summary, 2025, 2),
    )

    negative_d_rows = [
        dict(row) for row in paired_rows_fresh if row["D_jt"] < 0.0
    ]
    non_beaten = [
        {
            "draw": row["draw"],
            "shuffled_model2_mae": row["shuffled_model2_mae"],
        }
        for row in shuffle_table
        if row["shuffled_model2_mae"] <= fresh_mae2
    ]
    counterexamples = {
        "negative_D_rows": negative_d_rows,
        "negative_D_row_count": len(negative_d_rows),
        "non_beaten_shuffle_draws": non_beaten,
        "non_beaten_shuffle_draw_count": len(non_beaten),
        "year_specific_mae_pairs": {
            "2024": {
                "mae1": decision["year_2024"]["mae1"],
                "mae2": decision["year_2024"]["mae2"],
            },
            "2025": {
                "mae1": decision["year_2025"]["mae1"],
                "mae2": decision["year_2025"]["mae2"],
            },
        },
        "relative_improvement": {
            "mae1": decision["mae1"],
            "mae2": decision["mae2"],
            "relative_improvement": decision["relative_improvement"],
        },
    }

    scorecard = {
        "schema_version": SCHEMA_VERSION,
        "panel_extract_sha256": extract_sha256,
        "design": {
            "divisions": list(DIVISIONS),
            "utility_division": UTILITY_DIVISION,
            "period_start": panel_module.PERIOD_START,
            "period_end": panel_module.PERIOD_END,
            "target_horizon_months": 3,
            "growth_window_months": 3,
            "initial_fit_target_cutoff": INITIAL_FIT_TARGET_CUTOFF,
            "fresh_fit_target_cutoff": FRESH_FIT_TARGET_CUTOFF,
            "window_origin_ranges": {
                window: {
                    "start": WINDOW_RANGES[window][0],
                    "end": WINDOW_RANGES[window][1],
                }
                for window in WINDOW_NAMES
            },
            "episode_eval_target_months": ["2022-01", "2023-12"],
            "fresh_eval_target_months": ["2024-04", "2025-12"],
            "model_slope_order": {
                str(model): list(SLOPE_ORDER[model])
                for model in (0, 1, 2)
            },
            "shuffle_seed": SHUFFLE_SEED,
            "shuffle_draws": SHUFFLE_DRAWS,
            "relative_improvement_min": RELATIVE_IMPROVEMENT_MIN,
            "shuffle_beats_min": SHUFFLE_BEATS_MIN,
        },
        "valid_row_counts": valid_counts,
        "valid_rows_by_origin": valid_by_origin,
        "fits": {
            "initial": {
                "fit_window": "fit_through_2021_12",
                "models": {
                    str(model): initial_fits[model] for model in (0, 1, 2)
                },
            },
            "fresh": {
                "fit_window": "fit_through_2023_12",
                "models": {
                    str(model): fresh_fits[model] for model in (0, 1, 2)
                },
            },
        },
        "mae_summary": mae_summary,
        "yearly_mae": yearly_summary,
        "paired_rows_fresh": paired_rows_fresh,
        "paired_rows_episode": paired_rows_episode,
        "paired_by_origin_month": paired_by_origin,
        "paired_by_sector": paired_by_sector_rows,
        "sensitivity_drop_sector": drop_sector,
        "sensitivity_drop_quarter": drop_quarter,
        "named_terms": named_term_rows,
        "shuffle": shuffle_info,
        "shuffle_mae": shuffle_table,
        "decision": decision,
        "counterexamples": counterexamples,
    }

    files = build_result_files(scorecard)
    return scorecard, files


def _csv_bytes(fieldnames: Sequence[str], rows: Sequence[Mapping]) -> bytes:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(list(fieldnames))
    for row in rows:
        encoded = []
        for field in fieldnames:
            value = row[field]
            if isinstance(value, bool):
                encoded.append("true" if value else "false")
            elif isinstance(value, (int, np.integer)):
                encoded.append(str(int(value)))
            elif isinstance(value, (float, np.floating)):
                encoded.append(repr(float(value)))
            else:
                encoded.append(str(value))
        writer.writerow(encoded)
    return buffer.getvalue().encode("utf-8")


def _json_bytes(value: object) -> bytes:
    text = json.dumps(
        value,
        indent=2,
        sort_keys=True,
        allow_nan=False,
        ensure_ascii=True,
    )
    return (text + "\n").encode("utf-8")


def _fmt(value: float, digits: int = 6) -> str:
    return f"{float(value):.{digits}f}"


def _md_table(headers: Sequence[str], rows: Sequence[Sequence[object]]) -> list[str]:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return lines


def render_markdown(scorecard: Mapping) -> bytes:
    lines: list[str] = []
    lines.append("# Austria supplier-identity timing scorecard")
    lines.append("")
    lines.append(
        "Offline deterministic scorecard generated from the stored Austria "
        "monthly producer price panel and 2019 table 32 supplier weights."
    )
    lines.append("")
    lines.append(f"- Schema version: {scorecard['schema_version']}")
    lines.append(
        f"- Panel extract SHA-256: `{scorecard['panel_extract_sha256']}`"
    )
    design = scorecard["design"]
    lines.append(
        f"- Divisions: {', '.join(design['divisions'])}; utility "
        f"{design['utility_division']}"
    )
    lines.append(
        f"- Target: {design['target_horizon_months']}-month log price growth "
        "in percentage points; predictors use prices dated at or before the origin"
    )
    lines.append(
        f"- Initial fit targets: on or before {design['initial_fit_target_cutoff']}; "
        f"fresh fit targets: on or before {design['fresh_fit_target_cutoff']}"
    )
    fresh_range = design["window_origin_ranges"]["fresh_eval"]
    episode_range = design["window_origin_ranges"]["episode_2022_23_eval"]
    lines.append(
        f"- Fresh evaluation origins: {fresh_range['start']} to "
        f"{fresh_range['end']} (targets "
        f"{design['fresh_eval_target_months'][0]} to "
        f"{design['fresh_eval_target_months'][1]})"
    )
    lines.append(
        f"- 2022-23 episode origins: {episode_range['start']} to "
        f"{episode_range['end']} (targets "
        f"{design['episode_eval_target_months'][0]} to "
        f"{design['episode_eval_target_months'][1]})"
    )
    lines.append("")

    lines.append("## Valid row counts")
    lines.append("")
    lines.extend(
        _md_table(
            ["window", "total_valid_rows", "origin_count"],
            [
                [row["window"], row["total_valid_rows"], row["origin_count"]]
                for row in scorecard["valid_row_counts"]
            ],
        )
    )
    lines.append("")

    lines.append("## Fitted slopes")
    lines.append("")
    for fit_name, label in (("initial", "Initial fit"), ("fresh", "Fresh fit")):
        lines.append(f"### {label}")
        lines.append("")
        fit_models = scorecard["fits"][fit_name]["models"]
        slope_names: list[str] = []
        for model in ("0", "1", "2"):
            for name in fit_models[model]["slope_order"]:
                if name not in slope_names:
                    slope_names.append(name)
        table_rows = []
        for name in slope_names:
            row = [name]
            for model in ("0", "1", "2"):
                slopes = fit_models[model]["slopes"]
                row.append(_fmt(slopes[name]) if name in slopes else "")
            table_rows.append(row)
        lines.extend(_md_table(["slope", "model_0", "model_1", "model_2"], table_rows))
        lines.append("")

    lines.append("## Fresh evaluation")
    lines.append("")
    lines.append("### MAE summary")
    lines.append("")
    lines.extend(
        _md_table(
            ["window", "model", "mae", "origin_count", "row_count"],
            [
                [
                    row["window"],
                    row["model"],
                    _fmt(row["mae"]),
                    row["origin_count"],
                    row["row_count"],
                ]
                for row in scorecard["mae_summary"]
                if row["window"] == "fresh_eval"
            ],
        )
    )
    lines.append("")
    lines.append("### Yearly MAE")
    lines.append("")
    lines.extend(
        _md_table(
            ["year", "model", "mae", "origin_count"],
            [
                [
                    row["year"],
                    row["model"],
                    _fmt(row["mae"]),
                    row["origin_count"],
                ]
                for row in scorecard["yearly_mae"]
            ],
        )
    )
    lines.append("")
    lines.append("### Paired pooled-minus-network error by forecast origin month")
    lines.append("")
    lines.extend(
        _md_table(
            ["window", "key", "mean_D", "mae1", "mae2", "n_rows"],
            [
                [
                    row["window"],
                    row["key"],
                    _fmt(row["mean_D"]),
                    _fmt(row["mae1"]),
                    _fmt(row["mae2"]),
                    row["n_rows"],
                ]
                for row in scorecard["paired_by_origin_month"]
                if row["window"] == "fresh_eval"
            ],
        )
    )
    lines.append("")
    lines.append("### Paired pooled-minus-network error by customer sector")
    lines.append("")
    lines.extend(
        _md_table(
            ["window", "key", "mean_D", "mae1", "mae2", "n_rows"],
            [
                [
                    row["window"],
                    row["key"],
                    _fmt(row["mean_D"]),
                    _fmt(row["mae1"]),
                    _fmt(row["mae2"]),
                    row["n_rows"],
                ]
                for row in scorecard["paired_by_sector"]
                if row["window"] == "fresh_eval"
            ],
        )
    )
    lines.append("")
    lines.append("### Drop-one-sector sensitivity (fresh evaluation)")
    lines.append("")
    lines.extend(
        _md_table(
            ["dropped_sector", "model", "mae", "origin_count", "row_count"],
            [
                [
                    row["dropped_sector"],
                    row["model"],
                    _fmt(row["mae"]),
                    row["origin_count"],
                    row["row_count"],
                ]
                for row in scorecard["sensitivity_drop_sector"]
            ],
        )
    )
    lines.append("")
    lines.append("### Drop-one-quarter sensitivity (fresh evaluation)")
    lines.append("")
    lines.extend(
        _md_table(
            ["dropped_quarter", "model", "mae", "origin_count", "row_count"],
            [
                [
                    row["dropped_quarter"],
                    row["model"],
                    _fmt(row["mae"]),
                    row["origin_count"],
                    row["row_count"],
                ]
                for row in scorecard["sensitivity_drop_quarter"]
            ],
        )
    )
    lines.append("")

    lines.append("### Named paper and metals supplier terms (fresh evaluation)")
    lines.append("")
    lines.extend(
        _md_table(
            [
                "window",
                "pair",
                "origin",
                "weight",
                "supplier_growth",
                "leave_customer_out_mean",
                "network_term_component",
            ],
            [
                [
                    row["window"],
                    row["pair"],
                    row["origin"],
                    _fmt(row["weight"]),
                    _fmt(row["supplier_growth"]),
                    _fmt(row["leave_customer_out_mean"]),
                    _fmt(row["network_term_component"]),
                ]
                for row in scorecard["named_terms"]
                if row["window"] == "fresh_eval"
            ],
        )
    )
    lines.append("")

    lines.append("## 2022-23 episode")
    lines.append("")
    lines.append("### MAE summary (initial fit)")
    lines.append("")
    lines.extend(
        _md_table(
            ["window", "model", "mae", "origin_count", "row_count"],
            [
                [
                    row["window"],
                    row["model"],
                    _fmt(row["mae"]),
                    row["origin_count"],
                    row["row_count"],
                ]
                for row in scorecard["mae_summary"]
                if row["window"] == "episode_2022_23_eval"
            ],
        )
    )
    lines.append("")
    lines.append("### Paired pooled-minus-network error by forecast origin month")
    lines.append("")
    lines.extend(
        _md_table(
            ["window", "key", "mean_D", "mae1", "mae2", "n_rows"],
            [
                [
                    row["window"],
                    row["key"],
                    _fmt(row["mean_D"]),
                    _fmt(row["mae1"]),
                    _fmt(row["mae2"]),
                    row["n_rows"],
                ]
                for row in scorecard["paired_by_origin_month"]
                if row["window"] == "episode_2022_23_eval"
            ],
        )
    )
    lines.append("")
    lines.append("### Paired pooled-minus-network error by customer sector")
    lines.append("")
    lines.extend(
        _md_table(
            ["window", "key", "mean_D", "mae1", "mae2", "n_rows"],
            [
                [
                    row["window"],
                    row["key"],
                    _fmt(row["mean_D"]),
                    _fmt(row["mae1"]),
                    _fmt(row["mae2"]),
                    row["n_rows"],
                ]
                for row in scorecard["paired_by_sector"]
                if row["window"] == "episode_2022_23_eval"
            ],
        )
    )
    lines.append("")
    lines.append("### Named paper and metals supplier terms (episode)")
    lines.append("")
    lines.extend(
        _md_table(
            [
                "window",
                "pair",
                "origin",
                "weight",
                "supplier_growth",
                "leave_customer_out_mean",
                "network_term_component",
            ],
            [
                [
                    row["window"],
                    row["pair"],
                    row["origin"],
                    _fmt(row["weight"]),
                    _fmt(row["supplier_growth"]),
                    _fmt(row["leave_customer_out_mean"]),
                    _fmt(row["network_term_component"]),
                ]
                for row in scorecard["named_terms"]
                if row["window"] == "episode_2022_23_eval"
            ],
        )
    )
    lines.append("")

    lines.append("## Supplier-weight shuffle")
    lines.append("")
    shuffle = scorecard["shuffle"]
    shuffled_values = shuffle["shuffled_model2_maes"]
    lines.append(f"- Seed: {shuffle['seed']}")
    lines.append(f"- Draws: {shuffle['draws']}")
    lines.append(
        f"- Real Model 2 fresh evaluation MAE: "
        f"{_fmt(shuffle['real_model2_mae'])}"
    )
    lines.append(
        f"- Shuffled MAE strictly greater than real Model 2 MAE: "
        f"{shuffle['beats_count']} / {shuffle['draws']}"
    )
    lines.append(
        f"- Shuffled MAE minimum: {_fmt(min(shuffled_values))}; maximum: "
        f"{_fmt(max(shuffled_values))}"
    )
    lines.append("")

    lines.append("## Decision rule and verdict")
    lines.append("")
    decision = scorecard["decision"]
    lines.append(
        f"- Condition 1 (relative improvement >= "
        f"{decision['relative_improvement_min']}): "
        f"relative_improvement = {_fmt(decision['relative_improvement'], 9)}; "
        f"MAE1 = {_fmt(decision['mae1'], 9)}; "
        f"MAE2 = {_fmt(decision['mae2'], 9)}; "
        f"pass = {str(decision['relative_improvement_pass']).lower()}"
    )
    lines.append(
        f"- Condition 2 (shuffle beats >= {decision['shuffle_beats_min']} of "
        f"{decision['shuffle_draws']}): "
        f"beats = {decision['shuffle_beats']}; "
        f"pass = {str(decision['shuffle_benchmark_pass']).lower()}"
    )
    lines.append(
        f"- Condition 3 (Model 2 strictly lower MAE in both years): "
        f"2024 MAE1 = {_fmt(decision['year_2024']['mae1'], 9)}, "
        f"2024 MAE2 = {_fmt(decision['year_2024']['mae2'], 9)}, "
        f"pass = {str(decision['year_2024']['pass']).lower()}; "
        f"2025 MAE1 = {_fmt(decision['year_2025']['mae1'], 9)}, "
        f"2025 MAE2 = {_fmt(decision['year_2025']['mae2'], 9)}, "
        f"pass = {str(decision['year_2025']['pass']).lower()}"
    )
    lines.append(
        f"- All conditions pass: "
        f"{str(decision['all_conditions_pass']).lower()}"
    )
    lines.append(f"- Verdict: `{decision['verdict']}`")
    lines.append("")

    counterexamples = scorecard["counterexamples"]
    lines.append("## Counterexamples")
    lines.append("")
    lines.append(
        f"- Relative improvement: MAE1 = "
        f"{_fmt(counterexamples['relative_improvement']['mae1'], 9)}, "
        f"MAE2 = {_fmt(counterexamples['relative_improvement']['mae2'], 9)}, "
        f"relative_improvement = "
        f"{_fmt(counterexamples['relative_improvement']['relative_improvement'], 9)}"
    )
    year_pairs = counterexamples["year_specific_mae_pairs"]
    lines.append(
        f"- Year-specific MAE pairs: 2024 MAE1 = "
        f"{_fmt(year_pairs['2024']['mae1'], 9)}, 2024 MAE2 = "
        f"{_fmt(year_pairs['2024']['mae2'], 9)}; 2025 MAE1 = "
        f"{_fmt(year_pairs['2025']['mae1'], 9)}, 2025 MAE2 = "
        f"{_fmt(year_pairs['2025']['mae2'], 9)}"
    )
    lines.append(
        f"- Non-beaten shuffle draws (shuffled MAE <= real Model 2 MAE): "
        f"{counterexamples['non_beaten_shuffle_draw_count']}"
    )
    lines.append("")
    if counterexamples["non_beaten_shuffle_draws"]:
        lines.extend(
            _md_table(
                ["draw", "shuffled_model2_mae"],
                [
                    [row["draw"], _fmt(row["shuffled_model2_mae"], 9)]
                    for row in counterexamples["non_beaten_shuffle_draws"]
                ],
            )
        )
        lines.append("")
    lines.append(
        f"Fresh rows with negative D_jt (Model 1 lower absolute error): "
        f"{counterexamples['negative_D_row_count']}"
    )
    lines.append("")
    if counterexamples["negative_D_rows"]:
        lines.extend(
            _md_table(
                [
                    "origin",
                    "division",
                    "target_month",
                    "y",
                    "err0",
                    "err1",
                    "err2",
                    "D_jt",
                ],
                [
                    [
                        row["origin"],
                        row["division"],
                        row["target_month"],
                        _fmt(row["y"]),
                        _fmt(row["err0"]),
                        _fmt(row["err1"]),
                        _fmt(row["err2"]),
                        _fmt(row["D_jt"]),
                    ]
                    for row in counterexamples["negative_D_rows"]
                ],
            )
        )
        lines.append("")
    text = "\n".join(lines) + "\n"
    return text.encode("utf-8")


def build_result_files(scorecard: Mapping) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    files["valid_rows_by_origin.csv"] = _csv_bytes(
        ["window", "origin", "target_month", "valid_rows"],
        scorecard["valid_rows_by_origin"],
    )
    files["valid_row_counts.csv"] = _csv_bytes(
        ["window", "total_valid_rows", "origin_count"],
        scorecard["valid_row_counts"],
    )
    files["mae_summary.csv"] = _csv_bytes(
        ["window", "model", "mae", "origin_count", "row_count"],
        scorecard["mae_summary"],
    )
    files["yearly_mae.csv"] = _csv_bytes(
        ["year", "model", "mae", "origin_count"],
        scorecard["yearly_mae"],
    )
    files["paired_rows_fresh.csv"] = _csv_bytes(
        [
            "origin",
            "division",
            "target_month",
            "y",
            "pred0",
            "pred1",
            "pred2",
            "err0",
            "err1",
            "err2",
            "D_jt",
        ],
        scorecard["paired_rows_fresh"],
    )
    files["paired_rows_episode.csv"] = _csv_bytes(
        [
            "origin",
            "division",
            "target_month",
            "y",
            "pred0",
            "pred1",
            "pred2",
            "err0",
            "err1",
            "err2",
            "D_jt",
        ],
        scorecard["paired_rows_episode"],
    )
    files["paired_by_origin_month.csv"] = _csv_bytes(
        ["window", "key", "mean_D", "mae1", "mae2", "n_rows"],
        scorecard["paired_by_origin_month"],
    )
    files["paired_by_sector.csv"] = _csv_bytes(
        ["window", "key", "mean_D", "mae1", "mae2", "n_rows"],
        scorecard["paired_by_sector"],
    )
    files["sensitivity_drop_sector.csv"] = _csv_bytes(
        ["dropped_sector", "model", "mae", "origin_count", "row_count"],
        scorecard["sensitivity_drop_sector"],
    )
    files["sensitivity_drop_quarter.csv"] = _csv_bytes(
        ["dropped_quarter", "model", "mae", "origin_count", "row_count"],
        scorecard["sensitivity_drop_quarter"],
    )
    files["named_terms.csv"] = _csv_bytes(
        [
            "window",
            "pair",
            "origin",
            "supplier_division",
            "customer_division",
            "weight",
            "supplier_growth",
            "leave_customer_out_mean",
            "network_term_component",
        ],
        scorecard["named_terms"],
    )
    files["shuffle_mae.csv"] = _csv_bytes(
        ["draw", "real_model2_mae", "shuffled_model2_mae"],
        scorecard["shuffle_mae"],
    )
    files["scorecard.json"] = _json_bytes(scorecard)
    files["scorecard.md"] = render_markdown(scorecard)
    return files


def generate_result_files() -> dict[str, bytes]:
    _, files = compute_scorecard()
    return files


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate the offline supplier-identity timing scorecard."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=SCRIPT_DIR / "results",
        help="Directory to write or compare result files.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Regenerate in memory and byte-compare without writing.",
    )
    args = parser.parse_args(argv)
    files = generate_result_files()
    if args.check:
        mismatches: list[str] = []
        for name in RESULT_FILES:
            path = args.output_dir / name
            if not path.is_file():
                mismatches.append(f"{name}: missing")
                continue
            if path.read_bytes() != files[name]:
                mismatches.append(f"{name}: differs")
        if mismatches:
            for mismatch in mismatches:
                print(f"mismatch: {mismatch}", file=sys.stderr)
            return 1
        print(f"ok: {len(files)} result files byte-identical")
        return 0
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name in RESULT_FILES:
        (args.output_dir / name).write_bytes(files[name])
    print(f"wrote {len(files)} result files to {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
