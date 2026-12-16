#!/usr/bin/env python3
"""Contract test: no predictor at origin t uses data after t; targets end by 2025-12."""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import math
import socket
import urllib.request
from collections.abc import Mapping
from pathlib import Path

PANEL_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[5]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(PANEL_DIR) not in sys.path:
    sys.path.insert(0, str(PANEL_DIR))

import panel as panel_module

EXPECTED_PREDICTORS = {
    "own_growth",
    "leave_customer_out_mean",
    "utility_growth",
    "utility_interaction",
    "pooled_supplier_term",
    "network_term",
}


def install_network_guards():
    original_socket = socket.socket
    original_create_connection = socket.create_connection
    original_urlopen = urllib.request.urlopen
    tripped = []

    def blocked(*args, **kwargs):
        tripped.append((args, kwargs))
        raise AssertionError("network call attempted during temporal alignment test")

    socket.socket = blocked
    socket.create_connection = blocked
    urllib.request.urlopen = blocked
    return (original_socket, original_create_connection, original_urlopen), tripped


def restore_network_guards(originals):
    original_socket, original_create_connection, original_urlopen = originals
    socket.socket = original_socket
    socket.create_connection = original_create_connection
    urllib.request.urlopen = original_urlopen


def month_range(start: str, end: str) -> list[str]:
    assert start <= end, f"month range start {start!r} after end {end!r}"
    months = []
    current = start
    while current <= end:
        months.append(current)
        current = panel_module.month_shift(current, 1)
    assert months and months[-1] == end, (
        f"month_range({start!r}, {end!r}) ended at {months[-1] if months else None!r}"
    )
    return months


