#!/usr/bin/env python3
"""Standalone checks regenerating capacity artifacts from the stored inventory."""

from __future__ import annotations

import csv
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CAPACITY_DIR = HERE.parent
RESULTS_DIR = CAPACITY_DIR / "results"
INVENTORY_DIR = CAPACITY_DIR.parent / "inventory"
sys.path.insert(0, str(CAPACITY_DIR))
sys.path.insert(0, str(INVENTORY_DIR))

import capacity as cap  # noqa: E402
import inventory as inv_mod  # noqa: E402


def close(left: float, right: float, tolerance: float = 1e-8) -> bool:
    return abs(float(left) - float(right)) <= tolerance * max(
        1.0, abs(float(left)), abs(float(right))
    )


def compare_json(actual, expected, path="$"):
    if isinstance(expected, dict):
        assert isinstance(actual, dict), f"{path}: expected object"
        assert list(actual.keys()) == list(expected.keys()), (
            f"{path}: key order or set differs: {list(actual)} vs {list(expected)}"
        )
        for key in expected:
            compare_json(actual[key], expected[key], f"{path}.{key}")
        return
    if isinstance(expected, list):
        assert isinstance(actual, list), f"{path}: expected list"
        assert len(actual) == len(expected), f"{path}: length differs"
        for index, (left, right) in enumerate(zip(actual, expected)):
            compare_json(left, right, f"{path}[{index}]")
        return
    if isinstance(expected, bool) or expected is None or isinstance(expected, str):
        assert actual == expected, f"{path}: {actual!r} != {expected!r}"
        return
    if isinstance(expected, (int, float)):
        assert isinstance(actual, (int, float)) and not isinstance(actual, bool)
        assert close(actual, expected), f"{path}: {actual!r} != {expected!r}"
        return
    assert actual == expected, f"{path}: {actual!r} != {expected!r}"


def load_json(path):
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def read_csv(path):
    with Path(path).open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def check_outputs_match_stored(report, output_dir):
    stored = load_json(RESULTS_DIR / cap.REPORT_FILENAME)
    compare_json(json.loads(json.dumps(report)), stored)

    generated = load_json(Path(output_dir) / cap.REPORT_FILENAME)
    compare_json(generated, stored)

    for filename in ("capacity_report.json",):
        stored_text = (RESULTS_DIR / filename).read_text(encoding="utf-8")
        generated_text = (Path(output_dir) / filename).read_text(encoding="utf-8")
        assert stored_text == generated_text, f"{filename} is not byte-deterministic"

    stored_curves = read_csv(RESULTS_DIR / cap.FULFILMENT_FILENAME)
    generated_curves = read_csv(Path(output_dir) / cap.FULFILMENT_FILENAME)
    assert list(stored_curves[0].keys()) == [
        "family",
        "cut_fraction",
        "scenario",
        "lambda",
    ]
    assert len(stored_curves) == len(generated_curves) == len(stored["cut_curves"])
    for left, right in zip(stored_curves, generated_curves):
        for key in ("family", "scenario"):
            assert left[key] == right[key], (left, right)
        if left["cut_fraction"] == "":
            assert right["cut_fraction"] == ""
        else:
            assert close(float(left["cut_fraction"]), float(right["cut_fraction"]), 0.0)
        assert close(float(left["lambda"]), float(right["lambda"]))

    stored_shadow = read_csv(RESULTS_DIR / cap.SHADOW_FILENAME)
    generated_shadow = read_csv(Path(output_dir) / cap.SHADOW_FILENAME)
    assert list(stored_shadow[0].keys()) == [
        "scenario",
        "resource",
        "lambda",
        "dual",
        "fd_plus",
        "fd_minus",
        "kink",
        "matches_bracket",
    ]
    assert len(stored_shadow) == len(generated_shadow) == len(
        stored["shadow_prices"]
    )
    for left, right in zip(stored_shadow, generated_shadow):
        for key in ("scenario", "resource", "kink", "matches_bracket"):
            assert left[key] == right[key], (left, right)
        for key in ("lambda", "dual", "fd_plus", "fd_minus"):
            assert left[key] != "" and right[key] != ""
            assert close(float(left[key]), float(right[key]))


