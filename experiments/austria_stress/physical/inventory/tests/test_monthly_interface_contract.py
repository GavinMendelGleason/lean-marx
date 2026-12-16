#!/usr/bin/env python3
"""Behaviour-contract scenarios for the monthly physical inventory interface."""

import hashlib
import json
import shutil
import sys
import tempfile
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
INVENTORY_DIR = HERE.parent
sys.path.insert(0, str(INVENTORY_DIR))

import inventory as inv_mod  # noqa: E402

DATA_DIR = INVENTORY_DIR / "data"
SOURCED_GRADES = ("PL", "PLO", "RCP", "PP_GR", "PP_HS", "PP_PK", "PP_O")
MONTHLY_QUANTITIES = (
    "production",
    "imports",
    "exports",
    "domestic_use",
    "inventory_drawdown",
    "imports_arriving",
    "exports_committed",
    "delivery_commitments",
    "usable_supply",
)


def read_json(path):
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, payload):
    with Path(path).open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")


def flat_index(extract, filters):
    dims = list(extract["id"])
    sizes = list(extract["size"])
    if set(filters) != set(dims):
        raise AssertionError(
            f"filters must name every extract dimension {dims}, got {sorted(filters)}"
        )
    flat = 0
    for dim_name, size in zip(dims, sizes):
        category_index = extract["dimension"][dim_name]["category"]["index"]
        code = filters[dim_name]
        assert code in category_index, (
            f"filter code {code!r} absent from dimension {dim_name!r}"
        )
        flat = flat * size + category_index[code]
    return flat


def resolve_cell(extract, filters):
    values = extract.get("value", {})
    key = str(flat_index(extract, filters))
    assert key in values, f"absent cell for filters {filters!r} at flat index {key}"
    return float(values[key])


def approx_equal(left, right, tolerance=1e-9):
    return abs(left - right) <= tolerance * max(1.0, abs(left), abs(right))


def copy_data_directory(tmp_root):
    copied_data = Path(tmp_root) / "data"
    shutil.copytree(DATA_DIR, copied_data)
    return copied_data


