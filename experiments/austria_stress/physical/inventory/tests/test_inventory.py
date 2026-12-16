#!/usr/bin/env python3
"""Standalone offline checks for the paper and printing inventory data and loader."""

import ast
import copy
import dataclasses
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
INVENTORY_DIR = HERE.parent
sys.path.insert(0, str(INVENTORY_DIR))

import inventory as inv_mod  # noqa: E402

DATA_DIR = INVENTORY_DIR / "data"
MANIFEST_PATH = DATA_DIR / "manifest.json"
INVENTORY_PATH = DATA_DIR / "inventory.json"
SCHEMA_PATH = INVENTORY_DIR / "schema" / "inventory.schema.json"

UNITS = {
    "t",
    "t/year",
    "t/month",
    "t/t",
    "TJ",
    "TJ/year",
    "TJ/month",
    "TJ/t",
    "days",
    "share",
    "dimensionless",
}

REQUIRED_SCENARIOS = [
    "baseline",
    "inventory_low",
    "inventory_high",
    "imports_low",
    "imports_high",
    "delivery_high",
    "capacity_low",
    "energy_cut_5",
    "energy_cut_10",
    "energy_cut_20",
    "substitution_high",
]

REQUIRED_GRADES = ["PL", "PLO", "RCP", "PP_GR", "PP_HS", "PP_PK", "PP_O", "printed_products"]
REQUIRED_ACTIVITIES = [
    "pulp_wood",
    "pulp_other",
    "recover_paper",
    "paper_graphic",
    "paper_household",
    "paper_packaging",
    "paper_other",
    "printing",
]

FORBIDDEN_TOKEN = re.compile(r"(?i)(\beuro\b|currency|monetary|price|\beur\b)")
FORBIDDEN_NETWORK = {"urllib", "http", "socket", "requests", "httpx", "aiohttp"}


def expect_error(fn, label):
    try:
        fn()
    except Exception:
        return
    raise AssertionError(f"expected an error for {label}")


def read_json(path):
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# Independent, small JSON Schema (draft 2020-12 subset) validator.
def _resolve_ref(ref, root):
    assert ref.startswith("#/"), f"unsupported ref {ref!r}"
    node = root
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def _type_ok(value, expected):
    mapping = {
        "object": dict,
        "array": list,
        "string": str,
        "boolean": bool,
        "null": type(None),
    }
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, mapping[expected])


def _equal_json(left, right):
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    return left == right


def validate_schema(value, schema, root):
    if "$ref" in schema:
        validate_schema(value, _resolve_ref(schema["$ref"], root), root)
    if "type" in schema:
        expected = schema["type"]
        options = expected if isinstance(expected, list) else [expected]
        assert any(_type_ok(value, item) for item in options), (
            f"type {expected!r} failed for {value!r}"
        )
    if "const" in schema:
        assert _equal_json(value, schema["const"]), f"const {schema['const']!r} failed"
    if "enum" in schema:
        assert any(_equal_json(value, item) for item in schema["enum"]), (
            f"enum failed for {value!r}"
        )
    if "allOf" in schema:
        for sub in schema["allOf"]:
            validate_schema(value, sub, root)
    if "anyOf" in schema:
        assert any(_schema_matches(value, sub, root) for sub in schema["anyOf"]), (
            "anyOf failed"
        )
    if "oneOf" in schema:
        matches = sum(1 for sub in schema["oneOf"] if _schema_matches(value, sub, root))
        assert matches == 1, f"oneOf matched {matches} branches for {value!r}"
    if "not" in schema:
        assert not _schema_matches(value, schema["not"], root), "not failed"
    if isinstance(value, dict):
        if "minProperties" in schema:
            assert len(value) >= schema["minProperties"], "minProperties failed"
        if "maxProperties" in schema:
            assert len(value) <= schema["maxProperties"], "maxProperties failed"
        for key in schema.get("required", []):
            assert key in value, f"missing required property {key!r}"
        properties = schema.get("properties", {})
        for key, item in value.items():
            if "propertyNames" in schema:
                validate_schema(key, schema["propertyNames"], root)
            if key in properties:
                validate_schema(item, properties[key], root)
            else:
                additional = schema.get("additionalProperties", True)
                if additional is False:
                    raise AssertionError(f"unexpected property {key!r}")
                if isinstance(additional, dict):
                    validate_schema(item, additional, root)
    if isinstance(value, list):
        if "minItems" in schema:
            assert len(value) >= schema["minItems"], "minItems failed"
        if "maxItems" in schema:
            assert len(value) <= schema["maxItems"], "maxItems failed"
        if "items" in schema:
            for item in value:
                validate_schema(item, schema["items"], root)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema:
            assert value >= schema["minimum"], "minimum failed"
        if "maximum" in schema:
            assert value <= schema["maximum"], "maximum failed"
        if "exclusiveMinimum" in schema:
            assert value > schema["exclusiveMinimum"], "exclusiveMinimum failed"
        if "exclusiveMaximum" in schema:
            assert value < schema["exclusiveMaximum"], "exclusiveMaximum failed"
    if isinstance(value, str):
        if "minLength" in schema:
            assert len(value) >= schema["minLength"], "minLength failed"
        if "maxLength" in schema:
            assert len(value) <= schema["maxLength"], "maxLength failed"
        if "pattern" in schema:
            assert re.search(schema["pattern"], value), "pattern failed"


