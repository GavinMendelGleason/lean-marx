#!/usr/bin/env python3
"""Contract test: valid rows, windows, nested fits and identical evaluation rows."""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import csv
import json
import math
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[5]
SCORECARD_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = SCORECARD_DIR / "results"
PANEL_DIR = REPO_ROOT / "experiments" / "austria_stress" / "timing" / "panel"

for entry in (str(REPO_ROOT), str(SCORECARD_DIR), str(PANEL_DIR)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from experiments.austria_stress.common import MANUFACTURING_DIVISIONS
from experiments.austria_stress.timing.panel import panel as panel_module
import scorecard as scorecard_module

DIVISIONS = tuple(MANUFACTURING_DIVISIONS)
SUPPLIERS = {
    division: tuple(other for other in DIVISIONS if other != division)
    for division in DIVISIONS
}
UTILITY = panel_module.UTILITY_DIVISION

EXPECTED_SLOPE_ORDER = {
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

WINDOW_SPECS = {
    "fit_through_2021_12": {
        "origins": ("2016-04", "2021-09"),
        "targets": ("2016-07", "2021-12"),
        "total": 1386,
        "origin_count": 66,
    },
    "fit_through_2023_12": {
        "origins": ("2016-04", "2023-09"),
        "targets": ("2016-07", "2023-12"),
        "total": 1890,
        "origin_count": 90,
    },
    "episode_2022_23_eval": {
        "origins": ("2021-10", "2023-09"),
        "targets": ("2022-01", "2023-12"),
        "total": 504,
        "origin_count": 24,
    },
    "fresh_eval": {
        "origins": ("2024-01", "2025-09"),
        "targets": ("2024-04", "2025-12"),
        "total": 441,
        "origin_count": 21,
    },
}


def shift_month(period: str, months: int) -> str:
    year_text, month_text = period.split("-")
    total = int(year_text) * 12 + (int(month_text) - 1) + months
    year, month_index = divmod(total, 12)
    return f"{year:04d}-{month_index + 1:02d}"


def month_range(start: str, end: str) -> tuple[str, ...]:
    current = shift_month(start, 0)
    stop = shift_month(end, 0)
    months = [current]
    while current < stop:
        current = shift_month(current, 1)
        months.append(current)
    return tuple(months)


def positive_finite(panel, division: str, period: str) -> bool:
    try:
        value = panel.value(division, period)
    except KeyError:
        return False
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    number = float(value)
    return math.isfinite(number) and number > 0.0


def independent_valid(panel, division: str, origin: str) -> bool:
    prior = shift_month(origin, -3)
    target_month = shift_month(origin, 3)
    required = [
        (division, prior),
        (division, origin),
        (division, target_month),
    ]
    for supplier in SUPPLIERS[division]:
        required.append((supplier, prior))
        required.append((supplier, origin))
    required.append((UTILITY, prior))
    required.append((UTILITY, origin))
    return all(positive_finite(panel, d, p) for d, p in required)


def independent_growth(panel, division: str, origin: str) -> float:
    prior = shift_month(origin, -3)
    return 100.0 * math.log(
        float(panel.value(division, origin))
        / float(panel.value(division, prior))
    )


def independent_build_rows(
    panel, terms: dict, origins: tuple[str, ...]
) -> list[dict]:
    rows: list[dict] = []
    for origin in origins:
        prior = shift_month(origin, -3)
        target_month = shift_month(origin, 3)
        for division in DIVISIONS:
            if not independent_valid(panel, division, origin):
                continue
            suppliers = SUPPLIERS[division]
            weights = terms["supplier_weights"][division]
            own_growth = independent_growth(panel, division, origin)
            supplier_growths = {
                supplier: independent_growth(panel, supplier, origin)
                for supplier in suppliers
            }
            leave_mean = math.fsum(supplier_growths.values()) / len(suppliers)
            utility_growth = independent_growth(panel, UTILITY, origin)
            d_value = float(terms["d_utility"][division])
            m_value = float(terms["m"][division])
            predictors = {
                "own_growth": own_growth,
                "leave_customer_out_mean": leave_mean,
                "utility_growth": utility_growth,
                "utility_interaction": d_value * utility_growth,
                "pooled_supplier_term": m_value * leave_mean,
                "network_term": math.fsum(
                    weights[supplier]
                    * (supplier_growths[supplier] - leave_mean)
                    for supplier in suppliers
                ),
            }
            y_value = 100.0 * math.log(
                float(panel.value(division, target_month))
                / float(panel.value(division, origin))
            )
            rows.append(
                {
                    "origin": origin,
                    "division": division,
                    "target_month": target_month,
                    "y": y_value,
                    "predictors": predictors,
                    "_prior": prior,
                }
            )
    return rows


def independent_fit(rows: list[dict], columns: tuple[str, ...]) -> dict:
    y_values = np.asarray([row["y"] for row in rows], dtype=float)
    x_matrix = np.asarray(
        [
            [row["predictors"][column] for column in columns]
            for row in rows
        ],
        dtype=float,
    )
    divisions = [row["division"] for row in rows]
    groups: list[np.ndarray] = []
    for division in DIVISIONS:
        indices = np.asarray(
            [i for i, value in enumerate(divisions) if value == division],
            dtype=int,
        )
        assert len(indices) > 0, f"fit sample missing division {division}"
        groups.append(indices)
    y_demeaned = y_values.copy()
    x_demeaned = x_matrix.copy()
    mean_y: dict[str, float] = {}
    mean_x: dict[str, np.ndarray] = {}
    for division, indices in zip(DIVISIONS, groups):
        ym = float(np.mean(y_values[indices]))
        xm = np.mean(x_matrix[indices], axis=0)
        mean_y[division] = ym
        mean_x[division] = xm
        y_demeaned[indices] -= ym
        x_demeaned[indices] -= xm
    slopes, _, rank, _ = np.linalg.lstsq(x_demeaned, y_demeaned, rcond=None)
    assert int(rank) == len(columns), (
        f"independent fit rank {rank} != {len(columns)}"
    )
    slopes = np.asarray(slopes, dtype=float)
    intercepts = {
        division: float(
            mean_y[division] - float(np.dot(slopes, mean_x[division]))
        )
        for division in DIVISIONS
    }
    return {
        "slopes": {
            column: float(slopes[index])
            for index, column in enumerate(columns)
        },
        "intercepts": intercepts,
        "rank": int(rank),
        "row_count": len(rows),
    }


def independent_predict(fit: dict, columns: tuple[str, ...], row: dict) -> float:
    total = float(fit["intercepts"][row["division"]])
    for column in columns:
        total += float(fit["slopes"][column]) * float(row["predictors"][column])
    return float(total)


def copy_panel(panel):
    values = {
        division: dict(series)
        for division, series in panel.values.items()
    }
    return panel_module.MonthlyPanel(values=values, periods=panel.periods)


def compare_fit(
    prod_fit: dict,
    stored_fit: dict,
    independent: dict,
    columns: tuple[str, ...],
    label: str,
) -> None:
    assert prod_fit["slope_order"] == list(columns), (
        f"{label}: production slope_order mismatch"
    )
    assert stored_fit["slope_order"] == list(columns), (
        f"{label}: stored slope_order mismatch"
    )
    assert prod_fit["fit_row_count"] == independent["row_count"], (
        f"{label}: production fit_row_count {prod_fit['fit_row_count']} != "
        f"{independent['row_count']}"
    )
    assert stored_fit["fit_row_count"] == independent["row_count"], (
        f"{label}: stored fit_row_count mismatch"
    )
    assert prod_fit["rank"] == independent["rank"] == len(columns), (
        f"{label}: production rank mismatch"
    )
    assert stored_fit["rank"] == independent["rank"] == len(columns), (
        f"{label}: stored rank mismatch"
    )
    assert set(prod_fit["slopes"]) == set(columns), (
        f"{label}: production slope keys mismatch"
    )
    assert set(stored_fit["slopes"]) == set(columns), (
        f"{label}: stored slope keys mismatch"
    )
    assert set(prod_fit["intercepts"]) == set(DIVISIONS), (
        f"{label}: production intercept divisions mismatch"
    )
    assert set(stored_fit["intercepts"]) == set(DIVISIONS), (
        f"{label}: stored intercept divisions mismatch"
    )
    for column in columns:
        assert abs(prod_fit["slopes"][column] - independent["slopes"][column]) <= 1e-10, (
            f"{label}: production slope {column} differs from independent OLS"
        )
        assert abs(stored_fit["slopes"][column] - independent["slopes"][column]) <= 1e-10, (
            f"{label}: stored slope {column} differs from independent OLS"
        )
    for division in DIVISIONS:
        assert abs(
            prod_fit["intercepts"][division] - independent["intercepts"][division]
        ) <= 1e-10, f"{label}: production intercept {division} mismatch"
        assert abs(
            stored_fit["intercepts"][division] - independent["intercepts"][division]
        ) <= 1e-10, f"{label}: stored intercept {division} mismatch"


def main() -> int:
    panel = panel_module.load_panel()
    terms = panel_module.load_supplier_terms()
    stored_json = json.loads(
        (RESULTS_DIR / "scorecard.json").read_text(encoding="utf-8")
    )

    assert scorecard_module.SLOPE_ORDER == EXPECTED_SLOPE_ORDER, (
        f"SLOPE_ORDER mismatch: {scorecard_module.SLOPE_ORDER!r}"
    )

    independent_rows_by_window: dict[str, list[dict]] = {}
    for window, spec in WINDOW_SPECS.items():
        start, end = spec["origins"]
        origins = month_range(start, end)
        rows = independent_build_rows(panel, terms, origins)
        independent_rows_by_window[window] = rows

        shared_origins = set(origins)
        assert set(shift_month(origin, 3) for origin in origins) == set(
            month_range(*spec["targets"])
        ), f"{window}: origin/target calendar mapping mismatch"
        for row in rows:
            assert row["origin"] in shared_origins
            assert row["target_month"] == shift_month(row["origin"], 3)
        assert len(rows) == spec["total"], (
            f"{window}: independent valid row count {len(rows)} != {spec['total']}"
        )
        assert len({row["origin"] for row in rows}) == spec["origin_count"], (
            f"{window}: independent origin count mismatch"
        )
        for origin in origins:
            origin_rows = [row for row in rows if row["origin"] == origin]
            assert len(origin_rows) == 21, (
                f"{window}: origin {origin} has {len(origin_rows)} valid rows"
            )

    production_rows_by_window, production_valid_counts, production_by_origin = (
        scorecard_module.build_windows(panel, terms)
    )
    assert set(production_rows_by_window) == set(WINDOW_SPECS)
    for window, spec in WINDOW_SPECS.items():
        independent_rows = independent_rows_by_window[window]
        production_rows = production_rows_by_window[window]
        assert len(production_rows) == len(independent_rows), (
            f"{window}: production build_windows rows {len(production_rows)} != "
            f"{len(independent_rows)}"
        )
        assert [
            (row["origin"], row["division"]) for row in production_rows
        ] == [
            (row["origin"], row["division"]) for row in independent_rows
        ], f"{window}: production row keys/order differ from calendar windows"
        for prod, indep in zip(production_rows, independent_rows):
            assert prod["target_month"] == indep["target_month"], (
                f"{window}: target month mismatch for "
                f"{indep['division']}@{indep['origin']}"
            )
            assert abs(float(prod["y"]) - indep["y"]) <= 1e-12, (
                f"{window}: target y mismatch for "
                f"{indep['division']}@{indep['origin']}"
            )
            assert set(prod["predictors"]) == set(indep["predictors"]), (
                f"{window}: predictor keys mismatch for "
                f"{indep['division']}@{indep['origin']}"
            )
            for column, value in indep["predictors"].items():
                assert abs(float(prod["predictors"][column]) - value) <= 1e-12, (
                    f"{window}: predictor {column} mismatch for "
                    f"{indep['division']}@{indep['origin']}"
                )
        start, end = spec["origins"]
        expected_origins = month_range(start, end)
        for origin in expected_origins:
            for division in DIVISIONS:
                assert scorecard_module.is_valid_row(
                    panel, terms, division, origin
                ) == independent_valid(panel, division, origin), (
                    f"is_valid_row mismatch for {division}@{origin}"
                )

    origin_slice_cache: dict[tuple[str, str], dict] = {}
    for window, rows in independent_rows_by_window.items():
        for row in rows:
            origin_slice_cache.setdefault(
                (row["division"], row["origin"]), row
            )
    for (division, origin), indep in origin_slice_cache.items():
        reference = panel_module.origin_slice(panel, origin, division, terms)
        assert reference.origin == origin
        assert reference.division == division
        assert reference.target_month == shift_month(origin, 3), (
            f"origin_slice target month mismatch for {division}@{origin}"
        )
        assert reference.predictor_months == (
            shift_month(origin, -3),
            origin,
        ), f"origin_slice predictor months mismatch for {division}@{origin}"
        assert abs(reference.target_value - indep["y"]) <= 1e-12
        assert dict(reference.predictors) == indep["predictors"] or all(
            abs(float(reference.predictors[column]) - indep["predictors"][column])
            <= 1e-12
            for column in indep["predictors"]
        ), f"origin_slice predictors mismatch for {division}@{origin}"

    expected_valid_counts = []
    expected_valid_by_origin = []
    for window, spec in WINDOW_SPECS.items():
        rows = independent_rows_by_window[window]
        start, end = spec["origins"]
        origins = month_range(start, end)
        origin_counts = {
            origin: sum(1 for row in rows if row["origin"] == origin)
            for origin in origins
        }
        for origin in origins:
            expected_valid_by_origin.append(
                {
                    "window": window,
                    "origin": origin,
                    "target_month": shift_month(origin, 3),
                    "valid_rows": origin_counts[origin],
                }
            )
        expected_valid_counts.append(
            {
                "window": window,
                "total_valid_rows": sum(origin_counts.values()),
                "origin_count": sum(1 for count in origin_counts.values() if count > 0),
            }
        )
    assert production_valid_counts == expected_valid_counts, (
        "production valid_row counts differ from independent windows"
    )
    assert production_by_origin == expected_valid_by_origin, (
        "production valid_rows_by_origin differs from independent windows"
    )
    assert stored_json["valid_row_counts"] == expected_valid_counts, (
        "stored valid_row_counts differ from independent windows"
    )
    assert stored_json["valid_rows_by_origin"] == expected_valid_by_origin, (
        "stored valid_rows_by_origin differ from independent windows"
    )

    with (RESULTS_DIR / "valid_row_counts.csv").open(
        "r", encoding="utf-8", newline=""
    ) as handle:
        stored_counts_csv = [
            {
                "window": raw["window"],
                "total_valid_rows": int(raw["total_valid_rows"]),
                "origin_count": int(raw["origin_count"]),
            }
            for raw in csv.DictReader(handle)
        ]
    assert stored_counts_csv == expected_valid_counts, (
        "stored valid_row_counts.csv differs from independent windows"
    )
    with (RESULTS_DIR / "valid_rows_by_origin.csv").open(
        "r", encoding="utf-8", newline=""
    ) as handle:
        stored_by_origin_csv = [
            {
                "window": raw["window"],
                "origin": raw["origin"],
                "target_month": raw["target_month"],
                "valid_rows": int(raw["valid_rows"]),
            }
            for raw in csv.DictReader(handle)
        ]
    assert stored_by_origin_csv == expected_valid_by_origin, (
        "stored valid_rows_by_origin.csv differs from independent windows"
    )

    fit_windows = {
        "initial": "fit_through_2021_12",
        "fresh": "fit_through_2023_12",
    }
    independent_fits: dict[str, dict[int, dict]] = {"initial": {}, "fresh": {}}
    for fit_name, window in fit_windows.items():
        rows = independent_rows_by_window[window]
        stored_fit_section = stored_json["fits"][fit_name]
        assert stored_fit_section["fit_window"] == window, (
            f"{fit_name}: stored fit_window {stored_fit_section['fit_window']!r}"
        )
        for model in (0, 1, 2):
            columns = EXPECTED_SLOPE_ORDER[model]
            independent = independent_fit(rows, columns)
            independent_fits[fit_name][model] = independent
            prod_fit = scorecard_module.fit_model(
                production_rows_by_window[window], model
            )
            stored_fit = stored_fit_section["models"][str(model)]
            compare_fit(
                prod_fit,
                stored_fit,
                independent,
                columns,
                f"{fit_name} model {model}",
            )

    for window, fit_name, expected_origins, expected_targets in (
        (
            "fresh_eval",
            "fresh",
            WINDOW_SPECS["fresh_eval"]["origins"],
            WINDOW_SPECS["fresh_eval"]["targets"],
        ),
        (
            "episode_2022_23_eval",
            "initial",
            WINDOW_SPECS["episode_2022_23_eval"]["origins"],
            WINDOW_SPECS["episode_2022_23_eval"]["targets"],
        ),
    ):
        independent_rows = independent_rows_by_window[window]
        production_rows = production_rows_by_window[window]
        paired_key = (
            "paired_rows_fresh"
            if window == "fresh_eval"
            else "paired_rows_episode"
        )
        stored_paired = stored_json[paired_key]
        assert len(stored_paired) == len(independent_rows), (
            f"{window}: stored paired rows count {len(stored_paired)} != "
            f"{len(independent_rows)}"
        )
        assert [
            (row["origin"], row["division"]) for row in stored_paired
        ] == [
            (row["origin"], row["division"]) for row in independent_rows
        ], f"{window}: stored paired row keys/order mismatch"
        assert len({(row["origin"], row["division"]) for row in stored_paired}) == len(
            stored_paired
        ), f"{window}: duplicate division-origin keys in paired rows"
        expected_origins_set = set(month_range(*expected_origins))
        expected_targets_set = set(month_range(*expected_targets))
        assert {row["origin"] for row in stored_paired} == expected_origins_set, (
            f"{window}: stored paired origins outside frozen window"
        )
        assert {row["target_month"] for row in stored_paired} == expected_targets_set, (
            f"{window}: stored paired targets outside frozen window"
        )
        if window == "fresh_eval":
            assert not (
                {"2023-10", "2023-11", "2023-12"}
                & {row["origin"] for row in stored_paired}
            ), "fresh evaluation includes origins 2023-10..2023-12"
        production_fits = {
            model: scorecard_module.fit_model(
                production_rows_by_window[fit_windows[fit_name]], model
            )
            for model in (0, 1, 2)
        }
        production_predictions = {
            model: scorecard_module.predict_rows(
                production_fits[model], production_rows
            )
            for model in (0, 1, 2)
        }
        for index, (stored_row, indep_row, prod_row) in enumerate(
            zip(stored_paired, independent_rows, production_rows)
        ):
            assert stored_row["target_month"] == indep_row["target_month"]
            assert abs(float(stored_row["y"]) - indep_row["y"]) <= 1e-10
            assert abs(float(stored_row["y"]) - float(prod_row["y"])) <= 1e-12
            for model in (0, 1, 2):
                columns = EXPECTED_SLOPE_ORDER[model]
                expected_pred = independent_predict(
                    independent_fits[fit_name][model], columns, indep_row
                )
                assert abs(
                    float(stored_row[f"pred{model}"]) - expected_pred
                ) <= 1e-10, (
                    f"{window}: stored pred{model} mismatch at row {index}"
                )
                assert abs(
                    float(stored_row[f"pred{model}"])
                    - float(production_predictions[model][index])
                ) <= 1e-10, (
                    f"{window}: production predict_rows model {model} "
                    f"mismatch at row {index}"
                )

    fresh_fit_rows = production_rows_by_window["fit_through_2023_12"]
    initial_fit_rows = production_rows_by_window["fit_through_2021_12"]
    episode_rows_prod = production_rows_by_window["episode_2022_23_eval"]
    fresh_eval_rows_prod = production_rows_by_window["fresh_eval"]

    assert all(
        row["target_month"] <= "2023-12" for row in fresh_fit_rows
    ), "fresh fit sample contains targets after 2023-12"
    assert all(row["origin"] <= "2023-09" for row in fresh_fit_rows), (
        "fresh fit sample contains origins after 2023-09"
    )
    assert not any(row["origin"] >= "2024-01" for row in fresh_fit_rows), (
        "fresh fit sample contains evaluation origins"
    )
    assert all(
        row["target_month"] <= "2021-12" for row in initial_fit_rows
    ), "initial fit sample contains targets after 2021-12"
    assert all(row["origin"] <= "2021-09" for row in initial_fit_rows)
    assert all(
        "2022-01" <= row["target_month"] <= "2023-12"
        for row in episode_rows_prod
    ), "episode rows contain targets outside 2022-01..2023-12"
    assert all(
        "2021-10" <= row["origin"] <= "2023-09"
        for row in episode_rows_prod
    )
    assert all(
        "2024-01" <= row["origin"] <= "2025-09"
        for row in fresh_eval_rows_prod
    ), "fresh evaluation rows contain origins outside 2024-01..2025-09"

    fresh_paired = stored_json["paired_rows_fresh"]
    fresh_mae2 = 0.0
    by_origin_fresh: dict[str, list[float]] = {}
    for row in fresh_paired:
        error = abs(float(row["pred2"]) - float(row["y"]))
        by_origin_fresh.setdefault(row["origin"], []).append(error)
    origin_means = [
        math.fsum(errors) / len(errors)
        for _, errors in sorted(by_origin_fresh.items())
    ]
    fresh_mae2 = float(math.fsum(origin_means) / len(origin_means))

    stored_shuffle = stored_json["shuffle"]
    assert stored_shuffle["draws"] == 1000 and len(
        stored_shuffle["shuffled_model2_maes"]
    ) == 1000, "stored shuffle does not have 1000 draws"
    assert abs(
        float(stored_shuffle["real_model2_mae"]) - fresh_mae2
    ) <= 1e-12, "stored shuffle real Model 2 MAE != fresh paired Model 2 MAE"

    shuffle_rows_one, shuffle_info_one = scorecard_module.run_shuffle(
        fresh_fit_rows,
        fresh_eval_rows_prod,
        terms,
        fresh_mae2,
        draws=1,
    )
    assert len(shuffle_rows_one) == 1
    assert shuffle_info_one["seed"] == 3519
    assert abs(
        float(shuffle_info_one["shuffled_model2_maes"][0])
        - float(stored_shuffle["shuffled_model2_maes"][0])
    ) <= 1e-10, "single-draw shuffle MAE does not match stored draw 1 on fresh rows"

    perturbed_panel = copy_panel(panel)
    perturbed_panel.values["C10"]["2024-04"] *= 1.10
    perturbed_rows_by_window, _, _ = scorecard_module.build_windows(
        perturbed_panel, terms
    )
    baseline_fresh_map = {
        (row["origin"], row["division"]): row
        for row in production_rows_by_window["fresh_eval"]
    }
    perturbed_fresh_map = {
        (row["origin"], row["division"]): row
        for row in perturbed_rows_by_window["fresh_eval"]
    }
    key = ("2024-01", "C10")
    assert key in baseline_fresh_map and key in perturbed_fresh_map
    baseline_row = baseline_fresh_map[key]
    perturbed_row = perturbed_fresh_map[key]
    for column in EXPECTED_SLOPE_ORDER[2]:
        assert abs(
            float(perturbed_row["predictors"][column])
            - float(baseline_row["predictors"][column])
        ) <= 1e-12, (
            f"post-origin price perturbation changed predictor {column} at {key}"
        )
    assert abs(float(perturbed_row["y"]) - float(baseline_row["y"])) > 1e-6, (
        "perturbing target month did not change the target"
    )
    assert perturbed_row["target_month"] == baseline_row["target_month"]

    baseline_fresh_fit = production_rows_by_window["fit_through_2023_12"]
    perturbed_fresh_fit = perturbed_rows_by_window["fit_through_2023_12"]
    assert [
        (row["origin"], row["division"]) for row in perturbed_fresh_fit
    ] == [
        (row["origin"], row["division"]) for row in baseline_fresh_fit
    ], "evaluation target perturbation changed the fresh fit sample keys"
    for base_row, changed_row in zip(baseline_fresh_fit, perturbed_fresh_fit):
        assert abs(float(base_row["y"]) - float(changed_row["y"])) <= 1e-12
        for column in EXPECTED_SLOPE_ORDER[2]:
            assert abs(
                float(base_row["predictors"][column])
                - float(changed_row["predictors"][column])
            ) <= 1e-12
    for model in (0, 1, 2):
        perturbed_fit = scorecard_module.fit_model(perturbed_fresh_fit, model)
        stored_fit = stored_json["fits"]["fresh"]["models"][str(model)]
        for column in EXPECTED_SLOPE_ORDER[model]:
            assert abs(
                perturbed_fit["slopes"][column] - stored_fit["slopes"][column]
            ) <= 1e-10, (
                f"perturbing evaluation target changed fresh fit slope {column}"
            )
        for division in DIVISIONS:
            assert abs(
                perturbed_fit["intercepts"][division]
                - stored_fit["intercepts"][division]
            ) <= 1e-10, (
                f"perturbing evaluation target changed fresh intercept {division}"
            )

    invalid_zero = copy_panel(panel)
    invalid_zero.values["C17"]["2024-01"] = 0.0
    assert not independent_valid(invalid_zero, "C10", "2024-01")
    assert not scorecard_module.is_valid_row(invalid_zero, terms, "C10", "2024-01")

    invalid_nan = copy_panel(panel)
    invalid_nan.values["C17"]["2023-10"] = float("nan")
    assert not independent_valid(invalid_nan, "C10", "2024-01")
    assert not scorecard_module.is_valid_row(invalid_nan, terms, "C10", "2024-01")

    invalid_missing = copy_panel(panel)
    del invalid_missing.values["C17"]["2024-01"]
    assert not independent_valid(invalid_missing, "C10", "2024-01")
    assert not scorecard_module.is_valid_row(
        invalid_missing, terms, "C10", "2024-01"
    )

    invalid_utility = copy_panel(panel)
    del invalid_utility.values[UTILITY]["2024-01"]
    assert not independent_valid(invalid_utility, "C10", "2024-01")
    assert not scorecard_module.is_valid_row(
        invalid_utility, terms, "C10", "2024-01"
    )

    invalid_target = copy_panel(panel)
    del invalid_target.values["C10"]["2024-04"]
    assert not independent_valid(invalid_target, "C10", "2024-01")
    assert not scorecard_module.is_valid_row(
        invalid_target, terms, "C10", "2024-01"
    )

    invalid_rows_by_window, _, _ = scorecard_module.build_windows(
        invalid_zero, terms
    )
    invalid_fresh_keys = {
        (row["origin"], row["division"])
        for row in invalid_rows_by_window["fresh_eval"]
    }
    assert ("2024-01", "C10") not in invalid_fresh_keys, (
        "build_windows included a row with a non-positive required observation"
    )
    assert len(invalid_rows_by_window["fresh_eval"]) < 441, (
        "build_windows did not drop invalid rows"
    )
    for row in invalid_rows_by_window["fresh_eval"]:
        assert independent_valid(invalid_zero, row["division"], row["origin"]), (
            f"build_windows emitted invalid row {row['division']}@{row['origin']}"
        )

    print(
        "ok: validity/windows match, nested OLS fits match independent "
        "reference and stored fits, evaluation rows identical across models "
        "and shuffle, no lookahead/refit"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
