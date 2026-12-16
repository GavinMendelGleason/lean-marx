#!/usr/bin/env python3
"""Standalone offline material and energy balance checks for the inventory."""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
INVENTORY_DIR = HERE.parent
sys.path.insert(0, str(INVENTORY_DIR))

import inventory as inv_mod  # noqa: E402

DATA_DIR = INVENTORY_DIR / "data"
SOURCED_GRADES = ("PL", "PLO", "RCP", "PP_GR", "PP_HS", "PP_PK", "PP_O")
PAPER_GRADES = ("PP_GR", "PP_HS", "PP_PK", "PP_O")
ACTIVITIES = (
    "pulp_wood",
    "pulp_other",
    "recover_paper",
    "paper_graphic",
    "paper_household",
    "paper_packaging",
    "paper_other",
    "printing",
)
PRIMARY_ACTIVITIES = ("pulp_wood", "pulp_other", "recover_paper")
CONVERTING_ACTIVITIES = (
    "paper_graphic",
    "paper_household",
    "paper_packaging",
    "paper_other",
)
ACTIVITY_OUTPUT = {
    "pulp_wood": "PL",
    "pulp_other": "PLO",
    "recover_paper": "RCP",
    "paper_graphic": "PP_GR",
    "paper_household": "PP_HS",
    "paper_packaging": "PP_PK",
    "paper_other": "PP_O",
    "printing": "printed_products",
}
FIBRES = ("PL", "PLO", "RCP")


def read_json(path):
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def resolve_cell(extract, filters):
    dims = list(extract["id"])
    sizes = list(extract["size"])
    flat = 0
    for dim_name, size in zip(dims, sizes):
        index_map = extract["dimension"][dim_name]["category"]["index"]
        flat = flat * size + index_map[filters[dim_name]]
    values = extract.get("value", {})
    key = str(flat)
    assert key in values, f"absent cell {filters!r}"
    return float(values[key])


def for_pp_flow(extract, prod_wd, stk_flow):
    return resolve_cell(
        extract,
        {
            "freq": "A",
            "unit": "THS_T",
            "prod_wd": prod_wd,
            "stk_flow": stk_flow,
            "geo": "AT",
            "time": "2025",
        },
    ) * 1000.0


def check_sourced_balances():
    manifest = read_json(DATA_DIR / "manifest.json")
    entries = {entry["id"]: entry for entry in manifest["extracts"]}
    for_pp = read_json(INVENTORY_DIR / entries["for_pp"]["path"])
    nrg = read_json(INVENTORY_DIR / entries["nrg_bal_c"]["path"])

    for grade in SOURCED_GRADES:
        production = for_pp_flow(for_pp, grade, "PRD")
        imports = for_pp_flow(for_pp, grade, "IMP")
        exports = for_pp_flow(for_pp, grade, "EXP")
        domestic = production + imports - exports
        assert domestic >= 0.0, f"negative domestic use for {grade}"

    for stk_flow in ("PRD", "IMP", "EXP"):
        parts = sum(for_pp_flow(for_pp, grade, stk_flow) for grade in PAPER_GRADES)
        parent = for_pp_flow(for_pp, "PP", stk_flow)
        tolerance = 1e-6 * max(1.0, abs(parent))
        assert abs(parts - parent) <= tolerance, (
            f"paper partition mismatch for {stk_flow}: {parts} vs {parent}"
        )

    total = resolve_cell(
        nrg,
        {
            "freq": "A",
            "nrg_bal": "FC_IND_PPP_E",
            "siec": "TOTAL",
            "unit": "TJ",
            "geo": "AT",
            "time": "2025",
        },
    )
    siec_index = nrg["dimension"]["siec"]["category"]["index"]
    codes_by_index = {
        index: code for code, index in siec_index.items()
    }
    aggregates = {
        "TOTAL",
        "C0000X0350-0370",
        "P1000",
        "O4000XBIO",
        "RA000",
        "W6100_6220",
        "BIOE",
        "FE",
    }
    leaf_sum = 0.0
    for index, code in sorted(codes_by_index.items()):
        if code in aggregates:
            continue
        leaf_sum += float(nrg.get("value", {}).get(str(index), 0.0))
    assert abs(leaf_sum - total) <= 0.01, (
        f"energy leaf sum {leaf_sum} differs from TOTAL {total}"
    )