def check_scenario_definitions(inventory, report):
    systems = cap.build_scenarios(inventory)
    registered = inv_mod.scenario_names(inventory)
    expected_names = list(registered) + ["paper_cut_5", "paper_cut_10", "paper_cut_20"]
    assert list(systems.keys()) == expected_names, list(systems.keys())

    baseline = systems["baseline"]
    fresh_baseline = inv_mod.build_system(inventory, "baseline")
    assert np.allclose(baseline.u, fresh_baseline.u)
    assert np.allclose(baseline.M, fresh_baseline.M)
    assert np.allclose(baseline.R, fresh_baseline.R)
    assert np.allclose(baseline.b, fresh_baseline.b)
    assert np.allclose(baseline.f, fresh_baseline.f)

    selected = inv_mod.select_scenario(inventory, "baseline")
    product_index = {name: index for index, name in enumerate(baseline.products)}
    for grade in ("PL", "PLO", "RCP", "printed_products"):
        index = product_index[grade]
        for cut in cap.CUT_FRACTIONS:
            name = f"paper_cut_{int(round(cut * 100))}"
            assert close(systems[name].u[index], baseline.u[index], 0.0)
    for cut in cap.CUT_FRACTIONS:
        name = f"paper_cut_{int(round(cut * 100))}"
        system = systems[name]
        assert np.allclose(system.M, baseline.M)
        assert np.allclose(system.R, baseline.R)
        assert np.allclose(system.b, baseline.b)
        assert np.allclose(system.f, baseline.f)
        for grade in cap.PAPER_GRADES:
            index = product_index[grade]
            gross = (
                selected[f"monthly.{grade}.imports_arriving"]["value"]
                + selected[f"monthly.{grade}.inventory_drawdown"]["value"]
            )
            commitments = (
                selected[f"monthly.{grade}.exports_committed"]["value"]
                + selected[f"monthly.{grade}.delivery_commitments"]["value"]
            )
            expected = (1.0 - cut) * gross - commitments
            assert close(system.u[index], expected, 1e-10), (
                name,
                grade,
                system.u[index],
                expected,
            )
            assert close(
                baseline.u[index],
                gross - commitments,
                1e-10,
            )

    for grade in cap.PAPER_GRADES:
        index = product_index[grade]
        selected_gross = selected[f"monthly.{grade}.imports_arriving"]["value"]
        selected_gross += selected[f"monthly.{grade}.inventory_drawdown"]["value"]
        assert selected_gross > 0.0, grade
        values = [systems[f"paper_cut_{int(round(c * 100))}"].u[index]
                  for c in cap.CUT_FRACTIONS]
        assert values[0] > values[1] > values[2], (grade, values)

    for cut in cap.CUT_FRACTIONS:
        energy_name = f"energy_cut_{int(round(cut * 100))}"
        energy_system = systems[energy_name]
        assert close(
            energy_system.b[0],
            baseline.b[0] * (1.0 - cut),
            1e-9,
        ), (energy_name, energy_system.b[0], baseline.b[0])


def check_cut_curves(report):
    scenario_results = report["scenarios"]
    curves = report["cut_curves"]
    families = {}
    for row in curves:
        families.setdefault(row["family"], []).append(row)
    assert len(families["energy"]) == 3
    assert len(families["paper"]) == 3
    assert len(families["variant"]) == len(report["scenarios"]) - 6
    for family in ("energy", "paper"):
        rows = sorted(families[family], key=lambda item: item["cut_fraction"])
        assert [row["cut_fraction"] for row in rows] == [0.05, 0.1, 0.2]
        lambdas = [row["lambda"] for row in rows]
        assert lambdas[0] >= lambdas[1] - 1e-9, (family, lambdas)
        assert lambdas[1] >= lambdas[2] - 1e-9, (family, lambdas)
    baseline_lambda = scenario_results["baseline"]["lambda"]
    for row in families["paper"]:
        assert row["lambda"] <= baseline_lambda + 1e-9, row
    for row in families["variant"]:
        assert row["cut_fraction"] is None, row
        assert row["scenario"] in scenario_results, row
    cut_scenarios = {
        row["scenario"] for family in ("energy", "paper") for row in families[family]
    }
    variant_scenarios = {row["scenario"] for row in families["variant"]}
    assert cut_scenarios.isdisjoint(variant_scenarios)
    assert cut_scenarios | variant_scenarios == set(scenario_results.keys())