def scenario_derived_monthly_physical_quantities():
    inventory = inv_mod.load_inventory()
    names = inv_mod.scenario_names(inventory)
    assert "baseline" in names, f"scenario_names lacks baseline: {names}"

    selected_by_scenario = {
        name: inv_mod.select_scenario(inventory, name) for name in names
    }

    for name, selected in selected_by_scenario.items():
        system = inv_mod.build_system(inventory, name)
        for grade in SOURCED_GRADES:
            expected_keys = [
                f"monthly.{grade}.{quantity}" for quantity in MONTHLY_QUANTITIES
            ]
            for key in expected_keys:
                assert key in selected, (
                    f"scenario {name}: select_scenario lacks derived key {key}"
                )

            production = selected[f"grades.{grade}.flows.production"]["value"]
            imports = selected[f"grades.{grade}.flows.imports"]["value"]
            exports = selected[f"grades.{grade}.flows.exports"]["value"]
            coverage_days = selected[
                f"parameters.inventory_coverage_days.{grade}"
            ]["value"]
            import_share = selected[
                f"parameters.imports_arriving_share.{grade}"
            ]["value"]
            export_share = selected[
                f"parameters.export_commitment_share.{grade}"
            ]["value"]
            delivery_share = selected[
                f"parameters.delivery_commitments_share.{grade}"
            ]["value"]

            domestic_use = (production + imports - exports) / 12.0
            expected = {
                "production": production / 12.0,
                "imports": imports / 12.0,
                "exports": exports / 12.0,
                "domestic_use": domestic_use,
                "inventory_drawdown": coverage_days * domestic_use / 30.0,
                "imports_arriving": import_share * imports / 12.0,
                "exports_committed": export_share * exports / 12.0,
                "delivery_commitments": delivery_share * domestic_use,
            }
            expected["usable_supply"] = (
                expected["imports_arriving"]
                + expected["inventory_drawdown"]
                - expected["exports_committed"]
                - expected["delivery_commitments"]
            )

            for quantity, expected_value in expected.items():
                key = f"monthly.{grade}.{quantity}"
                entry = selected[key]
                assert entry["unit"] == "t/month", (
                    f"scenario {name}: {key} unit is {entry['unit']!r}, expected 't/month'"
                )
                provenance = entry["provenance"]
                assert provenance.get("type") == "derived", (
                    f"scenario {name}: {key} provenance type is "
                    f"{provenance.get('type')!r}, expected 'derived'"
                )
                derived_from = provenance.get("derived_from")
                assert isinstance(derived_from, list) and derived_from, (
                    f"scenario {name}: {key} derived_from must be a non-empty list, "
                    f"got {derived_from!r}"
                )
                for source_key in derived_from:
                    assert isinstance(source_key, str) and source_key in selected, (
                        f"scenario {name}: {key} derived_from names {source_key!r}, "
                        f"which is not a resolved key"
                    )
                assert approx_equal(entry["value"], expected_value), (
                    f"scenario {name}: {key} value {entry['value']!r} != "
                    f"independent recomputation {expected_value!r}"
                )

            assert approx_equal(
                selected[f"monthly.{grade}.domestic_use"]["value"],
                (production + imports - exports) / 12.0,
            ), f"scenario {name}: {grade} domestic_use != (P + I - E) / 12"
            product_row = system.products.index(grade)
            assert approx_equal(
                selected[f"monthly.{grade}.usable_supply"]["value"],
                float(system.u[product_row]),
            ), (
                f"scenario {name}: monthly.{grade}.usable_supply != build_system.u[{grade}]"
            )

    baseline = selected_by_scenario["baseline"]
    for variant in (
        "inventory_low",
        "inventory_high",
        "imports_low",
        "imports_high",
        "delivery_high",
    ):
        assert variant in selected_by_scenario, f"scenario_names lacks {variant}"

    unchanged_by_variant = {
        "inventory_low": (
            "production",
            "imports",
            "exports",
            "domestic_use",
            "imports_arriving",
            "exports_committed",
            "delivery_commitments",
        ),
        "inventory_high": (
            "production",
            "imports",
            "exports",
            "domestic_use",
            "imports_arriving",
            "exports_committed",
            "delivery_commitments",
        ),
        "imports_low": (
            "production",
            "imports",
            "exports",
            "domestic_use",
            "inventory_drawdown",
            "exports_committed",
            "delivery_commitments",
        ),
        "imports_high": (
            "production",
            "imports",
            "exports",
            "domestic_use",
            "inventory_drawdown",
            "exports_committed",
            "delivery_commitments",
        ),
        "delivery_high": (
            "production",
            "imports",
            "exports",
            "domestic_use",
            "inventory_drawdown",
            "imports_arriving",
            "exports_committed",
        ),
    }
    moved_component = {
        "inventory_low": ("inventory_drawdown", "lower"),
        "inventory_high": ("inventory_drawdown", "higher"),
        "imports_low": ("imports_arriving", "lower"),
        "imports_high": ("imports_arriving", "higher"),
        "delivery_high": ("delivery_commitments", "higher"),
    }
    usable_direction = {
        "inventory_low": "lower",
        "inventory_high": "higher",
        "imports_low": "lower",
        "imports_high": "higher",
        "delivery_high": "lower",
    }

    for grade in SOURCED_GRADES:
        base_values = {
            quantity: baseline[f"monthly.{grade}.{quantity}"]["value"]
            for quantity in MONTHLY_QUANTITIES
        }
        for variant in unchanged_by_variant:
            selected = selected_by_scenario[variant]
            for quantity in unchanged_by_variant[variant]:
                actual = selected[f"monthly.{grade}.{quantity}"]["value"]
                assert approx_equal(actual, base_values[quantity]), (
                    f"{variant}: monthly.{grade}.{quantity} changed from baseline "
                    f"{base_values[quantity]!r} to {actual!r}"
                )

            component, direction = moved_component[variant]
            moved_value = selected[f"monthly.{grade}.{component}"]["value"]
            base_component = base_values[component]
            if direction == "lower":
                assert moved_value < base_component, (
                    f"{variant}: monthly.{grade}.{component} {moved_value!r} "
                    f"not lower than baseline {base_component!r}"
                )
            else:
                assert moved_value > base_component, (
                    f"{variant}: monthly.{grade}.{component} {moved_value!r} "
                    f"not higher than baseline {base_component!r}"
                )

            usable_value = selected[f"monthly.{grade}.usable_supply"]["value"]
            base_usable = base_values["usable_supply"]
            if usable_direction[variant] == "lower":
                assert usable_value < base_usable, (
                    f"{variant}: monthly.{grade}.usable_supply {usable_value!r} "
                    f"not lower than baseline {base_usable!r}"
                )
            else:
                assert usable_value > base_usable, (
                    f"{variant}: monthly.{grade}.usable_supply {usable_value!r} "
                    f"not higher than baseline {base_usable!r}"
                )