def activity_outputs_month(inventory, selected):
    outputs = {}
    printing_output = selected["parameters.printing_baseline_output"]["value"]
    for aid in ACTIVITIES:
        product = ACTIVITY_OUTPUT[aid]
        if product == "printed_products":
            outputs[aid] = printing_output
        else:
            outputs[aid] = selected[f"grades.{product}.flows.production"]["value"] / 12.0
    return outputs


def monthly_residual(product, selected, system, outputs):
    product_index = list(system.products).index(product)
    if product == "printed_products":
        production_month = selected["parameters.printing_baseline_output"]["value"]
        return production_month - float(system.f[product_index])
    production = selected[f"grades.{product}.flows.production"]["value"]
    imports = selected[f"grades.{product}.flows.imports"]["value"]
    exports = selected[f"grades.{product}.flows.exports"]["value"]
    domestic_month = (production + imports - exports) / 12.0
    production_month = production / 12.0
    imports_arriving = (
        selected[f"parameters.imports_arriving_share.{product}"]["value"]
        * imports
        / 12.0
    )
    inventory_drawdown = (
        selected[f"parameters.inventory_coverage_days.{product}"]["value"]
        * domestic_month
        / 30.0
    )
    exports_month = (
        selected[f"parameters.export_commitment_share.{product}"]["value"]
        * exports
        / 12.0
    )
    delivery_commitments = (
        selected[f"parameters.delivery_commitments_share.{product}"]["value"]
        * domestic_month
    )
    intermediate = 0.0
    for aid in ACTIVITIES:
        col = list(system.activities).index(aid)
        coefficient = min(float(system.M[product_index, col]), 0.0)
        intermediate += -coefficient * outputs[aid]
    lhs = production_month + imports_arriving + inventory_drawdown
    rhs = (
        exports_month
        + delivery_commitments
        + intermediate
        + float(system.f[product_index])
    )
    return lhs - rhs


def verify_derived_monthly(name, selected, system):
    printing_output = selected["parameters.printing_baseline_output"]["value"]
    printing_input = selected["parameters.printing_paper_input"]["value"]
    for grade in SOURCED_GRADES:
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
        domestic_month = (production + imports - exports) / 12.0
        expected = {
            "production": production / 12.0,
            "imports": imports / 12.0,
            "exports": exports / 12.0,
            "domestic_use": domestic_month,
            "inventory_drawdown": coverage_days * domestic_month / 30.0,
            "imports_arriving": import_share * imports / 12.0,
            "exports_committed": export_share * exports / 12.0,
            "delivery_commitments": delivery_share * domestic_month,
        }
        expected["usable_supply"] = (
            expected["imports_arriving"]
            + expected["inventory_drawdown"]
            - expected["exports_committed"]
            - expected["delivery_commitments"]
        )
        for quantity, expected_value in expected.items():
            key = f"monthly.{grade}.{quantity}"
            assert key in selected, f"{name}: missing derived key {key}"
            entry = selected[key]
            assert entry["unit"] == "t/month", f"{name}: {key} unit {entry['unit']!r}"
            provenance = entry["provenance"]
            assert provenance.get("type") == "derived", f"{name}: {key} provenance"
            derived_from = provenance.get("derived_from")
            assert isinstance(derived_from, list) and derived_from
            for source_key in derived_from:
                assert source_key in selected, (
                    f"{name}: {key} derived_from unresolved {source_key!r}"
                )
            assert abs(entry["value"] - expected_value) <= 1e-9 * max(
                1.0, abs(expected_value)
            ), (
                f"{name}: {key} value {entry['value']!r} != "
                f"independent recomputation {expected_value!r}"
            )
        row = list(system.products).index(grade)
        assert abs(float(system.u[row]) - expected["usable_supply"]) <= 1e-9 * max(
            1.0, abs(expected["usable_supply"])
        ), f"{name}: build_system.u[{grade}] disagrees with derived usable_supply"
        if grade in ("PL", "PLO", "RCP"):
            expected_f = 0.0
        elif grade == "PP_GR":
            expected_f = domestic_month - printing_input * printing_output
        else:
            expected_f = domestic_month
        assert abs(float(system.f[row]) - expected_f) <= 1e-9 * max(
            1.0, abs(expected_f)
        ), f"{name}: build_system.f[{grade}] != independently derived {expected_f!r}"
    printed_row = list(system.products).index("printed_products")
    assert abs(float(system.f[printed_row]) - printing_output) <= 1e-9 * max(
        1.0, abs(printing_output)
    )
    assert float(system.u[printed_row]) == 0.0


