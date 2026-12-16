#!/usr/bin/env python3
"""Contract test: scoring, sensitivity, episode and named paper/metals terms."""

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
FRESH_QUARTERS = (
    "2024Q1",
    "2024Q2",
    "2024Q3",
    "2024Q4",
    "2025Q1",
    "2025Q2",
    "2025Q3",
)
NAMED_PAIRS = (("C17", "C18"), ("C24", "C25"))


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


def quarter_of_origin(origin: str) -> str:
    year = origin[:4]
    month = int(origin[5:7])
    return f"{year}Q{(month - 1) // 3 + 1}"


def growth_independent(panel, division: str, origin: str) -> float:
    prior = shift_month(origin, -3)
    return 100.0 * math.log(
        float(panel.value(division, origin))
        / float(panel.value(division, prior))
    )


def load_csv(
    path: Path,
    text_fields: tuple[str, ...],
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


def assert_rows_close(
    left: list[dict],
    right: list[dict],
    float_fields: set[str],
    label: str,
    tolerance: float = 1e-12,
) -> None:
    assert len(left) == len(right), (
        f"{label}: row count {len(left)} != {len(right)}"
    )
    for index, (left_row, right_row) in enumerate(zip(left, right)):
        assert set(left_row) <= set(right_row), (
            f"{label}: row {index} missing fields "
            f"{sorted(set(left_row) - set(right_row))}"
        )
        for key, value in left_row.items():
            if key in float_fields:
                assert abs(float(value) - float(right_row[key])) <= tolerance, (
                    f"{label}: row {index} field {key} differs: "
                    f"{value!r} != {right_row[key]!r}"
                )
            else:
                assert value == right_row[key], (
                    f"{label}: row {index} field {key} differs: "
                    f"{value!r} != {right_row[key]!r}"
                )


def equal_div_origin_mae(rows: list[dict], error_field: str) -> float:
    by_origin: dict[str, list[float]] = {}
    for row in rows:
        by_origin.setdefault(row["origin"], []).append(float(row[error_field]))
    assert by_origin, "cannot compute MAE on empty rows"
    origin_means = [
        math.fsum(errors) / len(errors)
        for _, errors in sorted(by_origin.items())
    ]
    return float(math.fsum(origin_means) / len(origin_means))


def mean_fields(rows: list[dict]) -> dict:
    return {
        "mean_D": math.fsum(float(row["D_jt"]) for row in rows) / len(rows),
        "mae1": math.fsum(float(row["err1"]) for row in rows) / len(rows),
        "mae2": math.fsum(float(row["err2"]) for row in rows) / len(rows),
        "n_rows": len(rows),
    }


def independent_named_terms(panel, terms: dict) -> list[dict]:
    window_origins = (
        ("fresh_eval", month_range("2024-01", "2025-09")),
        ("episode_2022_23_eval", month_range("2021-10", "2023-09")),
    )
    rows: list[dict] = []
    for window, origins in window_origins:
        for supplier, customer in NAMED_PAIRS:
            suppliers = SUPPLIERS[customer]
            weights = terms["supplier_weights"][customer]
            for origin in origins:
                growths = {
                    other: growth_independent(panel, other, origin)
                    for other in suppliers
                }
                leave_mean = math.fsum(growths.values()) / len(suppliers)
                supplier_growth = growths[supplier]
                weight = float(weights[supplier])
                rows.append(
                    {
                        "window": window,
                        "pair": f"{supplier}->{customer}",
                        "origin": origin,
                        "supplier_division": supplier,
                        "customer_division": customer,
                        "weight": weight,
                        "supplier_growth": supplier_growth,
                        "leave_customer_out_mean": leave_mean,
                        "network_term_component": weight
                        * (supplier_growth - leave_mean),
                    }
                )
    return rows


def main() -> int:
    panel = panel_module.load_panel()
    terms = panel_module.load_supplier_terms()
    stored_json = json.loads(
        (RESULTS_DIR / "scorecard.json").read_text(encoding="utf-8")
    )

    fresh_rows = load_csv(
        RESULTS_DIR / "paired_rows_fresh.csv",
        ("origin", "division", "target_month"),
        ("y", "pred0", "pred1", "pred2", "err0", "err1", "err2", "D_jt"),
    )
    episode_rows = load_csv(
        RESULTS_DIR / "paired_rows_episode.csv",
        ("origin", "division", "target_month"),
        ("y", "pred0", "pred1", "pred2", "err0", "err1", "err2", "D_jt"),
    )
    assert_rows_close(
        fresh_rows,
        stored_json["paired_rows_fresh"],
        {"y", "pred0", "pred1", "pred2", "err0", "err1", "err2", "D_jt"},
        "paired_rows_fresh CSV vs JSON",
    )
    assert_rows_close(
        episode_rows,
        stored_json["paired_rows_episode"],
        {"y", "pred0", "pred1", "pred2", "err0", "err1", "err2", "D_jt"},
        "paired_rows_episode CSV vs JSON",
    )

    for label, rows, expected_origins in (
        ("fresh", fresh_rows, month_range("2024-01", "2025-09")),
        ("episode", episode_rows, month_range("2021-10", "2023-09")),
    ):
        assert len(rows) == len(expected_origins) * 21, (
            f"{label}: row count {len(rows)} != {len(expected_origins) * 21}"
        )
        keys = [(row["origin"], row["division"]) for row in rows]
        assert len(set(keys)) == len(keys), f"{label}: duplicate division-origin rows"
        assert {row["origin"] for row in rows} == set(expected_origins), (
            f"{label}: origin set outside frozen window"
        )
        for origin in expected_origins:
            origin_rows = [row for row in rows if row["origin"] == origin]
            assert len(origin_rows) == 21, (
                f"{label}: origin {origin} has {len(origin_rows)} rows"
            )
            assert {row["division"] for row in origin_rows} == set(DIVISIONS), (
                f"{label}: origin {origin} division set mismatch"
            )
        for row in rows:
            assert row["target_month"] == shift_month(row["origin"], 3), (
                f"{label}: target_month != origin + 3 for "
                f"{row['division']}@{row['origin']}"
            )
            expected_y = 100.0 * math.log(
                float(panel.value(row["division"], row["target_month"]))
                / float(panel.value(row["division"], row["origin"]))
            )
            assert abs(float(row["y"]) - expected_y) <= 1e-12, (
                f"{label}: stored y differs from panel target for "
                f"{row['division']}@{row['origin']}"
            )
            for model in (0, 1, 2):
                y_value = float(row["y"])
                pred = float(row[f"pred{model}"])
                err = float(row[f"err{model}"])
                assert abs(err - abs(pred - y_value)) <= 1e-12, (
                    f"{label}: err{model} != |pred - y| for "
                    f"{row['division']}@{row['origin']}"
                )
            assert abs(
                float(row["D_jt"]) - (float(row["err1"]) - float(row["err2"]))
            ) <= 1e-12, (
                f"{label}: D_jt != err1 - err2 for "
                f"{row['division']}@{row['origin']}"
            )

    mae_csv = load_csv(
        RESULTS_DIR / "mae_summary.csv",
        ("window",),
        ("mae",),
        ("model", "origin_count", "row_count"),
    )
    assert_rows_close(
        mae_csv,
        stored_json["mae_summary"],
        {"mae"},
        "mae_summary CSV vs JSON",
    )
    mae_float_fields = {"mae"}
    for window, rows in (
        ("fresh_eval", fresh_rows),
        ("episode_2022_23_eval", episode_rows),
    ):
        expected_origin_count = len({row["origin"] for row in rows})
        expected_summary: list[dict] = []
        for model in (0, 1, 2):
            expected_mae = equal_div_origin_mae(rows, f"err{model}")
            expected_summary.append(
                {
                    "window": window,
                    "model": model,
                    "mae": expected_mae,
                    "origin_count": expected_origin_count,
                    "row_count": len(rows),
                }
            )
            stored_rows = [
                row
                for row in mae_csv
                if row["window"] == window and row["model"] == model
            ]
            assert len(stored_rows) == 1
            assert abs(stored_rows[0]["mae"] - expected_mae) <= 1e-12, (
                f"{window} model {model}: stored MAE {stored_rows[0]['mae']!r} "
                f"!= independent {expected_mae!r}"
            )
            assert stored_rows[0]["origin_count"] == expected_origin_count
            assert stored_rows[0]["row_count"] == len(rows)
            production_mae = scorecard_module.primary_mae(
                rows, [float(row[f"err{model}"]) for row in rows]
            )
            assert abs(production_mae - expected_mae) <= 1e-12, (
                f"{window} model {model}: production primary_mae "
                f"{production_mae!r} != independent {expected_mae!r}"
            )
        production_summary = scorecard_module.summarize_mae(window, rows)
        assert_rows_close(
            production_summary,
            expected_summary,
            mae_float_fields,
            f"production summarize_mae {window}",
        )

    yearly_csv = load_csv(
        RESULTS_DIR / "yearly_mae.csv",
        (),
        ("mae",),
        ("year", "model", "origin_count"),
    )
    assert_rows_close(
        yearly_csv,
        stored_json["yearly_mae"],
        {"mae"},
        "yearly_mae CSV vs JSON",
    )
    expected_yearly: list[dict] = []
    for year in (2024, 2025):
        year_rows = [
            row for row in fresh_rows if row["origin"].startswith(f"{year}-")
        ]
        expected_origins = (
            month_range("2024-01", "2024-12")
            if year == 2024
            else month_range("2025-01", "2025-09")
        )
        assert {row["origin"] for row in year_rows} == set(expected_origins)
        for model in (0, 1, 2):
            expected_mae = equal_div_origin_mae(year_rows, f"err{model}")
            expected_yearly.append(
                {
                    "year": year,
                    "model": model,
                    "mae": expected_mae,
                    "origin_count": len(expected_origins),
                }
            )
            stored = [
                row
                for row in yearly_csv
                if row["year"] == year and row["model"] == model
            ]
            assert len(stored) == 1
            assert abs(stored[0]["mae"] - expected_mae) <= 1e-12, (
                f"year {year} model {model}: stored MAE mismatch"
            )
    production_yearly = scorecard_module.yearly_mae(fresh_rows)
    assert_rows_close(
        production_yearly,
        expected_yearly,
        {"mae"},
        "production yearly_mae",
    )

    origin_agg_csv = load_csv(
        RESULTS_DIR / "paired_by_origin_month.csv",
        ("window", "key"),
        ("mean_D", "mae1", "mae2"),
        ("n_rows",),
    )
    sector_agg_csv = load_csv(
        RESULTS_DIR / "paired_by_sector.csv",
        ("window", "key"),
        ("mean_D", "mae1", "mae2"),
        ("n_rows",),
    )
    assert_rows_close(
        origin_agg_csv,
        stored_json["paired_by_origin_month"],
        {"mean_D", "mae1", "mae2"},
        "paired_by_origin_month CSV vs JSON",
    )
    assert_rows_close(
        sector_agg_csv,
        stored_json["paired_by_sector"],
        {"mean_D", "mae1", "mae2"},
        "paired_by_sector CSV vs JSON",
    )
    agg_float_fields = {"mean_D", "mae1", "mae2"}
    for window, rows in (
        ("fresh_eval", fresh_rows),
        ("episode_2022_23_eval", episode_rows),
    ):
        by_origin: dict[str, list[dict]] = {}
        for row in rows:
            by_origin.setdefault(row["origin"], []).append(row)
        expected_origin_agg = []
        for origin in sorted(by_origin):
            item = {"window": window, "key": origin}
            item.update(mean_fields(by_origin[origin]))
            expected_origin_agg.append(item)
        by_sector: dict[str, list[dict]] = {}
        for row in rows:
            by_sector.setdefault(row["division"], []).append(row)
        expected_sector_agg = []
        for division in DIVISIONS:
            if division not in by_sector:
                continue
            item = {"window": window, "key": division}
            item.update(mean_fields(by_sector[division]))
            expected_sector_agg.append(item)
        stored_origin_agg = [
            row for row in origin_agg_csv if row["window"] == window
        ]
        stored_sector_agg = [
            row for row in sector_agg_csv if row["window"] == window
        ]
        assert_rows_close(
            stored_origin_agg,
            expected_origin_agg,
            agg_float_fields,
            f"stored paired_by_origin_month {window}",
        )
        assert_rows_close(
            stored_sector_agg,
            expected_sector_agg,
            agg_float_fields,
            f"stored paired_by_sector {window}",
        )
        production_origin_agg = scorecard_module.paired_by_origin_month(
            window, rows
        )
        production_sector_agg = scorecard_module.paired_by_sector(window, rows)
        assert_rows_close(
            production_origin_agg,
            expected_origin_agg,
            agg_float_fields,
            f"production paired_by_origin_month {window}",
        )
        assert_rows_close(
            production_sector_agg,
            expected_sector_agg,
            agg_float_fields,
            f"production paired_by_sector {window}",
        )

    drop_sector_csv = load_csv(
        RESULTS_DIR / "sensitivity_drop_sector.csv",
        ("dropped_sector",),
        ("mae",),
        ("model", "origin_count", "row_count"),
    )
    drop_quarter_csv = load_csv(
        RESULTS_DIR / "sensitivity_drop_quarter.csv",
        ("dropped_quarter",),
        ("mae",),
        ("model", "origin_count", "row_count"),
    )
    assert_rows_close(
        drop_sector_csv,
        stored_json["sensitivity_drop_sector"],
        {"mae"},
        "sensitivity_drop_sector CSV vs JSON",
    )
    assert_rows_close(
        drop_quarter_csv,
        stored_json["sensitivity_drop_quarter"],
        {"mae"},
        "sensitivity_drop_quarter CSV vs JSON",
    )
    assert {
        key for key in stored_json if key.startswith("sensitivity_")
    } == {"sensitivity_drop_sector", "sensitivity_drop_quarter"}, (
        "unexpected sensitivity table present"
    )

    expected_drop_sector: list[dict] = []
    for dropped in DIVISIONS:
        subset = [row for row in fresh_rows if row["division"] != dropped]
        assert len(subset) == 420, (
            f"drop sector {dropped}: row count {len(subset)} != 420"
        )
        origins = {row["origin"] for row in subset}
        assert len(origins) == 21, (
            f"drop sector {dropped}: origin count {len(origins)} != 21"
        )
        for model in (0, 1, 2):
            expected_drop_sector.append(
                {
                    "dropped_sector": dropped,
                    "model": model,
                    "mae": equal_div_origin_mae(subset, f"err{model}"),
                    "origin_count": len(origins),
                    "row_count": len(subset),
                }
            )
    assert_rows_close(
        drop_sector_csv,
        expected_drop_sector,
        {"mae"},
        "stored sensitivity_drop_sector vs independent",
    )
    assert all(
        row["origin_count"] == 21 and row["row_count"] == 420
        for row in drop_sector_csv
    ), "drop-sector sensitivity does not use fresh evaluation rows only"
    production_drop_sector = scorecard_module.sensitivity_drop_sector(fresh_rows)
    assert_rows_close(
        production_drop_sector,
        expected_drop_sector,
        {"mae"},
        "production sensitivity_drop_sector",
    )

    fresh_origins = sorted({row["origin"] for row in fresh_rows})
    assert sorted({quarter_of_origin(origin) for origin in fresh_origins}) == list(
        FRESH_QUARTERS
    ), "fresh origin quarters differ from 2024Q1..2025Q3"
    expected_drop_quarter: list[dict] = []
    for dropped in FRESH_QUARTERS:
        subset = [
            row
            for row in fresh_rows
            if quarter_of_origin(row["origin"]) != dropped
        ]
        assert len(subset) == 378, (
            f"drop quarter {dropped}: row count {len(subset)} != 378"
        )
        origins = {row["origin"] for row in subset}
        assert len(origins) == 18, (
            f"drop quarter {dropped}: origin count {len(origins)} != 18"
        )
        for model in (0, 1, 2):
            expected_drop_quarter.append(
                {
                    "dropped_quarter": dropped,
                    "model": model,
                    "mae": equal_div_origin_mae(subset, f"err{model}"),
                    "origin_count": len(origins),
                    "row_count": len(subset),
                }
            )
    assert_rows_close(
        drop_quarter_csv,
        expected_drop_quarter,
        {"mae"},
        "stored sensitivity_drop_quarter vs independent",
    )
    assert all(
        row["origin_count"] == 18 and row["row_count"] == 378
        for row in drop_quarter_csv
    ), "drop-quarter sensitivity does not use fresh evaluation rows only"
    assert [row["dropped_quarter"] for row in drop_quarter_csv] == [
        quarter
        for quarter in FRESH_QUARTERS
        for _ in (0, 1, 2)
    ]
    production_drop_quarter = scorecard_module.sensitivity_drop_quarter(fresh_rows)
    assert_rows_close(
        production_drop_quarter,
        expected_drop_quarter,
        {"mae"},
        "production sensitivity_drop_quarter",
    )

    named_csv = load_csv(
        RESULTS_DIR / "named_terms.csv",
        (
            "window",
            "pair",
            "origin",
            "supplier_division",
            "customer_division",
        ),
        (
            "weight",
            "supplier_growth",
            "leave_customer_out_mean",
            "network_term_component",
        ),
    )
    assert_rows_close(
        named_csv,
        stored_json["named_terms"],
        {
            "weight",
            "supplier_growth",
            "leave_customer_out_mean",
            "network_term_component",
        },
        "named_terms CSV vs JSON",
    )
    expected_named = independent_named_terms(panel, terms)
    assert len(expected_named) == 90, (
        f"named terms count {len(expected_named)} != 90"
    )
    assert {row["window"] for row in expected_named} == {
        "fresh_eval",
        "episode_2022_23_eval",
    }
    assert {row["pair"] for row in expected_named} == {
        "C17->C18",
        "C24->C25",
    }
    named_float_fields = {
        "weight",
        "supplier_growth",
        "leave_customer_out_mean",
        "network_term_component",
    }
    assert_rows_close(
        named_csv,
        expected_named,
        named_float_fields,
        "stored named_terms vs independent panel computation",
    )
    production_named = scorecard_module.named_terms(panel, terms)
    assert_rows_close(
        production_named,
        expected_named,
        named_float_fields,
        "production named_terms vs independent panel computation",
    )
    assert_rows_close(
        production_named,
        named_csv,
        named_float_fields,
        "production named_terms vs stored CSV",
    )
    for row in expected_named:
        supplier = row["supplier_division"]
        customer = row["customer_division"]
        assert row["pair"] == f"{supplier}->{customer}"
        assert customer != supplier
        assert customer in DIVISIONS and supplier in DIVISIONS
        assert supplier != UTILITY and customer != UTILITY

    assert scorecard_module.SLOPE_ORDER == EXPECTED_SLOPE_ORDER, (
        "SLOPE_ORDER does not match the six frozen regression terms"
    )
    for fit_name, expected_rows in (("initial", 1386), ("fresh", 1890)):
        for model in (0, 1, 2):
            stored_fit = stored_json["fits"][fit_name]["models"][str(model)]
            columns = EXPECTED_SLOPE_ORDER[model]
            assert stored_fit["slope_order"] == list(columns), (
                f"stored {fit_name} model {model} slope_order mismatch"
            )
            assert set(stored_fit["slopes"]) == set(columns), (
                f"stored {fit_name} model {model} slope keys mismatch"
            )
            assert stored_fit["fit_row_count"] == expected_rows
            for name in stored_fit["slope_order"]:
                lowered = name.lower()
                for forbidden in (
                    "c17",
                    "c18",
                    "c24",
                    "c25",
                    "paper",
                    "metal",
                    "component",
                    "named",
                ):
                    assert forbidden not in lowered, (
                        f"named-term slope {name!r} found in model {model}"
                    )
            if model == 2:
                assert stored_fit["rank"] == 6
                assert sum(
                    1 for name in stored_fit["slope_order"] if "network" in name
                ) == 1, "model 2 does not have exactly one network slope"
                assert stored_fit["slope_order"][-1] == "network_term"

    print(
        "ok: independent MAE, paired tables, yearly/episode scores, "
        "drop-sector/drop-quarter sensitivity and named paper/metals terms "
        "match production and stored results"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