def scenario_loaded_manifest_context_is_honored():
    sentinel_citation = "Sentinel citation for the copied manifest context"
    sentinel_url = "https://sentinel.invalid/for_pp_context_probe"
    sentinel_fetch_date = "1999-01-02"

    default_manifest = read_json(DATA_DIR / "manifest.json")
    default_for_pp = next(
        entry for entry in default_manifest["extracts"] if entry["id"] == "for_pp"
    )
    assert sentinel_citation != default_for_pp["citation"]
    assert sentinel_url != default_for_pp["url"]
    assert sentinel_fetch_date != default_for_pp["fetch_date"]

    with tempfile.TemporaryDirectory() as tmp:
        copied_data = copy_data_directory(tmp)
        manifest_path = copied_data / "manifest.json"
        copied_manifest = read_json(manifest_path)
        for_pp_entry = next(
            entry
            for entry in copied_manifest["extracts"]
            if entry["id"] == "for_pp"
        )

        extract_path = Path(tmp) / for_pp_entry["path"]
        extract = read_json(extract_path)
        modified_bytes = (json.dumps(extract, indent=2) + "\n").encode("utf-8")
        extract_path.write_bytes(modified_bytes)
        sentinel_sha256 = hashlib.sha256(modified_bytes).hexdigest()
        assert sentinel_sha256 != default_for_pp["sha256"]

        for_pp_entry["citation"] = sentinel_citation
        for_pp_entry["url"] = sentinel_url
        for_pp_entry["fetch_date"] = sentinel_fetch_date
        for_pp_entry["sha256"] = sentinel_sha256
        write_json(manifest_path, copied_manifest)

        inventory = inv_mod.load_inventory(copied_data / "inventory.json")
        selected = inv_mod.select_scenario(inventory, "baseline")
        provenance = selected["grades.PL.flows.production"]["provenance"]

        assert provenance["citation"] == sentinel_citation, (
            "select_scenario provenance citation "
            f"{provenance['citation']!r} != copied manifest sentinel "
            f"{sentinel_citation!r}"
        )
        assert provenance["url"] == sentinel_url, (
            "select_scenario provenance url "
            f"{provenance['url']!r} != copied manifest sentinel {sentinel_url!r}"
        )
        assert provenance["fetch_date"] == sentinel_fetch_date, (
            "select_scenario provenance fetch_date "
            f"{provenance['fetch_date']!r} != copied manifest sentinel "
            f"{sentinel_fetch_date!r}"
        )
        assert provenance["sha256"] == sentinel_sha256, (
            "select_scenario provenance sha256 "
            f"{provenance['sha256']!r} != copied manifest sentinel "
            f"{sentinel_sha256!r}"
        )

        system = inv_mod.build_system(inventory, "baseline")
        assert system.scenario == "baseline", (
            f"build_system returned scenario {system.scenario!r}"
        )