def check_all_scenarios():
    inventory = inv_mod.load_inventory()
    names = inv_mod.scenario_names(inventory)
    baseline_residuals = None

    for name in names:
        selected = inv_mod.select_scenario(inventory, name)
        system = inv_mod.build_system(inventory, name)
        outputs = activity_outputs_month(inventory, selected)
        verify_derived_monthly(name, selected, system)

        # Activity mass conservation and substitution preservation.
        for aid in ACTIVITIES:
            col = ACTIVITIES.index(aid)
            output_row = list(system.products).index(ACTIVITY_OUTPUT[aid])
            if aid in PRIMARY_ACTIVITIES:
                assert abs(system.M[output_row, col] - 1.0) <= 1e-9
                mask = np.ones(system.M.shape[0], dtype=bool)
                mask[output_row] = False
                assert np.all(np.abs(system.M[mask, col]) <= 1e-9)
            elif aid == "printing":
                printing_input = selected["parameters.printing_paper_input"]["value"]
                loss = printing_input - 1.0
                assert abs(float(np.sum(system.M[:, col])) + loss) <= 1e-9
                assert (
                    abs(
                        system.M[
                            list(system.products).index("PP_GR"), col
                        ]
                        + printing_input
                    )
                    <= 1e-9
                )
            else:
                waste = selected[f"parameters.loss_waste_share.{aid}"]["value"]
                assert abs(float(np.sum(system.M[:, col])) + waste) <= 1e-9
                shares = {
                    fibre: selected[
                        f"parameters.recipe_shares.{aid}.{fibre}"
                    ]["value"]
                    for fibre in FIBRES
                }
                for entry in inventory["parameters"]["substitution"]:
                    if entry["activity"] != aid:
                        continue
                    share = selected[
                        f"parameters.substitution.{entry['id']}.share_of_fibre"
                    ]["value"]
                    shares[entry["from_input"]] -= share
                    shares[entry["to_input"]] += share
                assert abs(sum(shares.values()) - 1.0) <= 1e-9
                assert all(-1e-12 <= value <= 1.0 + 1e-12 for value in shares.values())

        # Energy allocation closure.
        share_sum = sum(
            selected[f"parameters.energy_allocation_shares.{aid}"]["value"]
            for aid in ACTIVITIES
        )
        assert abs(share_sum - 1.0) <= 1e-9
        total_month = selected["parameters.energy_total"]["value"] / 12.0
        allocated = sum(
            float(system.R[0, col]) * outputs[aid]
            for col, aid in enumerate(ACTIVITIES)
        )
        assert abs(allocated - total_month) <= 1e-9 * max(1.0, abs(total_month))
        expected_energy_limit = (
            selected["parameters.energy_available_share"]["value"] * total_month
        )
        assert abs(system.b[0] - expected_energy_limit) <= 1e-9 * max(
            1.0, abs(expected_energy_limit)
        )

        # Substitution conservation for every entry.
        for entry in inventory["parameters"]["substitution"]:
            aid = entry["activity"]
            recipe = {
                fibre: selected[f"parameters.recipe_shares.{aid}.{fibre}"]["value"]
                for fibre in FIBRES
            }
            share = selected[
                f"parameters.substitution.{entry['id']}.share_of_fibre"
            ]["value"]
            modified = dict(recipe)
            modified[entry["from_input"]] -= share
            modified[entry["to_input"]] += share
            assert abs(sum(modified.values()) - 1.0) <= 1e-9
            assert all(-1e-12 <= value <= 1.0 + 1e-12 for value in modified.values())

        # Shape, finiteness, bounds, capacity identity.
        assert system.M.shape == (8, 8)
        assert system.u.shape == (8,)
        assert system.R.shape == (9, 8)
        assert system.b.shape == (9,)
        assert system.f.shape == (8,)
        for array in (system.M, system.u, system.R, system.b, system.f):
            assert array.dtype == np.float64
            assert np.all(np.isfinite(array))
        assert np.all(system.b >= 0.0)
        assert np.all(system.f >= 0.0)
        assert system.resources == ("energy_tj",) + tuple(
            f"capacity:{aid}" for aid in ACTIVITIES
        )
        for col, aid in enumerate(ACTIVITIES):
            for row in range(1, 9):
                expected = 1.0 if row == 1 + col else 0.0
                assert abs(system.R[row, col] - expected) <= 1e-12
            assert (
                abs(
                    system.b[1 + col]
                    - selected[f"parameters.capacity.{aid}"]["value"]
                )
                <= 1e-9
            )

        # Monthly supply-use residuals.
        residuals = {}
        for product in system.products:
            residual = monthly_residual(product, selected, system, outputs)
            residuals[product] = residual
            assert residual >= -1e-6, (
                f"negative monthly residual for {name}/{product}: {residual}"
            )
        if name == "baseline":
            baseline_residuals = residuals

        # Loader balance report agrees.
        rows = inv_mod.check_balances(inventory, name)
        assert rows, "balance report is empty"
        for row in rows:
            for key in ("id", "description", "lhs", "rhs", "residual", "tolerance", "passed"):
                assert key in row
            assert row["passed"], f"balance row failed in {name}: {row}"
        rows_by_id = {row["id"]: row for row in rows}
        for grade in SOURCED_GRADES:
            row_id = f"grade_domestic_nonnegative.{grade}"
            assert row_id in rows_by_id, f"{name}: missing {row_id}"
            grade_row = rows_by_id[row_id]
            assert grade_row["rhs"] == 0.0, f"{name}: {row_id} rhs != 0"
            production = selected[f"grades.{grade}.flows.production"]["value"]
            imports = selected[f"grades.{grade}.flows.imports"]["value"]
            exports = selected[f"grades.{grade}.flows.exports"]["value"]
            assert abs(grade_row["lhs"] - (production + imports - exports)) <= 1e-6
        assert not any(
            row_id.startswith("grade_balance.") for row_id in rows_by_id
        ), f"{name}: stale grade_balance.* row present"
        assert "monthly_balance.printed_products" not in rows_by_id
        for row_id in (
            "printed_interface.final_demand",
            "printed_interface.usable_supply",
        ):
            assert row_id in rows_by_id, f"{name}: missing {row_id}"
            assert rows_by_id[row_id]["passed"], f"{name}: {row_id} failed"

    assert baseline_residuals is not None
    for product, residual in baseline_residuals.items():
        print(
            f"baseline monthly residual {product}: {residual:.6f} t/month "
            f"(tolerance 1e-6)"
        )