def main() -> int:
    originals, tripped = install_network_guards()
    try:
        panel = panel_module.load_panel()
        terms = panel_module.load_supplier_terms()

        divisions = list(panel_module.MANUFACTURING_DIVISIONS)
        assert len(divisions) == 21, (
            f"expected 21 manufacturing divisions, got {len(divisions)}"
        )
        assert panel.periods == tuple(
            panel_module.month_shift("2016-01", step) for step in range(120)
        ), "panel periods do not cover 2016-01..2025-12 exactly"
        assert len(panel.periods) == 120
        assert panel.periods[0] == "2016-01" and panel.periods[-1] == "2025-12"

        valid_origins = month_range("2016-04", "2025-09")
        assert valid_origins[0] == "2016-04", (
            f"first valid origin is {valid_origins[0]!r}"
        )
        assert valid_origins[-1] == "2025-09", (
            f"last valid origin is {valid_origins[-1]!r}"
        )
        for origin in valid_origins:
            assert panel_module.month_shift(origin, -3) >= "2016-01", (
                f"origin {origin!r} has t-3 before 2016-01"
            )
            assert panel_module.month_shift(origin, 3) <= "2025-12", (
                f"origin {origin!r} has t+3 after 2025-12"
            )
        assert panel_module.month_shift("2016-03", -3) == "2015-12"
        assert panel_module.month_shift("2025-10", 3) == "2026-01"
        assert "2016-03" not in valid_origins
        assert "2025-10" not in valid_origins

        slices = {}
        for origin in valid_origins:
            perturbed_values = {}
            for division_name, series in panel.values.items():
                perturbed_series = {}
                for period, value in series.items():
                    if period > origin:
                        perturbed_series[period] = value * 1.5
                    else:
                        perturbed_series[period] = value
                perturbed_values[division_name] = perturbed_series
            perturbed_panel = panel_module.MonthlyPanel(
                values=perturbed_values, periods=panel.periods
            )

            for division in divisions:
                sl = panel_module.origin_slice(
                    panel, origin, division, terms=terms
                )
                slices[(origin, division)] = sl
                assert sl.origin == origin, (
                    f"origin_slice returned origin {sl.origin!r} for {origin!r}"
                )
                assert sl.division == division, (
                    f"origin_slice returned division {sl.division!r} for {division!r}"
                )
                expected_prior = panel_module.month_shift(origin, -3)
                assert sl.predictor_months == (expected_prior, origin), (
                    f"{division}@{origin}: predictor_months "
                    f"{sl.predictor_months!r} != {(expected_prior, origin)!r}"
                )
                for predictor_month in sl.predictor_months:
                    assert predictor_month <= origin, (
                        f"{division}@{origin}: predictor month "
                        f"{predictor_month!r} after origin"
                    )
                assert isinstance(sl.predictors, Mapping), (
                    f"{division}@{origin}: predictors is not a Mapping"
                )
                assert set(sl.predictors.keys()) == EXPECTED_PREDICTORS, (
                    f"{division}@{origin}: predictor keys "
                    f"{sorted(sl.predictors.keys())!r} != "
                    f"{sorted(EXPECTED_PREDICTORS)!r}"
                )
                assert len(sl.predictors) == 6
                for key in sorted(EXPECTED_PREDICTORS):
                    value = sl.predictors[key]
                    assert (
                        isinstance(value, (int, float))
                        and not isinstance(value, bool)
                        and math.isfinite(float(value))
                    ), f"{division}@{origin}: predictor {key} not finite: {value!r}"
                expected_target = panel_module.month_shift(origin, 3)
                assert sl.target_month == expected_target, (
                    f"{division}@{origin}: target_month {sl.target_month!r} != "
                    f"{expected_target!r}"
                )
                assert sl.target_month <= "2025-12", (
                    f"{division}@{origin}: target month {sl.target_month!r} "
                    f"after 2025-12"
                )
                assert sl.target_month in panel.periods, (
                    f"{division}@{origin}: target month {sl.target_month!r} "
                    f"not in panel periods"
                )
                assert (
                    isinstance(sl.target_value, (int, float))
                    and not isinstance(sl.target_value, bool)
                    and math.isfinite(float(sl.target_value))
                ), f"{division}@{origin}: target_value not finite: {sl.target_value!r}"

                perturbed = panel_module.origin_slice(
                    perturbed_panel, origin, division, terms=terms
                )
                assert perturbed.predictor_months == sl.predictor_months, (
                    f"{division}@{origin}: perturbed predictor_months "
                    f"{perturbed.predictor_months!r} != {sl.predictor_months!r}"
                )
                for key in sorted(EXPECTED_PREDICTORS):
                    assert perturbed.predictors[key] == sl.predictors[key], (
                        f"{division}@{origin}: predictor {key} changed under "
                        f"post-origin perturbation: perturbed="
                        f"{perturbed.predictors[key]!r} original="
                        f"{sl.predictors[key]!r}"
                    )
                assert (
                    perturbed.target_month
                    == sl.target_month
                    == panel_module.month_shift(origin, 3)
                ), (
                    f"{division}@{origin}: perturbed target_month "
                    f"{perturbed.target_month!r} != {sl.target_month!r}"
                )
                assert perturbed.target_value != sl.target_value, (
                    f"{division}@{origin}: perturbation did not change target_value "
                    f"({perturbed.target_value!r})"
                )
                delta = perturbed.target_value - sl.target_value
                expected_delta = 100.0 * math.log(1.5)
                assert abs(delta - expected_delta) <= 1e-9, (
                    f"{division}@{origin}: target change {delta!r} != "
                    f"100*ln(1.5)={expected_delta!r}"
                )

        assert panel_module.month_shift("2025-09", 3) == "2025-12"
        assert panel_module.month_shift("2025-09", 1) == "2025-10"
        assert panel_module.month_shift("2016-01", -3) == "2015-10"

        for origin in ("2025-10", "2025-11", "2025-12"):
            for division in divisions:
                raised = False
                error_message = ""
                try:
                    panel_module.origin_slice(panel, origin, division, terms=terms)
                except ValueError as exc:
                    raised = True
                    error_message = str(exc)
                assert raised, (
                    f"{division}@{origin}: origin_slice did not raise ValueError "
                    f"for missing target month "
                    f"{panel_module.month_shift(origin, 3)!r}"
                )
                assert error_message, (
                    f"{division}@{origin}: empty ValueError message for missing target"
                )

        fit_2021 = month_range("2016-04", "2021-09")
        assert set(fit_2021).issubset(set(valid_origins)), (
            "fit-through-2021 origins are not a subset of valid origins"
        )
        for origin in fit_2021:
            for division in divisions:
                sl = slices[(origin, division)]
                assert sl.target_month <= "2021-12", (
                    f"{division}@{origin}: fit-through-2021 target "
                    f"{sl.target_month!r} exceeds 2021-12"
                )
        for division in divisions:
            assert slices[("2021-09", division)].target_month == "2021-12", (
                f"{division}@2021-09: target is not exactly 2021-12"
            )

        fit_2023 = month_range("2016-04", "2023-09")
        assert set(fit_2023).issubset(set(valid_origins)), (
            "fit-through-2023 origins are not a subset of valid origins"
        )
        for origin in fit_2023:
            for division in divisions:
                sl = slices[(origin, division)]
                assert sl.target_month <= "2023-12", (
                    f"{division}@{origin}: fit-through-2023 target "
                    f"{sl.target_month!r} exceeds 2023-12"
                )
        for division in divisions:
            assert slices[("2023-09", division)].target_month == "2023-12", (
                f"{division}@2023-09: target is not exactly 2023-12"
            )

        fresh_eval = month_range("2024-01", "2025-09")
        assert len(fresh_eval) == 21, (
            f"fresh evaluation origins count {len(fresh_eval)} != 21"
        )
        assert set(fresh_eval).issubset(set(valid_origins)), (
            "fresh evaluation origins are not a subset of valid origins"
        )
        for origin in fresh_eval:
            expected_target = panel_module.month_shift(origin, 3)
            for division in divisions:
                sl = slices[(origin, division)]
                assert sl.target_month == expected_target, (
                    f"{division}@{origin}: evaluation target {sl.target_month!r} != "
                    f"{expected_target!r}"
                )
                assert sl.target_month >= "2024-04", (
                    f"{division}@{origin}: evaluation target {sl.target_month!r} "
                    f"before 2024-04"
                )
                assert sl.target_month <= "2025-12", (
                    f"{division}@{origin}: evaluation target {sl.target_month!r} "
                    f"after 2025-12"
                )
        for division in divisions:
            assert slices[("2025-09", division)].target_month == "2025-12", (
                f"{division}@2025-09: target is not exactly 2025-12"
            )
        for origin in valid_origins:
            for division in divisions:
                assert slices[(origin, division)].target_month <= "2025-12", (
                    f"{division}@{origin}: target exceeds 2025-12"
                )
    finally:
        restore_network_guards(originals)

    assert not tripped, f"network guard tripped: {tripped!r}"
    assert "acquire" not in sys.modules, "acquire module was imported during test"
    for forbidden in ("sklearn", "statsmodels", "torch", "openai", "anthropic"):
        assert forbidden not in sys.modules, (
            f"forbidden regression/LLM library {forbidden!r} was imported"
        )
    print(
        f"ok: all 21 divisions across {len(valid_origins)} origins have "
        f"predictors using only <= origin and targets at t+3 ending by 2025-12"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
