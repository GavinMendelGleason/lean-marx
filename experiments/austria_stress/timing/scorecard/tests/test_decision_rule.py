#!/usr/bin/env python3
"""Contract test: decision rule, boundary conditions and counterexample publication."""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import csv
import json
import math
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[5]
SCORECARD_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = SCORECARD_DIR / "results"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(SCORECARD_DIR) not in sys.path:
    sys.path.insert(0, str(SCORECARD_DIR))

import scorecard as scorecard_module


def load_csv(
    path: Path,
    text_fields: tuple[str, ...] = (),
    float_fields: tuple[str, ...] = (),
    int_fields: tuple[str, ...] = (),
) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for raw in csv.DictReader(handle):
            row: dict = {}
            for field in text_fields:
                row[field] = raw[field]
            for field in float_fields:
                row[field] = float(raw[field])
            for field in int_fields:
                row[field] = int(raw[field])
            rows.append(row)
    return rows


def assert_decision_matches(actual: dict, expected: dict, label: str) -> None:
    for key in (
        "mae1",
        "mae2",
        "relative_improvement",
        "relative_improvement_min",
        "shuffle_beats",
        "shuffle_draws",
        "shuffle_beats_min",
    ):
        assert abs(float(actual[key]) - float(expected[key])) <= 1e-12, (
            f"{label}: {key} differs: {actual[key]!r} != {expected[key]!r}"
        )
    for key in (
        "relative_improvement_pass",
        "shuffle_benchmark_pass",
        "both_years_pass",
        "all_conditions_pass",
        "verdict",
    ):
        assert actual[key] == expected[key], (
            f"{label}: {key} differs: {actual[key]!r} != {expected[key]!r}"
        )
    for year_key in ("year_2024", "year_2025"):
        for field in ("mae1", "mae2"):
            assert abs(
                float(actual[year_key][field]) - float(expected[year_key][field])
            ) <= 1e-12, f"{label}: {year_key}.{field} differs"
        assert actual[year_key]["pass"] == expected[year_key]["pass"], (
            f"{label}: {year_key}.pass differs"
        )


