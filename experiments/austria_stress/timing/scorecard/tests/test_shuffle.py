#!/usr/bin/env python3
"""Contract test: supplier-weight shuffle reference and stored shuffle results."""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import copy
import csv
import json
import math
import random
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
BASE_COLUMNS = (
    "own_growth",
    "leave_customer_out_mean",
    "utility_growth",
    "utility_interaction",
    "pooled_supplier_term",
)
MODEL2_COLUMNS = BASE_COLUMNS + ("network_term",)
SELECTED_DRAWS = (1, 2, 500, 1000)


def shift_month(period: str, months: int) -> str:
    year_text, month_text = period.split("-")
    total = int(year_text) * 12 + (int(month_text) - 1) + months
    year, month_index = divmod(total, 12)
    return f"{year:04d}-{month_index + 1:02d}"


def growth_independent(panel, division: str, origin: str) -> float:
    prior = shift_month(origin, -3)
    current_value = float(panel.value(division, origin))
    prior_value = float(panel.value(division, prior))
    return 100.0 * math.log(current_value / prior_value)


def build_row_data(panel, terms: dict, rows: list[dict]) -> list[dict]:
    built: list[dict] = []
    for row in rows:
        division = row["division"]
        origin = row["origin"]
        suppliers = SUPPLIERS[division]
        own_growth = growth_independent(panel, division, origin)
        supplier_growths = {
            supplier: growth_independent(panel, supplier, origin)
            for supplier in suppliers
        }
        leave_mean = math.fsum(supplier_growths.values()) / len(suppliers)
        utility_growth = growth_independent(panel, panel_module.UTILITY_DIVISION, origin)
        d_value = float(terms["d_utility"][division])
        m_value = float(terms["m"][division])
        base = np.asarray(
            [
                own_growth,
                leave_mean,
                utility_growth,
                d_value * utility_growth,
                m_value * leave_mean,
            ],
            dtype=float,
        )
        deviations = np.asarray(
            [
                supplier_growths[supplier] - leave_mean
                for supplier in suppliers
            ],
            dtype=float,
        )
        target_value = float(panel.value(division, shift_month(origin, 3)))
        current_value = float(panel.value(division, origin))
        y_value = 100.0 * math.log(target_value / current_value)

        for index, column in enumerate(BASE_COLUMNS):
            predicted = float(row["predictors"][column])
            assert abs(predicted - float(base[index])) <= 1e-12, (
                f"row predictor {column} mismatch for {division}@{origin}"
            )
        assert abs(float(row["y"]) - y_value) <= 1e-12, (
            f"row target mismatch for {division}@{origin}"
        )
        built.append(
            {
                "division": division,
                "origin": origin,
                "y": y_value,
                "base": base,
                "deviations": deviations,
            }
        )
    return built


def network_values(row_data: list[dict], draw_weights: dict[str, list[float]]) -> np.ndarray:
    values = np.empty(len(row_data), dtype=float)
    for index, row in enumerate(row_data):
        weights = draw_weights[row["division"]]
        values[index] = math.fsum(
            weights[k] * float(row["deviations"][k]) for k in range(20)
        )
    return values


def independent_mae(predictions: np.ndarray, y_values: np.ndarray, row_data: list[dict]) -> float:
    by_origin: dict[str, list[float]] = {}
    for index, row in enumerate(row_data):
        error = abs(float(predictions[index]) - float(y_values[index]))
        by_origin.setdefault(row["origin"], []).append(error)
    origin_means = [
        math.fsum(errors) / len(errors)
        for _, errors in sorted(by_origin.items())
    ]
    return float(math.fsum(origin_means) / len(origin_means))


def independent_model2_mae(
    fit_data: list[dict],
    eval_data: list[dict],
    draw_weights: dict[str, list[float]],
) -> float:
    y_fit = np.asarray([row["y"] for row in fit_data], dtype=float)
    x_fit = np.empty((len(fit_data), 6), dtype=float)
    base_fit = np.asarray([row["base"] for row in fit_data], dtype=float)
    x_fit[:, :5] = base_fit
    x_fit[:, 5] = network_values(fit_data, draw_weights)

    groups: list[np.ndarray] = []
    divisions_fit = [row["division"] for row in fit_data]
    for division in DIVISIONS:
        indices = np.asarray(
            [i for i, value in enumerate(divisions_fit) if value == division],
            dtype=int,
        )
        assert len(indices) > 0, f"no fit rows for {division}"
        groups.append(indices)

    y_demeaned = y_fit.copy()
    x_demeaned = x_fit.copy()
    mean_y: list[float] = []
    mean_x: list[np.ndarray] = []
    for indices in groups:
        ym = float(np.mean(y_fit[indices]))
        xm = np.mean(x_fit[indices], axis=0)
        mean_y.append(ym)
        mean_x.append(xm)
        y_demeaned[indices] -= ym
        x_demeaned[indices] -= xm
    slopes, _, rank, _ = np.linalg.lstsq(x_demeaned, y_demeaned, rcond=None)
    assert int(rank) == 6, f"independent fit rank {rank} != 6"
    slopes = np.asarray(slopes, dtype=float)
    intercepts = np.asarray(
        [
            mean_y[index] - float(np.dot(slopes, mean_x[index]))
            for index in range(len(DIVISIONS))
        ],
        dtype=float,
    )
    division_index = {division: index for index, division in enumerate(DIVISIONS)}

    y_eval = np.asarray([row["y"] for row in eval_data], dtype=float)
    x_eval = np.empty((len(eval_data), 6), dtype=float)
    x_eval[:, :5] = np.asarray([row["base"] for row in eval_data], dtype=float)
    x_eval[:, 5] = network_values(eval_data, draw_weights)
    alpha = np.asarray(
        [intercepts[division_index[row["division"]]] for row in eval_data],
        dtype=float,
    )
    predictions = alpha + x_eval.dot(slopes)
    return independent_mae(predictions, y_eval, eval_data)