def check_shadow_table(inventory, report):
    systems = cap.build_scenarios(inventory)
    rows = report["shadow_prices"]
    expected_pairs = [
        (scenario, resource)
        for scenario, system in systems.items()
        for resource in system.resources
    ]
    actual_pairs = [(row["scenario"], row["resource"]) for row in rows]
    assert actual_pairs == expected_pairs, "shadow table scenario/resource coverage"
    for row in rows:
        assert row["fd_plus"] is not None and math.isfinite(row["fd_plus"])
        assert row["fd_minus"] is not None and math.isfinite(row["fd_minus"])
        assert isinstance(row["kink"], bool)
        assert row["matches_bracket"] is True, row
        if not row["kink"]:
            scale = max(1.0, abs(row["fd_plus"]), abs(row["fd_minus"]))
            assert abs(row["dual"] - row["fd_plus"]) <= 1e-4 * scale, row
            assert abs(row["dual"] - row["fd_minus"]) <= 1e-4 * scale, row


def check_relaxations(report):
    for name, relaxation in report["relaxations"].items():
        lambd = report["scenarios"][name]["lambda"]
        if lambd >= 1.0 - 1e-9:
            assert relaxation["already_full"] is True, (name, relaxation)
            assert relaxation["smallest"] is None, (name, relaxation)
            assert relaxation["relaxation_rows"] == [], (name, relaxation)
        else:
            assert relaxation["already_full"] is False, (name, relaxation)
            assert relaxation["smallest"] is not None, (name, relaxation)
            names = [row["name"] for row in relaxation["relaxation_rows"]]
            assert set(names[:9]) == {"energy_tj"} | {
                f"capacity:{activity}"
                for activity in (
                    "pulp_wood",
                    "pulp_other",
                    "recover_paper",
                    "paper_graphic",
                    "paper_household",
                    "paper_packaging",
                    "paper_other",
                    "printing",
                )
            }, names
            assert len(names) == 17, names


def check_robust_choke_points(report):
    table = report["robust_choke_points"]
    systems = cap.build_scenarios(inv_mod.load_inventory())
    expected_resources = list(next(iter(systems.values())).resources)
    assert list(table.keys()) == expected_resources
    variant_names = set(systems.keys())
    for resource, entry in table.items():
        assert isinstance(entry["robust"], bool)
        assert set(entry["variants"].keys()) == variant_names
        reductions = [
            variant["reduction"] for variant in entry["variants"].values()
        ]
        expected = all(value > 1e-9 for value in reductions)
        assert entry["robust"] == expected, (resource, reductions)


def check_metadata(report):
    metadata = report["metadata"]
    assert metadata["scope"] == "scenario-only"
    assert "scenario" in metadata["scope_note"].lower()
    assert "not" in metadata["scope_note"].lower()
    assert metadata["solver"] == {"method": "highs"}
    assert metadata["cut_fractions"] == [0.05, 0.1, 0.2]
    assert metadata["paper_grades"] == list(cap.PAPER_GRADES)
    assert metadata["inventory"]["scenarios"] == inv_mod.scenario_names(
        inv_mod.load_inventory()
    )
    assert len(metadata["inventory"]["sha256"]) == 64


def check_report_artifacts():
    inventory = inv_mod.load_inventory()
    before = {
        name: np.array(inv_mod.build_system(inventory, name).u, copy=True)
        for name in inv_mod.scenario_names(inventory)
    }
    report = cap.run_report(inventory)
    after = {
        name: np.array(inv_mod.build_system(inventory, name).u, copy=True)
        for name in inv_mod.scenario_names(inventory)
    }
    for name in before:
        assert np.array_equal(before[name], after[name]), name

    check_metadata(report)
    check_scenario_definitions(inventory, report)
    check_cut_curves(report)
    check_shadow_table(inventory, report)
    check_relaxations(report)
    check_robust_choke_points(report)

    with tempfile.TemporaryDirectory() as tmp:
        output_dir = Path(tmp)
        status = cap.main(["--output-dir", str(output_dir)])
        assert status == 0
        for filename in (
            cap.REPORT_FILENAME,
            cap.FULFILMENT_FILENAME,
            cap.SHADOW_FILENAME,
        ):
            assert (output_dir / filename).exists(), filename
            assert (RESULTS_DIR / filename).exists(), filename
        check_outputs_match_stored(report, output_dir)


def main():
    check_report_artifacts()
    print("capacity report checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