def scenario_grade_balance_row_is_nonnegativity_check():
    with tempfile.TemporaryDirectory() as tmp:
        copied_data = copy_data_directory(tmp)
        manifest_path = copied_data / "manifest.json"
        copied_manifest = read_json(manifest_path)
        for_pp_entry = next(
            entry
            for entry in copied_manifest["extracts"]
            if entry["id"] == "for_pp"
        )
        extract_path = Path(tmp) / for_pp_entry["path"]
        extract = read_json(extract_path)
        copied_inventory = read_json(copied_data / "inventory.json")
        pl_grade = next(
            grade for grade in copied_inventory["grades"] if grade["id"] == "PL"
        )

        def annual_flow(flow_name, source_extract):
            source = pl_grade["flows"][flow_name]["source"]
            raw = resolve_cell(source_extract, source["filters"])
            return raw * float(source["scale"]) / float(source["month_divisor"])

        production = annual_flow("production", extract)
        imports = annual_flow("imports", extract)
        exports_source = pl_grade["flows"]["exports"]["source"]
        new_exports_annual = production + imports + max(
            1.0, abs(production) + abs(imports)
        )
        new_exports_raw = (
            new_exports_annual
            * float(exports_source["month_divisor"])
            / float(exports_source["scale"])
        )
        export_flat = flat_index(extract, exports_source["filters"])
        extract.setdefault("value", {})[str(export_flat)] = new_exports_raw

        modified_bytes = (json.dumps(extract, indent=2) + "\n").encode("utf-8")
        extract_path.write_bytes(modified_bytes)
        for_pp_entry["sha256"] = hashlib.sha256(modified_bytes).hexdigest()
        write_json(manifest_path, copied_manifest)

        modified_extract = read_json(extract_path)
        domestic_annual = (
            annual_flow("production", modified_extract)
            + annual_flow("imports", modified_extract)
            - annual_flow("exports", modified_extract)
        )
        assert domestic_annual < 0, (
            f"fixture setup did not make PL domestic use negative: {domestic_annual!r}"
        )

        inventory = inv_mod.load_inventory(copied_data / "inventory.json")
        rows = inv_mod.check_balances(inventory, "baseline")

        nonnegative_id = "grade_domestic_nonnegative.PL"
        row = next((item for item in rows if item["id"] == nonnegative_id), None)
        if row is None:
            row = next(
                (item for item in rows if item["id"] == "grade_balance.PL"), None
            )
        assert row is not None, "check_balances did not report any PL grade row"

        assert row["rhs"] == 0, (
            f"PL grade row {row['id']} must express nonnegativity against zero, "
            f"got lhs={row['lhs']!r} rhs={row['rhs']!r}"
        )
        assert row["id"] == nonnegative_id, (
            f"PL grade row id is {row['id']!r}, expected {nonnegative_id!r}"
        )
        assert approx_equal(row["lhs"], domestic_annual), (
            f"{nonnegative_id} lhs {row['lhs']!r} != independently computed "
            f"P + I - E {domestic_annual!r}"
        )
        assert row["passed"] is False, (
            f"{nonnegative_id} must fail for negative domestic use, got passed="
            f"{row['passed']!r}"
        )

        self_cancelling = [
            item for item in rows if item["id"] == "grade_balance.PL"
        ]
        assert not self_cancelling, (
            "check_balances still reports a PL grade_balance equality row: "
            f"{self_cancelling!r}"
        )


SCENARIOS = (
    (
        "Scenario 1 - Derived monthly physical quantities per sourced grade",
        scenario_derived_monthly_physical_quantities,
    ),
    (
        "Scenario 2 - Loaded manifest context is honored",
        scenario_loaded_manifest_context_is_honored,
    ),
    (
        "Scenario 3 - Grade balance report row is a nonnegativity check, not a self-cancelling equality",
        scenario_grade_balance_row_is_nonnegativity_check,
    ),
)


def main():
    failures = []
    for label, scenario in SCENARIOS:
        try:
            scenario()
        except AssertionError as exc:
            failures.append(label)
            print(f"FAIL {label}: {exc}")
            traceback.print_exc()
        else:
            print(f"PASS {label}")
    assert not failures, (
        f"{len(failures)} contract scenario(s) failed: {failures}"
    )
    print("all contract scenarios passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