def check_scenario_sanity():
    inventory = inv_mod.load_inventory()
    baseline = inv_mod.build_system(inventory, "baseline")
    low_inv = inv_mod.build_system(inventory, "inventory_low")
    high_inv = inv_mod.build_system(inventory, "inventory_high")
    low_imp = inv_mod.build_system(inventory, "imports_low")
    high_imp = inv_mod.build_system(inventory, "imports_high")
    high_del = inv_mod.build_system(inventory, "delivery_high")
    low_cap = inv_mod.build_system(inventory, "capacity_low")
    cut5 = inv_mod.build_system(inventory, "energy_cut_5")
    cut10 = inv_mod.build_system(inventory, "energy_cut_10")
    cut20 = inv_mod.build_system(inventory, "energy_cut_20")
    sub_high = inv_mod.build_system(inventory, "substitution_high")

    for grade in SOURCED_GRADES:
        index = baseline.products.index(grade)
        assert high_inv.u[index] > baseline.u[index] > low_inv.u[index], (
            f"inventory coverage direction wrong for {grade}"
        )
        assert low_imp.u[index] < baseline.u[index] < high_imp.u[index], (
            f"import availability direction wrong for {grade}"
        )
        assert high_del.u[index] < baseline.u[index], (
            f"delivery commitments direction wrong for {grade}"
        )
    printed_index = baseline.products.index("printed_products")
    assert (
        baseline.u[printed_index]
        == low_inv.u[printed_index]
        == high_inv.u[printed_index]
        == 0.0
    )

    for col in range(1, 9):
        assert low_cap.b[col] < baseline.b[col], f"capacity_low did not lower row {col}"
        assert low_cap.b[col] >= 0.0
    assert cut5.b[0] < baseline.b[0]
    assert cut10.b[0] < cut5.b[0]
    assert cut20.b[0] < cut10.b[0]

    for col in range(8):
        assert abs(float(np.sum(sub_high.M[:, col])) - float(np.sum(baseline.M[:, col]))) <= 1e-9
    for aid in ("paper_graphic", "paper_packaging"):
        col = baseline.activities.index(aid)
        fibres_rows = [baseline.products.index(fibre) for fibre in FIBRES]
        assert (
            abs(
                float(np.sum(sub_high.M[fibres_rows, col]))
                - float(np.sum(baseline.M[fibres_rows, col]))
            )
            <= 1e-9
        )
    assert np.any(np.abs(sub_high.M - baseline.M) > 1e-9), (
        "substitution_high did not change M"
    )


def main():
    check_sourced_balances()
    check_all_scenarios()
    check_scenario_sanity()
    print("test_balances: all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