def load_shuffle_csv(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for raw in csv.DictReader(handle):
            rows.append(
                {
                    "draw": int(raw["draw"]),
                    "real_model2_mae": float(raw["real_model2_mae"]),
                    "shuffled_model2_mae": float(raw["shuffled_model2_mae"]),
                }
            )
    return rows


def main() -> int:
    panel = panel_module.load_panel()
    terms = panel_module.load_supplier_terms()
    terms_before = copy.deepcopy(terms)

    assert scorecard_module.SHUFFLE_SEED == 3519, (
        f"SHUFFLE_SEED is {scorecard_module.SHUFFLE_SEED}, expected 3519"
    )
    assert scorecard_module.SHUFFLE_DRAWS == 1000, (
        f"SHUFFLE_DRAWS is {scorecard_module.SHUFFLE_DRAWS}, expected 1000"
    )

    stored_json = json.loads((RESULTS_DIR / "scorecard.json").read_text(encoding="utf-8"))
    stored_shuffle = stored_json["shuffle"]
    assert stored_shuffle["seed"] == 3519, (
        f"stored shuffle seed is {stored_shuffle['seed']}, expected 3519"
    )
    assert stored_shuffle["draws"] == 1000, (
        f"stored shuffle draws is {stored_shuffle['draws']}, expected 1000"
    )
    assert stored_json["design"]["shuffle_seed"] == 3519
    assert stored_json["design"]["shuffle_draws"] == 1000

    stored_csv_rows = load_shuffle_csv(RESULTS_DIR / "shuffle_mae.csv")
    assert len(stored_csv_rows) == 1000, (
        f"stored shuffle_mae.csv has {len(stored_csv_rows)} rows"
    )
    assert [row["draw"] for row in stored_csv_rows] == list(range(1, 1001)), (
        "stored shuffle draws are not 1..1000 in order"
    )
    stored_csv_maes = [row["shuffled_model2_mae"] for row in stored_csv_rows]
    stored_json_maes = [float(value) for value in stored_shuffle["shuffled_model2_maes"]]
    assert len(stored_json_maes) == 1000
    for index in range(1000):
        assert stored_csv_rows[index]["shuffled_model2_mae"] == stored_json_maes[index], (
            f"stored shuffle CSV/JSON MAE mismatch at draw {index + 1}"
        )

    fresh_mae2 = None
    for row in stored_json["mae_summary"]:
        if row["window"] == "fresh_eval" and row["model"] == 2:
            fresh_mae2 = float(row["mae"])
    assert fresh_mae2 is not None, "stored mae_summary lacks fresh model 2"
    assert stored_shuffle["real_model2_mae"] == fresh_mae2, (
        "stored shuffle real_model2_mae does not match fresh model 2 MAE"
    )
    for row in stored_csv_rows:
        assert row["real_model2_mae"] == fresh_mae2, (
            f"stored shuffle CSV real_model2_mae wrong at draw {row['draw']}"
        )

    rows_by_window, _, _ = scorecard_module.build_windows(panel, terms)
    fresh_fit_rows = rows_by_window["fit_through_2023_12"]
    fresh_eval_rows = rows_by_window["fresh_eval"]
    assert len(fresh_eval_rows) == 441, (
        f"fresh evaluation rows count {len(fresh_eval_rows)} != 441"
    )

    fit_data = build_row_data(panel, terms, fresh_fit_rows)
    eval_data = build_row_data(panel, terms, fresh_eval_rows)

    original_weights: dict[str, list[float]] = {}
    for division in DIVISIONS:
        weights = terms["supplier_weights"][division]
        assert list(weights.keys()) == list(SUPPLIERS[division]), (
            f"supplier weight key order mismatch for {division}"
        )
        assert division not in weights, f"self weight present for {division}"
        assert panel_module.UTILITY_DIVISION not in weights, (
            f"utility weight present in supplier terms for {division}"
        )
        values = [float(weights[supplier]) for supplier in SUPPLIERS[division]]
        assert len(values) == 20, (
            f"customer {division} has {len(values)} supplier weights"
        )
        assert abs(math.fsum(values) - float(terms["m"][division])) <= 1e-12, (
            f"original column total does not match m_j for {division}"
        )
        original_weights[division] = values

    rng = random.Random(3519)
    selected_draw_weights: dict[int, dict[str, list[float]]] = {}
    for draw in range(1, 1001):
        draw_weights: dict[str, list[float]] = {}
        for customer in DIVISIONS:
            permuted = list(original_weights[customer])
            rng.shuffle(permuted)
            assert len(permuted) == 20, (
                f"draw {draw} customer {customer} has {len(permuted)} weights"
            )
            assert customer not in SUPPLIERS[customer], (
                "customer appears in its own supplier set"
            )
            assert all(supplier != customer for supplier in SUPPLIERS[customer])
            assert all(supplier != panel_module.UTILITY_DIVISION for supplier in SUPPLIERS[customer])
            assert sorted(permuted) == sorted(original_weights[customer]), (
                f"draw {draw} customer {customer} changed weight multiset"
            )
            assert math.fsum(permuted) == math.fsum(original_weights[customer]), (
                f"draw {draw} customer {customer} changed column total"
            )
            assert abs(math.fsum(permuted) - float(terms["m"][customer])) <= 1e-12, (
                f"draw {draw} customer {customer} changed m_j"
            )
            assert terms["d_utility"][customer] == terms_before["d_utility"][customer], (
                f"draw {draw} customer {customer} changed d_j"
            )
            draw_weights[customer] = permuted
        if draw in SELECTED_DRAWS:
            selected_draw_weights[draw] = draw_weights

    assert sorted(selected_draw_weights) == list(SELECTED_DRAWS)

    production_rows, production_info = scorecard_module.run_shuffle(
        fresh_fit_rows,
        fresh_eval_rows,
        terms,
        fresh_mae2,
    )
    assert terms == terms_before, "run_shuffle mutated supplier terms"
    assert production_info["seed"] == 3519, (
        f"run_shuffle returned seed {production_info['seed']}, expected 3519"
    )
    assert production_info["draws"] == 1000, (
        f"run_shuffle returned draws {production_info['draws']}, expected 1000"
    )
    assert len(production_rows) == 1000, (
        f"run_shuffle returned {len(production_rows)} draw rows"
    )
    assert [row["draw"] for row in production_rows] == list(range(1, 1001))
    assert production_info["real_model2_mae"] == fresh_mae2, (
        "run_shuffle real_model2_mae does not match fresh model 2 MAE"
    )
    production_maes = [float(value) for value in production_info["shuffled_model2_maes"]]
    assert len(production_maes) == 1000, (
        f"run_shuffle returned {len(production_maes)} shuffled MAEs"
    )
    for index in range(1000):
        row = production_rows[index]
        assert row["real_model2_mae"] == fresh_mae2
        assert abs(row["shuffled_model2_mae"] - production_maes[index]) <= 1e-12, (
            f"run_shuffle row/info MAE mismatch at draw {index + 1}"
        )
        assert abs(production_maes[index] - stored_csv_maes[index]) <= 1e-12, (
            f"run_shuffle MAE differs from stored CSV at draw {index + 1}: "
            f"{production_maes[index]!r} != {stored_csv_maes[index]!r}"
        )
        assert abs(production_maes[index] - stored_json_maes[index]) <= 1e-12, (
            f"run_shuffle MAE differs from stored JSON at draw {index + 1}"
        )

    independent_beats = sum(1 for value in stored_csv_maes if value > fresh_mae2)
    production_beats = sum(1 for value in production_maes if value > fresh_mae2)
    assert production_beats == independent_beats, (
        f"strictly-greater beat count {production_beats} != independent {independent_beats}"
    )
    assert production_info["beats_count"] == independent_beats, (
        f"run_shuffle beats_count {production_info['beats_count']} != {independent_beats}"
    )
    assert stored_shuffle["beats_count"] == independent_beats, (
        f"stored beats_count {stored_shuffle['beats_count']} != {independent_beats}"
    )

    for draw in SELECTED_DRAWS:
        expected_mae = independent_model2_mae(
            fit_data, eval_data, selected_draw_weights[draw]
        )
        production_mae = production_maes[draw - 1]
        stored_mae = stored_csv_maes[draw - 1]
        assert abs(production_mae - expected_mae) <= 1e-12, (
            f"draw {draw} production MAE {production_mae!r} != "
            f"independent 3519 reference {expected_mae!r}"
        )
        assert abs(stored_mae - expected_mae) <= 1e-12, (
            f"draw {draw} stored MAE {stored_mae!r} != "
            f"independent 3519 reference {expected_mae!r}"
        )

    print(
        "ok: 1000-draw within-customer shuffle preserves column totals, "
        "weight multisets, excludes self purchases, matches seed-3519 "
        "reference and stored MAEs"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