def main() -> int:
    stored_json = json.loads(
        (RESULTS_DIR / "scorecard.json").read_text(encoding="utf-8")
    )

    mae_csv = load_csv(
        RESULTS_DIR / "mae_summary.csv",
        ("window",),
        ("mae",),
        ("model", "origin_count", "row_count"),
    )
    yearly_csv = load_csv(
        RESULTS_DIR / "yearly_mae.csv",
        (),
        ("mae",),
        ("year", "model", "origin_count"),
    )
    paired_csv = load_csv(
        RESULTS_DIR / "paired_rows_fresh.csv",
        ("origin", "division", "target_month"),
        ("y", "pred0", "pred1", "pred2", "err0", "err1", "err2", "D_jt"),
    )
    shuffle_csv = load_csv(
        RESULTS_DIR / "shuffle_mae.csv",
        (),
        ("real_model2_mae", "shuffled_model2_mae"),
        ("draw",),
    )

    mae_lookup = {
        (row["window"], row["model"]): row["mae"] for row in mae_csv
    }
    mae1 = mae_lookup[("fresh_eval", 1)]
    mae2 = mae_lookup[("fresh_eval", 2)]
    yearly_lookup = {
        (row["year"], row["model"]): row["mae"] for row in yearly_csv
    }
    mae1_2024 = yearly_lookup[(2024, 1)]
    mae2_2024 = yearly_lookup[(2024, 2)]
    mae1_2025 = yearly_lookup[(2025, 1)]
    mae2_2025 = yearly_lookup[(2025, 2)]

    assert len(shuffle_csv) == 1000, (
        f"shuffle_mae.csv has {len(shuffle_csv)} rows"
    )
    assert [row["draw"] for row in shuffle_csv] == list(range(1, 1001)), (
        "shuffle_mae.csv draws are not 1..1000 in order"
    )
    shuffle_values = [row["shuffled_model2_mae"] for row in shuffle_csv]
    for row in shuffle_csv:
        assert row["real_model2_mae"] == mae2, (
            f"shuffle_mae.csv real MAE mismatch at draw {row['draw']}"
        )
    stored_shuffle = stored_json["shuffle"]
    assert stored_shuffle["draws"] == 1000
    assert len(stored_shuffle["shuffled_model2_maes"]) == 1000
    for index in range(1000):
        assert abs(
            float(stored_shuffle["shuffled_model2_maes"][index])
            - shuffle_values[index]
        ) <= 1e-12, (
            f"shuffle_mae.csv differs from scorecard.json at draw {index + 1}"
        )
    assert abs(float(stored_shuffle["real_model2_mae"]) - mae2) <= 1e-12

    mae1_json = None
    mae2_json = None
    for row in stored_json["mae_summary"]:
        if row["window"] == "fresh_eval" and row["model"] == 1:
            mae1_json = float(row["mae"])
        if row["window"] == "fresh_eval" and row["model"] == 2:
            mae2_json = float(row["mae"])
    assert mae1_json is not None and mae2_json is not None
    assert abs(mae1_json - mae1) <= 1e-12
    assert abs(mae2_json - mae2) <= 1e-12

    yearly_json = {
        (row["year"], row["model"]): float(row["mae"])
        for row in stored_json["yearly_mae"]
    }
    for key, value in (
        ((2024, 1), mae1_2024),
        ((2024, 2), mae2_2024),
        ((2025, 1), mae1_2025),
        ((2025, 2), mae2_2025),
    ):
        assert abs(yearly_json[key] - value) <= 1e-12, (
            f"yearly_mae.csv/JSON mismatch for {key}"
        )

    fresh_paired_csv = paired_csv
    fresh_paired_json = stored_json["paired_rows_fresh"]
    assert len(fresh_paired_csv) == len(fresh_paired_json) == 441

    relative_improvement = (mae1 - mae2) / mae1
    relative_improvement_pass = relative_improvement >= 0.05
    shuffle_beats = sum(1 for value in shuffle_values if value > mae2)
    shuffle_benchmark_pass = shuffle_beats >= 950
    year_2024_pass = mae2_2024 < mae1_2024
    year_2025_pass = mae2_2025 < mae1_2025
    both_years_pass = year_2024_pass and year_2025_pass
    all_conditions_pass = (
        relative_improvement_pass
        and shuffle_benchmark_pass
        and both_years_pass
    )
    verdict = "advance_to_model_2" if all_conditions_pass else "keep_model_1"

    expected_decision = {
        "mae1": mae1,
        "mae2": mae2,
        "relative_improvement": relative_improvement,
        "relative_improvement_min": 0.05,
        "relative_improvement_pass": relative_improvement_pass,
        "shuffle_beats": shuffle_beats,
        "shuffle_draws": 1000,
        "shuffle_beats_min": 950,
        "shuffle_benchmark_pass": shuffle_benchmark_pass,
        "year_2024": {
            "mae1": mae1_2024,
            "mae2": mae2_2024,
            "pass": year_2024_pass,
        },
        "year_2025": {
            "mae1": mae1_2025,
            "mae2": mae2_2025,
            "pass": year_2025_pass,
        },
        "both_years_pass": both_years_pass,
        "all_conditions_pass": all_conditions_pass,
        "verdict": verdict,
    }
    stored_decision = stored_json["decision"]
    assert_decision_matches(
        stored_decision, expected_decision, "stored decision vs independent"
    )
    assert stored_decision["relative_improvement_min"] == 0.05
    assert stored_decision["shuffle_draws"] == 1000
    assert stored_decision["shuffle_beats_min"] == 950

    production_decision = scorecard_module.apply_decision_rule(
        mae1,
        mae2,
        shuffle_values,
        mae1_2024,
        mae2_2024,
        mae1_2025,
        mae2_2025,
    )
    assert_decision_matches(
        production_decision,
        expected_decision,
        "production apply_decision_rule vs independent",
    )
    assert_decision_matches(
        production_decision,
        stored_decision,
        "production apply_decision_rule vs stored",
    )

    def call_rule(
        m1: float,
        m2: float,
        shuffled: list[float],
        m1_24: float,
        m2_24: float,
        m1_25: float,
        m2_25: float,
    ) -> dict:
        return scorecard_module.apply_decision_rule(
            m1, m2, shuffled, m1_24, m2_24, m1_25, m2_25
        )

    assert (10.0 - 9.5) / 10.0 == 0.05
    inclusive = call_rule(
        10.0, 9.5, [20.0] * 1000, 1.0, 0.9, 1.0, 0.9
    )
    assert inclusive["relative_improvement_pass"] is True, (
        "exactly 5% relative improvement did not pass condition 1"
    )
    assert inclusive["all_conditions_pass"] is True
    assert inclusive["verdict"] == "advance_to_model_2"

    below = call_rule(
        10.0,
        math.nextafter(9.5, 10.0),
        [20.0] * 1000,
        1.0,
        0.9,
        1.0,
        0.9,
    )
    assert below["relative_improvement"] < 0.05
    assert below["relative_improvement_pass"] is False, (
        "relative improvement below 5% passed condition 1"
    )
    assert below["all_conditions_pass"] is False
    assert below["verdict"] == "keep_model_1"

    pass_950 = call_rule(
        10.0,
        9.0,
        [10.0] * 950 + [9.0] * 50,
        1.0,
        0.5,
        1.0,
        0.5,
    )
    assert pass_950["shuffle_beats"] == 950
    assert pass_950["shuffle_benchmark_pass"] is True
    assert pass_950["all_conditions_pass"] is True
    assert pass_950["verdict"] == "advance_to_model_2"

    pass_all = call_rule(
        10.0, 9.0, [10.0] * 1000, 1.0, 0.5, 1.0, 0.5
    )
    assert pass_all["shuffle_beats"] == 1000
    assert pass_all["shuffle_benchmark_pass"] is True
    assert pass_all["verdict"] == "advance_to_model_2"

    fail_949 = call_rule(
        10.0,
        9.0,
        [10.0] * 949 + [9.0] * 1 + [8.0] * 50,
        1.0,
        0.5,
        1.0,
        0.5,
    )
    assert fail_949["shuffle_beats"] == 949
    assert fail_949["shuffle_benchmark_pass"] is False, (
        "949 strictly greater draws passed condition 2"
    )
    assert fail_949["all_conditions_pass"] is False
    assert fail_949["verdict"] == "keep_model_1"

    fail_tie950 = call_rule(
        10.0,
        9.0,
        [10.0] * 949 + [9.0] * 1,
        1.0,
        0.5,
        1.0,
        0.5,
    )
    assert fail_tie950["shuffle_draws"] == 950
    assert fail_tie950["shuffle_beats"] == 949
    assert fail_tie950["shuffle_benchmark_pass"] is False, (
        "tie with real MAE was counted as beaten"
    )
    assert fail_tie950["verdict"] == "keep_model_1"

    years_pass = call_rule(
        10.0, 9.0, [10.0] * 1000, 1.0, 0.5, 1.0, 0.5
    )
    assert years_pass["year_2024"]["pass"] is True
    assert years_pass["year_2025"]["pass"] is True
    assert years_pass["verdict"] == "advance_to_model_2"

    year_equal_2024 = call_rule(
        10.0, 9.0, [10.0] * 1000, 1.0, 1.0, 1.0, 0.5
    )
    assert year_equal_2024["year_2024"]["pass"] is False
    assert year_equal_2024["both_years_pass"] is False
    assert year_equal_2024["all_conditions_pass"] is False
    assert year_equal_2024["verdict"] == "keep_model_1"

    year_equal_2025 = call_rule(
        10.0, 9.0, [10.0] * 1000, 1.0, 0.5, 1.0, 1.0
    )
    assert year_equal_2025["year_2025"]["pass"] is False
    assert year_equal_2025["both_years_pass"] is False
    assert year_equal_2025["verdict"] == "keep_model_1"

    year_mixed = call_rule(
        10.0, 9.0, [10.0] * 1000, 1.0, 0.5, 1.0, 1.5
    )
    assert year_mixed["year_2024"]["pass"] is True
    assert year_mixed["year_2025"]["pass"] is False
    assert year_mixed["both_years_pass"] is False
    assert year_mixed["verdict"] == "keep_model_1"

    only_year_pass = call_rule(
        10.0,
        9.9,
        [9.0] * 1000,
        1.0,
        0.5,
        1.0,
        0.5,
    )
    assert only_year_pass["relative_improvement_pass"] is False
    assert only_year_pass["shuffle_benchmark_pass"] is False
    assert only_year_pass["both_years_pass"] is True
    assert only_year_pass["all_conditions_pass"] is False, (
        "conjunction verdict passed with only condition 3 true"
    )
    assert only_year_pass["verdict"] == "keep_model_1"

    only_relative_pass = call_rule(
        10.0,
        9.0,
        [9.0] * 1000,
        1.0,
        2.0,
        1.0,
        2.0,
    )
    assert only_relative_pass["relative_improvement_pass"] is True
    assert only_relative_pass["shuffle_benchmark_pass"] is False
    assert only_relative_pass["both_years_pass"] is False
    assert only_relative_pass["all_conditions_pass"] is False
    assert only_relative_pass["verdict"] == "keep_model_1"

    only_shuffle_pass = call_rule(
        10.0,
        9.9,
        [11.0] * 1000,
        1.0,
        2.0,
        1.0,
        2.0,
    )
    assert only_shuffle_pass["relative_improvement_pass"] is False
    assert only_shuffle_pass["shuffle_benchmark_pass"] is True
    assert only_shuffle_pass["both_years_pass"] is False
    assert only_shuffle_pass["all_conditions_pass"] is False
    assert only_shuffle_pass["verdict"] == "keep_model_1"

    counter = stored_json["counterexamples"]
    required_counter_fields = {
        "negative_D_rows",
        "negative_D_row_count",
        "non_beaten_shuffle_draws",
        "non_beaten_shuffle_draw_count",
        "year_specific_mae_pairs",
        "relative_improvement",
    }
    assert required_counter_fields <= set(counter), (
        f"counterexamples missing fields: "
        f"{sorted(required_counter_fields - set(counter))}"
    )

    negative_from_json = [
        row for row in fresh_paired_json if float(row["D_jt"]) < 0.0
    ]
    negative_from_csv = [
        row for row in fresh_paired_csv if row["D_jt"] < 0.0
    ]
    assert [
        (row["origin"], row["division"]) for row in negative_from_json
    ] == [
        (row["origin"], row["division"]) for row in negative_from_csv
    ], "negative D rows differ between paired_rows_fresh CSV and JSON"
    stored_negative = counter["negative_D_rows"]
    assert counter["negative_D_row_count"] == len(stored_negative) == len(
        negative_from_json
    ), "negative_D_row_count does not match derived negative D rows"
    for expected_row, actual_row in zip(negative_from_json, stored_negative):
        assert set(actual_row) == set(expected_row), (
            "negative_D_rows field set mismatch"
        )
        for key, value in expected_row.items():
            if isinstance(value, (int, float)):
                assert abs(float(actual_row[key]) - float(value)) <= 1e-12, (
                    f"negative_D_rows field {key} mismatch"
                )
            else:
                assert actual_row[key] == value, (
                    f"negative_D_rows field {key} mismatch"
                )
        assert float(actual_row["D_jt"]) < 0.0

    expected_non_beaten = [
        {
            "draw": row["draw"],
            "shuffled_model2_mae": row["shuffled_model2_mae"],
        }
        for row in shuffle_csv
        if row["shuffled_model2_mae"] <= mae2
    ]
    stored_non_beaten = counter["non_beaten_shuffle_draws"]
    assert counter["non_beaten_shuffle_draw_count"] == len(
        stored_non_beaten
    ) == len(expected_non_beaten), (
        "non_beaten_shuffle_draw_count does not match derived <= draws"
    )
    for expected_row, actual_row in zip(expected_non_beaten, stored_non_beaten):
        assert set(actual_row) == {"draw", "shuffled_model2_mae"}
        assert actual_row["draw"] == expected_row["draw"]
        assert abs(
            float(actual_row["shuffled_model2_mae"])
            - float(expected_row["shuffled_model2_mae"])
        ) <= 1e-12
        assert float(actual_row["shuffled_model2_mae"]) <= mae2
    json_non_beaten = [
        {
            "draw": index + 1,
            "shuffled_model2_mae": float(value),
        }
        for index, value in enumerate(stored_shuffle["shuffled_model2_maes"])
        if float(value) <= mae2
    ]
    assert len(json_non_beaten) == len(expected_non_beaten)
    assert [row["draw"] for row in json_non_beaten] == [
        row["draw"] for row in expected_non_beaten
    ]

    year_pairs = counter["year_specific_mae_pairs"]
    assert set(year_pairs) >= {"2024", "2025"}
    assert abs(year_pairs["2024"]["mae1"] - mae1_2024) <= 1e-12
    assert abs(year_pairs["2024"]["mae2"] - mae2_2024) <= 1e-12
    assert abs(year_pairs["2025"]["mae1"] - mae1_2025) <= 1e-12
    assert abs(year_pairs["2025"]["mae2"] - mae2_2025) <= 1e-12
    rel_counter = counter["relative_improvement"]
    assert abs(rel_counter["mae1"] - mae1) <= 1e-12
    assert abs(rel_counter["mae2"] - mae2) <= 1e-12
    assert abs(
        rel_counter["relative_improvement"] - relative_improvement
    ) <= 1e-12

    markdown_text = (RESULTS_DIR / "scorecard.md").read_text(encoding="utf-8")
    lines = markdown_text.splitlines()
    condition_lines = {
        prefix: [line for line in lines if line.startswith(prefix)]
        for prefix in ("- Condition 1", "- Condition 2", "- Condition 3")
    }
    for prefix, found in condition_lines.items():
        assert len(found) == 1, (
            f"scorecard.md has {len(found)} lines starting {prefix!r}"
        )
    condition1_line = condition_lines["- Condition 1"][0]
    condition2_line = condition_lines["- Condition 2"][0]
    condition3_line = condition_lines["- Condition 3"][0]
    assert f"pass = {str(relative_improvement_pass).lower()}" in condition1_line, (
        "scorecard.md condition 1 pass flag does not match stored numbers"
    )
    assert f"pass = {str(shuffle_benchmark_pass).lower()}" in condition2_line, (
        "scorecard.md condition 2 pass flag does not match stored numbers"
    )
    assert condition3_line.count(f"pass = {str(year_2024_pass).lower()}") >= 1
    assert condition3_line.count(f"pass = {str(year_2025_pass).lower()}") >= 1
    assert (
        f"- All conditions pass: {str(all_conditions_pass).lower()}"
        in markdown_text
    ), "scorecard.md all-conditions line does not match stored verdict"
    assert (
        f"Non-beaten shuffle draws (shuffled MAE <= real Model 2 MAE): "
        f"{counter['non_beaten_shuffle_draw_count']}"
    ) in markdown_text, "scorecard.md does not publish non-beaten shuffle count"
    assert (
        f"Fresh rows with negative D_jt (Model 1 lower absolute error): "
        f"{counter['negative_D_row_count']}"
    ) in markdown_text, "scorecard.md does not publish negative D row count"
    assert (
        f"- Verdict: `{verdict}`" in markdown_text
    ), "scorecard.md verdict does not match independent verdict"

    if stored_non_beaten:
        assert "| draw | shuffled_model2_mae |" in markdown_text
        for row in stored_non_beaten:
            expected_line = (
                f"| {row['draw']} | "
                f"{float(row['shuffled_model2_mae']):.9f} |"
            )
            assert expected_line in markdown_text, (
                f"scorecard.md missing non-beaten draw row {row['draw']}"
            )
    if stored_negative:
        assert (
            "| origin | division | target_month | y | err0 | err1 | err2 | D_jt |"
            in markdown_text
        )
        for row in stored_negative:
            expected_line = (
                f"| {row['origin']} | {row['division']} | {row['target_month']} | "
                f"{float(row['y']):.6f} | {float(row['err0']):.6f} | "
                f"{float(row['err1']):.6f} | {float(row['err2']):.6f} | "
                f"{float(row['D_jt']):.6f} |"
            )
            assert expected_line in markdown_text, (
                f"scorecard.md missing negative D row "
                f"{row['division']}@{row['origin']}"
            )

    if all_conditions_pass:
        assert stored_decision["all_conditions_pass"] is True
        assert stored_decision["verdict"] == "advance_to_model_2"
        assert "- Verdict: `keep_model_1`" not in markdown_text, (
            "scorecard.md falsely states keep_model_1 on passing verdict"
        )
    else:
        assert stored_decision["all_conditions_pass"] is False
        assert stored_decision["verdict"] == "keep_model_1"

    print(
        "ok: decision rule conditions, boundary cases and counterexamples "
        "match stored results and scorecard.md"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