def _schema_matches(value, schema, root):
    try:
        validate_schema(value, schema, root)
    except AssertionError:
        return False
    return True


def walk_quantities(obj, path=()):
    if isinstance(obj, dict):
        if path and path[0] == "scenario_labels":
            return
        if "unit" in obj:
            yield ".".join(path), obj
            return
        for key, value in obj.items():
            yield from walk_quantities(value, path + (str(key),))
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            yield from walk_quantities(value, path + (str(index),))


def walk_keys(obj, path="$"):
    if isinstance(obj, dict):
        for key, value in obj.items():
            assert not FORBIDDEN_TOKEN.search(str(key)), f"forbidden key token {key!r} at {path}"
            yield from walk_keys(value, f"{path}.{key}")
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            yield from walk_keys(value, f"{path}[{index}]")


def independent_cell(extract, filters):
    dims = list(extract["id"])
    sizes = list(extract["size"])
    assert set(filters) == set(dims), f"filters {filters!r} do not match dimensions {dims!r}"
    flat = 0
    for dim_name, size in zip(dims, sizes):
        index_map = extract["dimension"][dim_name]["category"]["index"]
        code = filters[dim_name]
        assert code in index_map, f"unknown code {code!r} in {dim_name!r}"
        flat = flat * size + index_map[code]
    values = extract.get("value", {})
    key = str(flat)
    assert key in values, f"cell absent for filters {filters!r} at flat index {flat}"
    return float(values[key])


def load_manifest_and_extracts():
    manifest = read_json(MANIFEST_PATH)
    entries = {entry["id"]: entry for entry in manifest["extracts"]}
    extracts = {}
    for entry in manifest["extracts"]:
        path = INVENTORY_DIR / entry["path"]
        extracts[entry["id"]] = read_json(path)
    return manifest, entries, extracts


def independent_validate(inventory, schema, manifest, entries, extracts):
    validate_schema(inventory, schema, schema)
    labels = inventory["scenario_labels"]
    for label, meta in labels.items():
        assert FORBIDDEN_TOKEN.search(label) is None
        assert meta["unit"] in UNITS, f"label {label!r} unit"
        assert str(meta["rationale"]).strip(), f"label {label!r} rationale"
        assert isinstance(meta["adjusts_sourced_quantity"], bool)
    for path, qty in walk_quantities(inventory):
        assert not FORBIDDEN_TOKEN.search(path), f"forbidden token in path {path!r}"
        assert qty.get("unit") in UNITS, f"{path}: unit {qty.get('unit')!r}"
        assert (qty.get("unit") or "").strip(), f"{path}: empty unit"
        has_source = "source" in qty
        has_scenario = "scenario" in qty
        assert has_source != has_scenario, (
            f"{path}: quantity must carry exactly one of source or scenario"
        )
        if has_source:
            src = qty["source"]
            assert src["extract"] in entries, f"{path}: extract not in manifest"
            entry = entries[src["extract"]]
            assert src["dataset"] == entry["dataset"], f"{path}: dataset mismatch"
            assert src["source_unit"] == entry["unit"], f"{path}: source_unit mismatch"
            assert src["source_unit"] == src["filters"]["unit"]
            extract = extracts[src["extract"]]
            raw = independent_cell(extract, src["filters"])
            expected = raw * float(src["scale"]) / float(src["month_divisor"])
            assert src["month_divisor"] in (1, 12)
            expected_factor = 1000 if src["source_unit"] == "THS_T" else 1
            assert float(src["scale"]) == float(expected_factor), (
                f"{path}: scale {src['scale']} does not match manifest conversion"
            )
            base_unit = "t" if src["source_unit"] == "THS_T" else "TJ"
            expected_unit = (
                f"{base_unit}/month" if src["month_divisor"] == 12 else f"{base_unit}/year"
            )
            assert qty["unit"] == expected_unit, (
                f"{path}: unit {qty['unit']!r} != {expected_unit!r}"
            )
            assert entry["citation"].strip() and entry["url"].strip()
            assert entry["fetch_date"].strip()
            assert entry["sha256"].strip()
            assert np.isfinite(expected)
        else:
            sc = qty["scenario"]
            label = sc["label"]
            assert label in labels, f"{path}: unregistered scenario label {label!r}"
            assert labels[label]["unit"] == qty["unit"]
            rng = sc["range"]
            assert (
                rng["low"] <= rng["base"] <= rng["high"]
            ), f"{path}: malformed range {rng!r}"
            for key in ("low", "base", "high"):
                assert isinstance(rng[key], (int, float)) and not isinstance(rng[key], bool)
                assert np.isfinite(rng[key])
            assert str(sc.get("rationale", "")).strip(), f"{path}: empty rationale"
            if "derived_from" in qty:
                assert isinstance(qty["derived_from"], list) and qty["derived_from"]
                for ref in qty["derived_from"]:
                    assert isinstance(ref, str) and ref.strip()
def check_manifest_and_network():
    manifest = read_json(MANIFEST_PATH)
    assert manifest["schema_version"] == 1
    assert manifest["fetched"].strip()
    entries = manifest["extracts"]
    ids = [entry["id"] for entry in entries]
    assert sorted(ids) == ["for_pp", "nrg_bal_c"]
    assert len(set(ids)) == len(ids)
    stored = sorted(
        path.relative_to(INVENTORY_DIR).as_posix()
        for path in DATA_DIR.glob("*.json")
        if path.name not in ("manifest.json", "inventory.json")
    )
    listed = sorted(entry["path"] for entry in entries)
    assert listed == stored, f"manifest paths {listed} != stored extracts {stored}"
    for entry in entries:
        path = INVENTORY_DIR / entry["path"]
        assert path.exists()
        assert sha256_file(path) == entry["sha256"], f"hash mismatch {entry['id']}"
        for field in ("dataset", "title", "citation", "url", "fetch_date", "unit", "geo"):
            assert isinstance(entry[field], str) and entry[field].strip(), field
        assert entry["unit"] in ("THS_T", "TJ")
        assert entry["reference_year"] == 2025
        assert isinstance(entry["dimensions"], dict) and entry["dimensions"]
        extract = read_json(path)
        for dim_name, codes in entry["dimensions"].items():
            index_map = extract["dimension"][dim_name]["category"]["index"]
            ordered = [code for code, _ in sorted(index_map.items(), key=lambda item: item[1])]
            assert codes == ordered, f"manifest dimensions {entry['id']}.{dim_name}"
        conversions = entry["conversions"]
        assert conversions
        if entry["id"] == "for_pp":
            assert extract["dimension"]["unit"]["category"]["index"] == {"THS_T": 0}
        else:
            assert extract["dimension"]["unit"]["category"]["index"] == {"TJ": 0}

    inventory_source = (INVENTORY_DIR / "inventory.py").read_text(encoding="utf-8")
    tree = ast.parse(inventory_source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                assert root not in FORBIDDEN_NETWORK, f"network import {alias.name}"
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            assert root not in FORBIDDEN_NETWORK, f"network import {node.module}"

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        target = root / "data"
        target.mkdir()
        for item in DATA_DIR.iterdir():
            if item.is_file():
                shutil.copy2(item, target / item.name)
        corrupt = target / "eurostat_for_pp_AT_2025_THS_T.json"
        corrupt.write_bytes(corrupt.read_bytes() + b" ")
        expect_error(
            lambda: inv_mod.load_inventory(target / "inventory.json"),
            "loader hash mismatch",
        )


def check_manifest_missing_hash():
    manifest = read_json(MANIFEST_PATH)
    broken = copy.deepcopy(manifest)
    del broken["extracts"][0]["sha256"]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "manifest.json"
        path.write_text(json.dumps(broken), encoding="utf-8")
        expect_error(lambda: inv_mod._load_manifest(path), "manifest missing sha256")


def check_inventory_data():
    inventory = read_json(INVENTORY_PATH)
    schema = read_json(SCHEMA_PATH)
    manifest, entries, extracts = load_manifest_and_extracts()
    validate_schema(inventory, schema, schema)
    independent_validate(inventory, schema, manifest, entries, extracts)

    # Loader validation accepts the shipped file and matches the raw JSON.
    loaded = inv_mod.load_inventory()
    assert loaded == inventory

    # Negative cases: missing provenance, dual provenance, malformed range,
    # currency unit, missing filter.
    broken = copy.deepcopy(inventory)
    del broken["parameters"]["printing_baseline_output"]["scenario"]
    expect_error(
        lambda: validate_schema(broken, schema, schema),
        "schema missing provenance",
    )
    expect_error(
        lambda: independent_validate(broken, schema, manifest, entries, extracts),
        "validation missing provenance",
    )
    expect_error(
        lambda: inv_mod._validate_inventory(broken),
        "loader missing provenance",
    )

    broken = copy.deepcopy(inventory)
    broken["parameters"]["printing_baseline_output"]["source"] = copy.deepcopy(
        broken["parameters"]["energy_total"]["source"]
    )
    expect_error(
        lambda: validate_schema(broken, schema, schema),
        "schema dual provenance",
    )
    expect_error(
        lambda: independent_validate(broken, schema, manifest, entries, extracts),
        "validation dual provenance",
    )
    expect_error(
        lambda: inv_mod._validate_inventory(broken),
        "loader dual provenance",
    )

    broken = copy.deepcopy(inventory)
    broken["parameters"]["energy_available_share"]["scenario"]["range"]["low"] = 1.5
    expect_error(
        lambda: independent_validate(broken, schema, manifest, entries, extracts),
        "validation malformed range",
    )
    expect_error(
        lambda: inv_mod._validate_inventory(broken),
        "loader malformed range",
    )

    broken = copy.deepcopy(inventory)
    broken["parameters"]["printing_baseline_output"]["unit"] = "EUR/t"
    expect_error(
        lambda: validate_schema(broken, schema, schema),
        "schema currency unit",
    )
    expect_error(
        lambda: independent_validate(broken, schema, manifest, entries, extracts),
        "validation currency unit",
    )
    expect_error(
        lambda: inv_mod._validate_inventory(broken),
        "loader currency unit",
    )

    broken = copy.deepcopy(inventory)
    broken["parameters"]["energy_total"]["source"]["filters"].pop("time")
    expect_error(
        lambda: inv_mod._validate_inventory(broken),
        "loader sourced row missing filter",
    )

    broken = copy.deepcopy(inventory)
    broken["parameters"]["energy_total"]["source"]["extract"] = "unknown_extract"
    expect_error(
        lambda: validate_schema(broken, schema, schema),
        "schema unknown extract",
    )
    expect_error(
        lambda: inv_mod._validate_inventory(broken),
        "loader unknown extract",
    )

    # No currency/monetary tokens in keys or units, and no loader branch.
    for _ in walk_keys(inventory, "inventory"):
        pass
    for _ in walk_keys(schema, "schema"):
        pass
    for _, qty in walk_quantities(inventory):
        assert not FORBIDDEN_TOKEN.search(qty["unit"])
    loader_source = (INVENTORY_DIR / "inventory.py").read_text(encoding="utf-8")
    assert FORBIDDEN_TOKEN.search(loader_source) is None, (
        "inventory.py mentions a forbidden currency or price token"
    )
    for entry in manifest["extracts"]:
        extract = extracts[entry["id"]]
        unit_codes = list(extract["dimension"]["unit"]["category"]["index"])
        assert unit_codes in (["THS_T"], ["TJ"])
        for _ in walk_keys(extract, f"extract.{entry['id']}"):
            pass


def check_manifest_context_binding():
    sentinel_citation = "Copied manifest sentinel citation"
    sentinel_url = "https://sentinel.invalid/copied_for_pp"
    sentinel_fetch_date = "1998-03-04"
    manifest = read_json(MANIFEST_PATH)
    with tempfile.TemporaryDirectory() as tmp:
        copied_data = Path(tmp) / "data"
        shutil.copytree(DATA_DIR, copied_data)
        manifest_path = copied_data / "manifest.json"
        copied_manifest = read_json(manifest_path)
        for entry in copied_manifest["extracts"]:
            if entry["id"] == "for_pp":
                entry["citation"] = sentinel_citation
                entry["url"] = sentinel_url
                entry["fetch_date"] = sentinel_fetch_date
        manifest_path.write_text(
            json.dumps(copied_manifest, indent=2) + "\n", encoding="utf-8"
        )
        copied_inventory = inv_mod.load_inventory(copied_data / "inventory.json")
        assert copied_inventory == read_json(copied_data / "inventory.json")
        selected = inv_mod.select_scenario(copied_inventory, "baseline")
        provenance = selected["grades.PL.flows.production"]["provenance"]
        assert provenance["citation"] == sentinel_citation
        assert provenance["url"] == sentinel_url
        assert provenance["fetch_date"] == sentinel_fetch_date
        for_pp_entry = next(
            entry for entry in manifest["extracts"] if entry["id"] == "for_pp"
        )
        assert provenance["sha256"] == for_pp_entry["sha256"]
        system = inv_mod.build_system(copied_inventory, "baseline")
        assert system.period == "month"
        rows = inv_mod.check_balances(copied_inventory, "baseline")
        assert rows and all(row["passed"] for row in rows)
        copied_inventory_deep = copy.deepcopy(copied_inventory)
        deep_provenance = inv_mod.select_scenario(
            copied_inventory_deep, "baseline"
        )["grades.PL.flows.production"]["provenance"]
        assert deep_provenance["citation"] == sentinel_citation


def check_missing_cell_error():
    manifest, entries, extracts = load_manifest_and_extracts()
    for_pp = extracts["for_pp"]
    filters = {
        "freq": "A",
        "unit": "THS_T",
        "prod_wd": "PL_MC_SCH",
        "stk_flow": "PRD",
        "geo": "AT",
        "time": "2025",
    }
    try:
        inv_mod._resolve_cell(for_pp, filters)
    except inv_mod.MissingCellError:
        return
    raise AssertionError("expected MissingCellError for absent PL_MC_SCH PRD cell")


def check_derived_monthly_smoke():
    inventory = inv_mod.load_inventory()
    monthly_quantities = (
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
    for name in inv_mod.scenario_names(inventory):
        selected = inv_mod.select_scenario(inventory, name)
        for grade in ("PL", "PLO", "RCP", "PP_GR", "PP_HS", "PP_PK", "PP_O"):
            for quantity in monthly_quantities:
                key = f"monthly.{grade}.{quantity}"
                assert key in selected, f"{name}: missing derived key {key}"
                entry = selected[key]
                assert entry["unit"] == "t/month", f"{key}: unexpected unit"
                assert isinstance(entry["value"], float) and np.isfinite(entry["value"])
                provenance = entry["provenance"]
                assert provenance["type"] == "derived", f"{key}: not derived"
                assert str(provenance.get("rationale", "")).strip()
                derived_from = provenance.get("derived_from")
                assert isinstance(derived_from, list) and derived_from
                for source_key in derived_from:
                    assert source_key in selected, (
                        f"{key}: derived_from names unresolved key {source_key!r}"
                    )


def check_loader_api():
    inventory = inv_mod.load_inventory()
    names = inv_mod.scenario_names(inventory)
    assert names == REQUIRED_SCENARIOS
    assert set(inv_mod.SCENARIO_NAMES) == set(REQUIRED_SCENARIOS)
    assert inventory["period"] == "month"
    assert inventory["reference_year"] == 2025
    assert inventory["geography"] == "AT"
    assert [grade["id"] for grade in inventory["grades"]] == REQUIRED_GRADES
    assert [activity["id"] for activity in inventory["activities"]] == REQUIRED_ACTIVITIES

    baseline = inv_mod.select_scenario(inventory, "baseline")
    low = inv_mod.select_scenario(inventory, "inventory_low")
    high = inv_mod.select_scenario(inventory, "inventory_high")
    key = "parameters.inventory_coverage_days.PL"
    assert baseline[key]["value"] == 45.0
    assert low[key]["value"] == 30.0
    assert high[key]["value"] == 60.0
    assert baseline[key]["provenance"]["type"] == "scenario"
    assert baseline[key]["provenance"]["label"] == "inventory_coverage"
    assert baseline[key]["provenance"]["range"] == {"low": 30.0, "base": 45.0, "high": 60.0}
    assert low["parameters.inventory_coverage_days.PL"]["value"] == 30.0
    assert high["parameters.inventory_coverage_days.PL"]["value"] == 60.0
    assert inv_mod.select_scenario(inventory, "imports_low")[
        "parameters.imports_arriving_share.PL"
    ]["value"] == 0.8
    assert inv_mod.select_scenario(inventory, "energy_cut_5")[
        "parameters.energy_available_share"
    ]["value"] == 0.95
    assert inv_mod.select_scenario(inventory, "energy_cut_10")[
        "parameters.energy_available_share"
    ]["value"] == 0.9
    assert inv_mod.select_scenario(inventory, "energy_cut_20")[
        "parameters.energy_available_share"
    ]["value"] == 0.8
    assert inv_mod.select_scenario(inventory, "substitution_high")[
        "parameters.substitution.graphic_rcp_to_pl.share_of_fibre"
    ]["value"] == 0.1

    source_row = baseline["grades.PL.flows.production"]
    assert source_row["unit"] == "t/year"
    source_prov = source_row["provenance"]
    assert source_prov["type"] == "source"
    for field in ("extract", "dataset", "filters", "citation", "url", "fetch_date", "sha256"):
        assert source_prov.get(field), f"missing source provenance field {field}"
    assert abs(source_row["value"] - 1885940.0) <= 1e-6

    energy_intensity = baseline["energy_intensity.pulp_wood"]
    assert energy_intensity["unit"] == "TJ/t"
    assert energy_intensity["provenance"]["type"] == "derived"
    assert energy_intensity["provenance"]["label"] == "energy_allocation"
    expected_intensity = (
        baseline["parameters.energy_allocation_shares.pulp_wood"]["value"]
        * (baseline["parameters.energy_total"]["value"] / 12.0)
        / (baseline["grades.PL.flows.production"]["value"] / 12.0)
    )
    assert abs(energy_intensity["value"] - expected_intensity) <= 1e-12

    expect_error(lambda: inv_mod.select_scenario(inventory, "unknown"), "unknown scenario")
    broken = copy.deepcopy(inventory)
    broken["scenarios"]["energy_cut_5"]["energy_availability"] = 2.0
    expect_error(
        lambda: inv_mod.select_scenario(broken, "energy_cut_5"),
        "out of range fixed factor",
    )
    broken = copy.deepcopy(inventory)
    broken["scenarios"]["inventory_low"]["inventory_coverage"] = "extreme"
    expect_error(
        lambda: inv_mod.select_scenario(broken, "inventory_low"),
        "invalid selection string",
    )

    field_names = [item.name for item in dataclasses.fields(inv_mod.PhysicalSystem)]
    assert field_names == [
        "scenario",
        "period",
        "products",
        "activities",
        "resources",
        "M",
        "u",
        "R",
        "b",
        "f",
    ]
    expected_products = tuple(REQUIRED_GRADES)
    expected_activities = tuple(REQUIRED_ACTIVITIES)
    expected_resources = ("energy_tj",) + tuple(
        f"capacity:{aid}" for aid in REQUIRED_ACTIVITIES
    )
    for name in names:
        system = inv_mod.build_system(inventory, name)
        assert isinstance(system, inv_mod.PhysicalSystem)
        assert system.scenario == name
        assert system.period == "month"
        assert system.products == expected_products
        assert system.activities == expected_activities
        assert system.resources == expected_resources
        assert system.M.shape == (8, 8) and system.M.dtype == np.float64
        assert system.u.shape == (8,) and system.u.dtype == np.float64
        assert system.R.shape == (9, 8) and system.R.dtype == np.float64
        assert system.b.shape == (9,) and system.b.dtype == np.float64
        assert system.f.shape == (8,) and system.f.dtype == np.float64
        for array in (system.M, system.u, system.R, system.b, system.f):
            assert np.all(np.isfinite(array)), f"non-finite array in {name}"
        assert np.all(system.b >= 0.0)
        assert np.all(system.f >= 0.0)
    expect_error(
        lambda: inv_mod.build_system(inventory, "unknown"),
        "build_system unknown scenario",
    )


def main():
    check_manifest_and_network()
    check_manifest_missing_hash()
    check_inventory_data()
    check_loader_api()
    check_manifest_context_binding()
    check_missing_cell_error()
    check_derived_monthly_smoke()
    print("test_inventory: all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
