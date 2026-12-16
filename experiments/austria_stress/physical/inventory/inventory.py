#!/usr/bin/env python3
"""Deterministic offline loader for the Austrian paper and printing inventory.

The module resolves physical quantities from stored Eurostat JSON-stat extracts
recorded in ``data/manifest.json`` and constructs the ``M, u, R, b, f`` arrays
consumed by the capacity linear programme.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import numpy as np

INVENTORY_PATH = Path(__file__).resolve().parent / "data" / "inventory.json"
MANIFEST_PATH = Path(__file__).resolve().parent / "data" / "manifest.json"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema" / "inventory.schema.json"

SCENARIO_NAMES = (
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
)

__all__ = [
    "INVENTORY_PATH",
    "MANIFEST_PATH",
    "SCENARIO_NAMES",
    "MissingCellError",
    "PhysicalSystem",
    "load_inventory",
    "scenario_names",
    "select_scenario",
    "build_system",
    "check_balances",
]

UNITS = (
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
)

PRODUCTS = (
    "PL",
    "PLO",
    "RCP",
    "PP_GR",
    "PP_HS",
    "PP_PK",
    "PP_O",
    "printed_products",
)

SOURCED_GRADES = ("PL", "PLO", "RCP", "PP_GR", "PP_HS", "PP_PK", "PP_O")

PAPER_PRODUCTS = ("PP_GR", "PP_HS", "PP_PK", "PP_O")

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

# SIEC aggregate codes excluded from the leaf fuel sum in NRG_BAL_C.
ENERGY_SIEC_AGGREGATES = (
    "TOTAL",
    "C0000X0350-0370",
    "P1000",
    "O4000XBIO",
    "RA000",
    "W6100_6220",
    "BIOE",
    "FE",
)


class MissingCellError(Exception):
    """Raised when a requested JSON-stat cell is absent from a stored extract."""


class _Inventory(dict):
    """Inventory mapping carrying the manifest context it was validated with."""

    _manifest_context: tuple[
        dict[str, Any], dict[str, dict[str, Any]], dict[str, dict[str, Any]]
    ] | None = None


def _bound_context(
    inventory: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    context = getattr(inventory, "_manifest_context", None)
    if context is not None:
        return context
    return _load_manifest(MANIFEST_PATH)


@dataclass
class PhysicalSystem:
    scenario: str
    period: str
    products: tuple[str, ...]
    activities: tuple[str, ...]
    resources: tuple[str, ...]
    M: np.ndarray
    u: np.ndarray
    R: np.ndarray
    b: np.ndarray
    f: np.ndarray


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _load_manifest(manifest_path: Path = MANIFEST_PATH):
    manifest = _read_json(manifest_path)
    if not isinstance(manifest, dict):
        raise ValueError("manifest must be a JSON object")
    if "extracts" not in manifest or not isinstance(manifest["extracts"], list):
        raise ValueError("manifest.extracts must be a list")
    root = manifest_path.parent.parent
    entries: dict[str, dict[str, Any]] = {}
    extracts: dict[str, dict[str, Any]] = {}
    for entry in manifest["extracts"]:
        required = (
            "id",
            "path",
            "dataset",
            "title",
            "citation",
            "url",
            "fetch_date",
            "sha256",
            "unit",
            "reference_year",
            "geo",
            "dimensions",
            "conversions",
        )
        for key in required:
            if key not in entry:
                raise ValueError(f"manifest extract missing field {key!r}")
        extract_id = entry["id"]
        if extract_id in entries:
            raise ValueError(f"duplicate manifest extract id {extract_id!r}")
        if not entry["citation"].strip() or not entry["url"].strip():
            raise ValueError(f"manifest extract {extract_id!r} lacks citation or url")
        if not entry["fetch_date"].strip():
            raise ValueError(f"manifest extract {extract_id!r} lacks fetch_date")
        extract_path = (root / entry["path"]).resolve()
        if not extract_path.exists():
            raise FileNotFoundError(f"stored extract missing: {extract_path}")
        raw = extract_path.read_bytes()
        actual_hash = _sha256_bytes(raw)
        if actual_hash != entry["sha256"]:
            raise ValueError(
                f"SHA-256 mismatch for extract {extract_id!r}: "
                f"manifest {entry['sha256']} != stored {actual_hash}"
            )
        extract = json.loads(raw.decode("utf-8"))
        ext_dims = extract.get("dimension", {})
        if set(ext_dims) != set(extract.get("id", [])):
            raise ValueError(f"extract {extract_id!r} dimension metadata inconsistent")
        for dim_name, codes in entry["dimensions"].items():
            if dim_name not in ext_dims:
                raise ValueError(
                    f"manifest dimension {dim_name!r} not in extract {extract_id!r}"
                )
            category_index = ext_dims[dim_name]["category"]["index"]
            ordered = [
                code
                for code, _ in sorted(category_index.items(), key=lambda item: item[1])
            ]
            if list(codes) != ordered:
                raise ValueError(
                    f"manifest dimensions for {extract_id!r}.{dim_name} differ from extract"
                )
        unit_index = ext_dims.get("unit", {}).get("category", {}).get("index", {})
        if list(unit_index) != [entry["unit"]]:
            raise ValueError(
                f"manifest unit for {extract_id!r} does not match extract unit"
            )
        record = dict(entry)
        record["resolved_path"] = str(extract_path)
        entries[extract_id] = record
        extracts[extract_id] = extract
    return manifest, entries, extracts


def _flat_index(extract: dict[str, Any], filters: dict[str, str]) -> int:
    dims = list(extract["id"])
    sizes = list(extract["size"])
    if set(filters) != set(dims):
        raise ValueError(
            f"filters must name every dimension {dims}, got {sorted(filters)}"
        )
    flat = 0
    for dim_name, size in zip(dims, sizes):
        category_index = extract["dimension"][dim_name]["category"]["index"]
        code = filters[dim_name]
        if code not in category_index:
            raise ValueError(
                f"filter code {code!r} not in dimension {dim_name!r} of {extract['extension'].get('id')}"
            )
        index = category_index[code]
        if index < 0 or index >= size:
            raise ValueError(f"flat index for dimension {dim_name!r} out of range")
        flat = flat * size + index
    return flat


def _resolve_cell(extract: dict[str, Any], filters: dict[str, str]) -> float:
    flat = _flat_index(extract, filters)
    values = extract.get("value", {})
    key = str(flat)
    if key not in values:
        dataset = extract.get("extension", {}).get("id", "unknown")
        raise MissingCellError(
            f"absent cell in {dataset}: filters={filters!r} flat_index={flat}"
        )
    return float(values[key])


def _json_equal(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    return left == right


def _type_matches(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    raise ValueError(f"unsupported JSON schema type {expected!r}")


def _resolve_ref(ref: str, root: dict[str, Any]) -> dict[str, Any]:
    if not ref.startswith("#/"):
        raise ValueError(f"only local schema refs are supported, got {ref!r}")
    node: Any = root
    for part in ref[2:].split("/"):
        if part not in node:
            raise ValueError(f"unresolved schema ref {ref!r}")
        node = node[part]
    return node


def _validate_schema_node(
    value: Any, schema: dict[str, Any], root: dict[str, Any], path: str
) -> None:
    if "$ref" in schema:
        _validate_schema_node(value, _resolve_ref(schema["$ref"], root), root, path)
    if "type" in schema:
        expected = schema["type"]
        types = expected if isinstance(expected, list) else [expected]
        if not any(_type_matches(value, item) for item in types):
            raise ValueError(f"{path}: expected type {expected!r}")
    if "const" in schema and not _json_equal(value, schema["const"]):
        raise ValueError(f"{path}: expected const {schema['const']!r}")
    if "enum" in schema:
        if not any(_json_equal(value, option) for option in schema["enum"]):
            raise ValueError(f"{path}: value {value!r} not in enum")
    if "allOf" in schema:
        for sub in schema["allOf"]:
            _validate_schema_node(value, sub, root, path)
    if "anyOf" in schema:
        if not any(_schema_matches(value, sub, root, path) for sub in schema["anyOf"]):
            raise ValueError(f"{path}: value does not match anyOf")
    if "oneOf" in schema:
        matches = sum(
            1 for sub in schema["oneOf"] if _schema_matches(value, sub, root, path)
        )
        if matches != 1:
            raise ValueError(f"{path}: value matches {matches} oneOf branches, expected 1")
    if "not" in schema:
        if _schema_matches(value, schema["not"], root, path):
            raise ValueError(f"{path}: value matches forbidden schema")

    if isinstance(value, dict):
        if "minProperties" in schema and len(value) < schema["minProperties"]:
            raise ValueError(f"{path}: too few properties")
        if "maxProperties" in schema and len(value) > schema["maxProperties"]:
            raise ValueError(f"{path}: too many properties")
        if "required" in schema:
            for key in schema["required"]:
                if key not in value:
                    raise ValueError(f"{path}: missing required property {key!r}")
        properties = schema.get("properties", {})
        for key, item in value.items():
            child_path = f"{path}.{key}"
            if "propertyNames" in schema:
                _validate_schema_node(key, schema["propertyNames"], root, child_path)
            if key in properties:
                _validate_schema_node(item, properties[key], root, child_path)
            else:
                additional = schema.get("additionalProperties", True)
                if additional is False:
                    raise ValueError(f"{path}: unexpected property {key!r}")
                if isinstance(additional, dict):
                    _validate_schema_node(item, additional, root, child_path)

    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            raise ValueError(f"{path}: too few items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            raise ValueError(f"{path}: too many items")
        if "items" in schema:
            for index, item in enumerate(value):
                _validate_schema_node(item, schema["items"], root, f"{path}[{index}]")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            raise ValueError(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            raise ValueError(f"{path}: above maximum {schema['maximum']}")
        if "exclusiveMinimum" in schema and not value > schema["exclusiveMinimum"]:
            raise ValueError(f"{path}: not above exclusiveMinimum")
        if "exclusiveMaximum" in schema and not value < schema["exclusiveMaximum"]:
            raise ValueError(f"{path}: not below exclusiveMaximum")

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            raise ValueError(f"{path}: string shorter than minLength")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            raise ValueError(f"{path}: string longer than maxLength")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            raise ValueError(f"{path}: string does not match pattern")


def _schema_matches(
    value: Any, schema: dict[str, Any], root: dict[str, Any], path: str
) -> bool:
    try:
        _validate_schema_node(value, schema, root, path)
    except ValueError:
        return False
    return True


def _validate_schema(instance: Any, schema: dict[str, Any]) -> None:
    _validate_schema_node(instance, schema, schema, "$")


def _iter_quantities(obj: Any, path: tuple[str, ...] = ()):
    if isinstance(obj, dict):
        if path and path[0] == "scenario_labels":
            return
        if "unit" in obj and ("source" in obj or "scenario" in obj):
            yield ".".join(path), obj
            return
        for key, value in obj.items():
            yield from _iter_quantities(value, path + (str(key),))
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            yield from _iter_quantities(value, path + (str(index),))


def _lookup_dotted(root: Any, dotted: str) -> Any:
    node = root
    for part in dotted.split("."):
        if isinstance(node, dict) and part in node:
            node = node[part]
        elif isinstance(node, list) and part.isdigit() and int(part) < len(node):
            node = node[int(part)]
        else:
            raise KeyError(dotted)
    return node


def _range_values(qty: dict[str, Any]) -> dict[str, float]:
    rng = qty["scenario"]["range"]
    return {key: float(rng[key]) for key in ("low", "base", "high")}


def _validate_quantity(
    path: str,
    qty: dict[str, Any],
    inventory: dict[str, Any],
    manifest: dict[str, Any],
    entries: dict[str, dict[str, Any]],
    extracts: dict[str, dict[str, Any]],
) -> float | None:
    if not isinstance(qty, dict):
        raise ValueError(f"{path}: quantity must be an object")
    unit = qty.get("unit")
    if unit not in UNITS:
        raise ValueError(f"{path}: unit {unit!r} is outside the physical vocabulary")
    has_source = "source" in qty
    has_scenario = "scenario" in qty
    if has_source == has_scenario:
        raise ValueError(f"{path}: quantity must carry exactly one of source or scenario")
    labels = inventory.get("scenario_labels", {})
    if has_source:
        src = qty["source"]
        extract_id = src.get("extract")
        if extract_id not in entries:
            raise ValueError(f"{path}: unknown extract {extract_id!r}")
        entry = entries[extract_id]
        if src.get("dataset") != entry["dataset"]:
            raise ValueError(f"{path}: dataset does not match manifest entry")
        filters = src.get("filters")
        if not isinstance(filters, dict) or not filters:
            raise ValueError(f"{path}: source filters must be a non-empty object")
        if src.get("source_unit") != filters.get("unit"):
            raise ValueError(f"{path}: source_unit does not match filter unit")
        if src.get("source_unit") != entry["unit"]:
            raise ValueError(f"{path}: source_unit does not match manifest unit")
        scale = src.get("scale")
        if not isinstance(scale, (int, float)) or isinstance(scale, bool) or scale <= 0:
            raise ValueError(f"{path}: source scale must be positive")
        divisor = src.get("month_divisor")
        if divisor not in (1, 12):
            raise ValueError(f"{path}: month_divisor must be 1 or 12")
        base_unit = "t" if src["source_unit"] == "THS_T" else "TJ"
        period_unit = "month" if divisor == 12 else "year"
        expected_unit = f"{base_unit}/{period_unit}"
        if unit != expected_unit:
            raise ValueError(
                f"{path}: unit {unit!r} does not match declared source conversion {expected_unit!r}"
            )
        raw = _resolve_cell(extracts[extract_id], filters)
        return raw * float(scale) / float(divisor)
    sc = qty["scenario"]
    label = sc.get("label")
    if label not in labels:
        raise ValueError(f"{path}: scenario label {label!r} is not registered")
    rationale = sc.get("rationale", "")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError(f"{path}: scenario rationale must be non-empty")
    if labels[label].get("unit") != unit:
        raise ValueError(f"{path}: label registry unit does not match quantity unit")
    values = _range_values(qty)
    if not (values["low"] <= values["base"] <= values["high"]):
        raise ValueError(f"{path}: scenario range must satisfy low <= base <= high")
    if "derived_from" in qty:
        refs = qty["derived_from"]
        if not isinstance(refs, list) or not refs:
            raise ValueError(f"{path}: derived_from must be a non-empty list")
        for ref in refs:
            try:
                target = _lookup_dotted(inventory, ref)
            except KeyError as exc:
                raise ValueError(f"{path}: unresolved derived_from {ref!r}") from exc
            if not isinstance(target, dict) or "unit" not in target:
                raise ValueError(f"{path}: derived_from {ref!r} is not a quantity")
    return None


def _validate_inventory(
    inventory: dict[str, Any],
    context: tuple[dict[str, Any], dict[str, dict[str, Any]], dict[str, dict[str, Any]]] | None = None,
) -> None:
    schema = _read_json(SCHEMA_PATH)
    _validate_schema(inventory, schema)
    if context is None:
        context = _bound_context(inventory)
    manifest, entries, extracts = context

    for key in (
        "schema_version",
        "period",
        "reference_year",
        "geography",
        "grades",
        "activities",
        "parameters",
        "scenario_labels",
        "scenarios",
    ):
        if key not in inventory:
            raise ValueError(f"inventory missing top-level key {key!r}")

    labels = inventory["scenario_labels"]
    for label, meta in labels.items():
        if meta["unit"] not in UNITS:
            raise ValueError(f"scenario label {label!r} has invalid unit")
        if not str(meta.get("rationale", "")).strip():
            raise ValueError(f"scenario label {label!r} lacks rationale")
        if not isinstance(meta.get("adjusts_sourced_quantity"), bool):
            raise ValueError(f"scenario label {label!r} lacks adjustment flag")

    grades = inventory["grades"]
    grade_ids = tuple(item["id"] for item in grades)
    if grade_ids != PRODUCTS:
        raise ValueError(f"grades must be ordered {PRODUCTS}, got {grade_ids}")
    for grade in grades:
        if grade["id"] == "printed_products":
            if grade["prod_wd"] is not None or grade["flows"] is not None:
                raise ValueError("printed_products is scenario-only and has no sourced flows")
        else:
            if grade["prod_wd"] != grade["id"]:
                raise ValueError(f"grade {grade['id']!r} prod_wd mismatch")
            if set(grade["flows"]) != {"production", "imports", "exports"}:
                raise ValueError(f"grade {grade['id']!r} lacks required flows")

    activities = inventory["activities"]
    activity_ids = tuple(item["id"] for item in activities)
    if activity_ids != ACTIVITIES:
        raise ValueError(f"activities must be ordered {ACTIVITIES}, got {activity_ids}")
    for activity in activities:
        aid = activity["id"]
        if activity["output_product"] != ACTIVITY_OUTPUT[aid]:
            raise ValueError(f"activity {aid!r} has unexpected output_product")
        if activity["primary"] != (aid in PRIMARY_ACTIVITIES):
            raise ValueError(f"activity {aid!r} has unexpected primary flag")

    used_labels: set[str] = set()
    resolved_values: dict[str, float] = {}
    for path, qty in _iter_quantities(inventory):
        value = _validate_quantity(
            path, qty, inventory, manifest, entries, extracts
        )
        if "scenario" in qty:
            used_labels.add(qty["scenario"]["label"])
        elif value is not None:
            resolved_values[path] = value
    missing_labels = used_labels - set(labels)
    if missing_labels:
        raise ValueError(f"unregistered scenario labels used: {sorted(missing_labels)}")

    params = inventory["parameters"]
    for path in (
        "parameters.inventory_coverage_days",
        "parameters.imports_arriving_share",
        "parameters.export_commitment_share",
        "parameters.delivery_commitments_share",
    ):
        for grade in SOURCED_GRADES:
            qty = _lookup_dotted(inventory, f"{path}.{grade}")
            low, base, high = (_range_values(qty)[k] for k in ("low", "base", "high"))
            if path.endswith("inventory_coverage_days"):
                if low < 0 or base <= 0:
                    raise ValueError(f"{path}.{grade}: coverage range invalid")
            elif path.endswith("imports_arriving_share"):
                if not (0 <= low <= base <= high <= 1.5):
                    raise ValueError(f"{path}.{grade}: import share outside 0..1.5")
            elif path.endswith("export_commitment_share"):
                if not (0 <= low <= base <= high <= 1):
                    raise ValueError(f"{path}.{grade}: export share outside 0..1")
            else:
                if not (0 <= low <= base <= high <= 1) or base <= 0:
                    raise ValueError(f"{path}.{grade}: delivery share outside 0..1")

    for aid in CONVERTING_ACTIVITIES:
        qty = _lookup_dotted(inventory, f"parameters.loss_waste_share.{aid}")
        low, base, high = (_range_values(qty)[k] for k in ("low", "base", "high"))
        if not (0 <= low <= base <= high <= 0.15):
            raise ValueError(f"loss_waste_share.{aid}: outside 0..0.15")
        recipe = _lookup_dotted(inventory, f"parameters.recipe_shares.{aid}")
        for fibre in FIBRES:
            qty = recipe[fibre]
            low, base, high = (_range_values(qty)[k] for k in ("low", "base", "high"))
            if not (0 <= low <= base <= high <= 1):
                raise ValueError(f"recipe_shares.{aid}.{fibre}: share outside 0..1")
        base_total = sum(_range_values(recipe[fibre])["base"] for fibre in FIBRES)
        if abs(base_total - 1.0) > 1e-9:
            raise ValueError(
                f"recipe_shares.{aid} base shares sum to {base_total}, expected 1"
            )

    printing_input = inventory["parameters"]["printing_paper_input"]
    if _range_values(printing_input)["low"] < 1.0:
        raise ValueError("printing_paper_input must be at least 1 t/t")
    printing_output = inventory["parameters"]["printing_baseline_output"]
    if _range_values(printing_output)["base"] <= 0:
        raise ValueError("printing_baseline_output base must be positive")

    for aid in ACTIVITIES:
        qty = _lookup_dotted(inventory, f"parameters.energy_allocation_shares.{aid}")
        low, base, high = (_range_values(qty)[k] for k in ("low", "base", "high"))
        if not (0 <= low <= base <= high <= 1):
            raise ValueError(f"energy_allocation_shares.{aid}: share outside 0..1")
    base_total = sum(
        _range_values(
            _lookup_dotted(
                inventory, f"parameters.energy_allocation_shares.{aid}"
            )
        )["base"]
        for aid in ACTIVITIES
    )
    if abs(base_total - 1.0) > 1e-9:
        raise ValueError(
            f"energy_allocation_shares base shares sum to {base_total}, expected 1"
        )

    energy_total = resolved_values.get("parameters.energy_total")
    if energy_total is None or energy_total <= 0:
        raise ValueError("energy_total must resolve to a positive sourced value")

    availability = inventory["parameters"]["energy_available_share"]
    low, base, high = (_range_values(availability)[k] for k in ("low", "base", "high"))
    if not (0 < low <= base <= high) or abs(base - 1.0) > 1e-12:
        raise ValueError("energy_available_share must be positive with baseline 1.0")
    for label, meta in labels.items():
        if meta["unit"] not in UNITS:
            raise ValueError(f"scenario label {label!r} unit invalid")

    baseline_output_month: dict[str, float] = {}
    grade_positions = {grade["id"]: index for index, grade in enumerate(grades)}
    for aid in ACTIVITIES:
        product = ACTIVITY_OUTPUT[aid]
        if product == "printed_products":
            baseline_output_month[aid] = _range_values(printing_output)["base"]
        else:
            grade_index = grade_positions[product]
            flow = grades[grade_index]["flows"]["production"]
            annual = resolved_values[
                f"grades.{grade_index}.flows.production"
            ]
            if flow["unit"] != "t/year":
                raise ValueError(f"grade {product} production must be t/year")
            baseline_output_month[aid] = annual / 12.0

    activity_by_id = {activity["id"]: activity for activity in activities}
    for aid in ACTIVITIES:
        out_qty = activity_by_id[aid]["output_per_activity_unit"]
        for level in ("low", "base", "high"):
            if abs(_range_values(out_qty)[level] - 1.0) > 1e-12:
                raise ValueError(f"activity {aid} output_per_activity_unit must be 1")
        cap = inventory["parameters"]["capacity"][aid]
        low, base, high = (_range_values(cap)[k] for k in ("low", "base", "high"))
        if low <= 0 or base < baseline_output_month[aid] - 1e-9:
            raise ValueError(
                f"capacity.{aid}: base {base} below baseline output {baseline_output_month[aid]}"
            )

    substitution = inventory["parameters"]["substitution"]
    seen_sub_ids: set[str] = set()
    for entry in substitution:
        sid = entry["id"]
        if sid in seen_sub_ids:
            raise ValueError(f"duplicate substitution id {sid!r}")
        seen_sub_ids.add(sid)
        if entry["activity"] not in CONVERTING_ACTIVITIES:
            raise ValueError(f"substitution {sid!r} activity cannot convert fibre")
        if entry["from_input"] == entry["to_input"]:
            raise ValueError(f"substitution {sid!r} from_input equals to_input")
        if entry["label"] != "substitution":
            raise ValueError(f"substitution {sid!r} label must be 'substitution'")
        share_qty = entry["share_of_fibre"]
        if share_qty["scenario"]["label"] != "substitution":
            raise ValueError(f"substitution {sid!r} share label mismatch")
        low, base, high = (_range_values(share_qty)[k] for k in ("low", "base", "high"))
        if not (0 <= low <= base <= high <= 0.6):
            raise ValueError(f"substitution {sid!r} share outside 0..0.6")
        recipe = _lookup_dotted(
            inventory, f"parameters.recipe_shares.{entry['activity']}"
        )
        min_from = min(
            _range_values(recipe[entry["from_input"]])[level]
            for level in ("low", "base", "high")
        )
        if high > min_from + 1e-12:
            raise ValueError(
                f"substitution {sid!r} exceeds available {entry['from_input']} recipe share"
            )
        for level in ("low", "base", "high"):
            value = _range_values(share_qty)[level]
            from_share = _range_values(recipe[entry["from_input"]])[level]
            to_share = _range_values(recipe[entry["to_input"]])[level]
            if from_share - value < -1e-12 or from_share - value > 1.0 + 1e-12:
                raise ValueError(f"substitution {sid!r} leaves from_input outside [0,1]")
            if to_share + value > 1.0 + 1e-12:
                raise ValueError(f"substitution {sid!r} pushes to_input above 1")

    scenarios = inventory["scenarios"]
    if "baseline" not in scenarios:
        raise ValueError("scenarios must include baseline")
    baseline_map = scenarios["baseline"]
    if set(baseline_map) != set(labels) or any(
        value != "base" for value in baseline_map.values()
    ):
        raise ValueError("baseline scenario must map every registered label to 'base'")
    for name, mapping in scenarios.items():
        for label, selection in mapping.items():
            if label not in labels:
                raise ValueError(f"scenario {name!r} references unregistered label {label!r}")
            if isinstance(selection, str):
                if selection not in ("low", "base", "high"):
                    raise ValueError(
                        f"scenario {name!r} label {label!r} has bad selection {selection!r}"
                    )
            elif isinstance(selection, (int, float)) and not isinstance(selection, bool):
                for qty in inventory_quantities_for_label(inventory, label):
                    values = _range_values(qty)
                    if not (values["low"] <= float(selection) <= values["high"]):
                        raise ValueError(
                            f"scenario {name!r} label {label!r} fixed factor {selection} outside range"
                        )
            else:
                raise ValueError(
                    f"scenario {name!r} label {label!r} has invalid selection"
                )


def inventory_quantities_for_label(
    inventory: dict[str, Any], label: str
) -> list[dict[str, Any]]:
    return [
        qty
        for _, qty in _iter_quantities(inventory)
        if "scenario" in qty and qty["scenario"]["label"] == label
    ]


def load_inventory(path: str | Path | None = None) -> dict[str, Any]:
    inventory_path = Path(path).resolve() if path is not None else INVENTORY_PATH
    if path is not None:
        candidate = inventory_path.parent / "manifest.json"
        manifest_path = candidate if candidate.exists() else MANIFEST_PATH
    else:
        manifest_path = MANIFEST_PATH
    context = _load_manifest(manifest_path)
    inventory = _read_json(inventory_path)
    _validate_inventory(inventory, context)
    bound = _Inventory(inventory)
    bound._manifest_context = context
    return bound


def scenario_names(inventory: dict[str, Any]) -> list[str]:
    names = list(inventory["scenarios"].keys())
    if "baseline" not in names:
        raise ValueError("inventory scenarios lack baseline")
    return names


def _select_quantity(
    qty: dict[str, Any],
    scenario_map: dict[str, Any],
    context: tuple[dict[str, Any], dict[str, dict[str, Any]], dict[str, dict[str, Any]]],
) -> dict[str, Any]:
    manifest, entries, extracts = context
    unit = qty["unit"]
    if "source" in qty:
        src = qty["source"]
        entry = entries[src["extract"]]
        raw = _resolve_cell(extracts[src["extract"]], src["filters"])
        value = raw * float(src["scale"]) / float(src["month_divisor"])
        provenance = {
            "type": "source",
            "extract": src["extract"],
            "dataset": src["dataset"],
            "filters": dict(src["filters"]),
            "source_unit": src["source_unit"],
            "scale": src["scale"],
            "month_divisor": src["month_divisor"],
            "citation": entry["citation"],
            "url": entry["url"],
            "fetch_date": entry["fetch_date"],
            "sha256": entry["sha256"],
        }
        return {"value": float(value), "unit": unit, "provenance": provenance}
    sc = qty["scenario"]
    label = sc["label"]
    selection = scenario_map.get(label, "base")
    values = _range_values(qty)
    if isinstance(selection, str):
        if selection not in ("low", "base", "high"):
            raise ValueError(f"invalid selection {selection!r} for label {label!r}")
        chosen = values[selection]
        selection_record: Any = selection
    elif isinstance(selection, (int, float)) and not isinstance(selection, bool):
        chosen = float(selection)
        if not (values["low"] <= chosen <= values["high"]):
            raise ValueError(
                f"fixed factor {chosen} for label {label!r} outside range "
                f"[{values['low']}, {values['high']}]"
            )
        selection_record = chosen
    else:
        raise ValueError(f"invalid selection {selection!r} for label {label!r}")
    provenance = {
        "type": "scenario",
        "label": label,
        "selection": selection_record,
        "range": values,
        "rationale": sc["rationale"],
    }
    if "derived_from" in qty:
        provenance["derived_from"] = list(qty["derived_from"])
    return {"value": float(chosen), "unit": unit, "provenance": provenance}


def select_scenario(
    inventory: dict[str, Any], name: str = "baseline"
) -> dict[str, dict[str, Any]]:
    scenarios = inventory["scenarios"]
    if name not in scenarios:
        raise ValueError(f"unknown scenario {name!r}; available: {sorted(scenarios)}")
    if name not in SCENARIO_NAMES:
        raise ValueError(f"scenario {name!r} is not in SCENARIO_NAMES")
    scenario_map = scenarios[name]
    context = _bound_context(inventory)
    resolved: dict[str, dict[str, Any]] = {}

    for grade in inventory["grades"]:
        gid = grade["id"]
        if grade["flows"] is None:
            continue
        for flow in ("production", "imports", "exports"):
            key = f"grades.{gid}.flows.{flow}"
            resolved[key] = _select_quantity(
                grade["flows"][flow], scenario_map, context
            )

    for activity in inventory["activities"]:
        aid = activity["id"]
        key = f"activities.{aid}.output_per_activity_unit"
        resolved[key] = _select_quantity(
            activity["output_per_activity_unit"], scenario_map, context
        )

    params = inventory["parameters"]
    for param in (
        "inventory_coverage_days",
        "imports_arriving_share",
        "export_commitment_share",
        "delivery_commitments_share",
    ):
        for gid, qty in params[param].items():
            resolved[f"parameters.{param}.{gid}"] = _select_quantity(
                qty, scenario_map, context
            )
    for aid, qty in params["loss_waste_share"].items():
        resolved[f"parameters.loss_waste_share.{aid}"] = _select_quantity(
            qty, scenario_map, context
        )
    for aid, recipe in params["recipe_shares"].items():
        for fibre, qty in recipe.items():
            resolved[f"parameters.recipe_shares.{aid}.{fibre}"] = _select_quantity(
                qty, scenario_map, context
            )
    for param in (
        "printing_paper_input",
        "printing_baseline_output",
        "energy_total",
        "energy_available_share",
    ):
        resolved[f"parameters.{param}"] = _select_quantity(
            params[param], scenario_map, context
        )
    for aid, qty in params["energy_allocation_shares"].items():
        resolved[f"parameters.energy_allocation_shares.{aid}"] = _select_quantity(
            qty, scenario_map, context
        )
    for aid, qty in params["capacity"].items():
        resolved[f"parameters.capacity.{aid}"] = _select_quantity(
            qty, scenario_map, context
        )
    for entry in params["substitution"]:
        sid = entry["id"]
        resolved[f"parameters.substitution.{sid}.share_of_fibre"] = _select_quantity(
            entry["share_of_fibre"], scenario_map, context
        )

    for gid in SOURCED_GRADES:
        production_key = f"grades.{gid}.flows.production"
        imports_key = f"grades.{gid}.flows.imports"
        exports_key = f"grades.{gid}.flows.exports"
        coverage_key = f"parameters.inventory_coverage_days.{gid}"
        import_share_key = f"parameters.imports_arriving_share.{gid}"
        export_share_key = f"parameters.export_commitment_share.{gid}"
        delivery_share_key = f"parameters.delivery_commitments_share.{gid}"

        def add_monthly(
            quantity: str,
            value: float,
            derived_from: list[str],
            rationale: str,
        ) -> None:
            resolved[f"monthly.{gid}.{quantity}"] = {
                "value": float(value),
                "unit": "t/month",
                "provenance": {
                    "type": "derived",
                    "derived_from": derived_from,
                    "rationale": rationale,
                },
            }

        production = resolved[production_key]["value"]
        imports = resolved[imports_key]["value"]
        exports = resolved[exports_key]["value"]
        add_monthly(
            "production",
            production / 12.0,
            [production_key],
            "Annual sourced production divided by twelve for a uniform month.",
        )
        add_monthly(
            "imports",
            imports / 12.0,
            [imports_key],
            "Annual sourced imports divided by twelve for a uniform month.",
        )
        add_monthly(
            "exports",
            exports / 12.0,
            [exports_key],
            "Annual sourced exports divided by twelve for a uniform month.",
        )
        domestic_use = (production + imports - exports) / 12.0
        add_monthly(
            "domestic_use",
            domestic_use,
            [production_key, imports_key, exports_key],
            "Annual domestic supply P + I - E divided by twelve for a uniform month.",
        )
        add_monthly(
            "inventory_drawdown",
            resolved[coverage_key]["value"] * domestic_use / 30.0,
            [coverage_key, f"monthly.{gid}.domestic_use"],
            "Coverage days times monthly domestic use over a thirty-day month.",
        )
        add_monthly(
            "imports_arriving",
            resolved[import_share_key]["value"] * imports / 12.0,
            [import_share_key, imports_key],
            "Share of average monthly imports arriving within the month.",
        )
        add_monthly(
            "exports_committed",
            resolved[export_share_key]["value"] * exports / 12.0,
            [export_share_key, exports_key],
            "Share of average monthly exports already committed in the month.",
        )
        add_monthly(
            "delivery_commitments",
            resolved[delivery_share_key]["value"] * domestic_use,
            [delivery_share_key, f"monthly.{gid}.domestic_use"],
            "Share of monthly domestic use already committed to deliveries.",
        )
        add_monthly(
            "usable_supply",
            resolved[f"monthly.{gid}.imports_arriving"]["value"]
            + resolved[f"monthly.{gid}.inventory_drawdown"]["value"]
            - resolved[f"monthly.{gid}.exports_committed"]["value"]
            - resolved[f"monthly.{gid}.delivery_commitments"]["value"],
            [
                f"monthly.{gid}.imports_arriving",
                f"monthly.{gid}.inventory_drawdown",
                f"monthly.{gid}.exports_committed",
                f"monthly.{gid}.delivery_commitments",
            ],
            "Arriving imports plus inventory drawdown minus committed exports and deliveries.",
        )

    printing_output = resolved["parameters.printing_baseline_output"]["value"]
    total_year = resolved["parameters.energy_total"]["value"]
    for aid in ACTIVITIES:
        product = ACTIVITY_OUTPUT[aid]
        if product == "printed_products":
            output_month = printing_output
            derived_path = "parameters.printing_baseline_output"
        else:
            output_month = (
                resolved[f"grades.{product}.flows.production"]["value"] / 12.0
            )
            derived_path = f"grades.{product}.flows.production"
        share = resolved[f"parameters.energy_allocation_shares.{aid}"]["value"]
        intensity = share * (total_year / 12.0) / output_month
        resolved[f"energy_intensity.{aid}"] = {
            "value": float(intensity),
            "unit": "TJ/t",
            "provenance": {
                "type": "derived",
                "label": "energy_allocation",
                "derived_from": [
                    f"parameters.energy_allocation_shares.{aid}",
                    "parameters.energy_total",
                    derived_path,
                ],
                "rationale": "Allocated sector energy share times sourced monthly sector energy divided by baseline monthly output.",
            },
        }
    return resolved


def _activity_baseline_output_month(
    resolved: dict[str, dict[str, Any]], aid: str
) -> float:
    product = ACTIVITY_OUTPUT[aid]
    if product == "printed_products":
        return resolved["parameters.printing_baseline_output"]["value"]
    return resolved[f"grades.{product}.flows.production"]["value"] / 12.0


def build_system(
    inventory: dict[str, Any], scenario: str = "baseline"
) -> PhysicalSystem:
    selected = select_scenario(inventory, scenario)
    products = tuple(grade["id"] for grade in inventory["grades"])
    activities = tuple(activity["id"] for activity in inventory["activities"])
    if products != PRODUCTS or activities != ACTIVITIES:
        raise ValueError("inventory product or activity ordering is inconsistent")
    product_index = {name: index for index, name in enumerate(products)}
    activity_index = {name: index for index, name in enumerate(activities)}
    n_products = len(products)
    n_activities = len(activities)

    def value(key: str) -> float:
        return float(selected[key]["value"])

    def unit(key: str) -> str:
        return selected[key]["unit"]

    for key, expected in (
        ("parameters.printing_paper_input", "t/t"),
        ("parameters.printing_baseline_output", "t/month"),
        ("parameters.energy_total", "TJ/year"),
        ("parameters.energy_available_share", "share"),
    ):
        if unit(key) != expected:
            raise ValueError(f"{key} unit {unit(key)!r} expected {expected!r}")

    M = np.zeros((n_products, n_activities), dtype=np.float64)
    substitution = inventory["parameters"]["substitution"]
    printing_input = value("parameters.printing_paper_input")
    if printing_input < 1.0:
        raise ValueError("printing_paper_input must be at least 1 t/t")

    for aid in activities:
        col = activity_index[aid]
        output_product = ACTIVITY_OUTPUT[aid]
        output_row = product_index[output_product]
        output_per_unit = value(f"activities.{aid}.output_per_activity_unit")
        if output_per_unit <= 0:
            raise ValueError(f"activity {aid} output_per_activity_unit must be positive")
        if aid in PRIMARY_ACTIVITIES:
            M[output_row, col] = output_per_unit
        elif aid == "printing":
            M[output_row, col] = output_per_unit
            M[product_index["PP_GR"], col] = -printing_input
        else:
            M[output_row, col] = output_per_unit
            waste = value(f"parameters.loss_waste_share.{aid}")
            shares = {
                fibre: value(f"parameters.recipe_shares.{aid}.{fibre}")
                for fibre in FIBRES
            }
            for entry in substitution:
                if entry["activity"] != aid:
                    continue
                share = value(
                    f"parameters.substitution.{entry['id']}.share_of_fibre"
                )
                shares[entry["from_input"]] -= share
                shares[entry["to_input"]] += share
            if any(share < -1e-12 for share in shares.values()):
                raise ValueError(f"negative fibre share after substitution in {aid}")
            if abs(sum(shares.values()) - 1.0) > 1e-9:
                raise ValueError(f"fibre shares for {aid} do not sum to one")
            for fibre, share in shares.items():
                coefficient = share * (1.0 + waste) / output_per_unit
                M[product_index[fibre], col] = -coefficient

    u = np.zeros((n_products,), dtype=np.float64)
    f = np.zeros((n_products,), dtype=np.float64)
    printing_output = value("parameters.printing_baseline_output")
    for gid in SOURCED_GRADES:
        row = product_index[gid]
        if unit(f"grades.{gid}.flows.production") != "t/year":
            raise ValueError(f"grade {gid} production must be in t/year")
        for quantity in (
            "production",
            "imports",
            "exports",
            "domestic_use",
            "inventory_drawdown",
            "imports_arriving",
            "exports_committed",
            "delivery_commitments",
            "usable_supply",
        ):
            key = f"monthly.{gid}.{quantity}"
            if unit(key) != "t/month":
                raise ValueError(
                    f"{key} unit {unit(key)!r} expected 't/month'"
                )
        domestic_month = value(f"monthly.{gid}.domestic_use")
        u[row] = value(f"monthly.{gid}.usable_supply")
        if gid in ("PL", "PLO", "RCP"):
            f[row] = 0.0
        elif gid == "PP_GR":
            f[row] = domestic_month - printing_input * printing_output
        else:
            f[row] = domestic_month
        if f[row] < -1e-9:
            raise ValueError(f"negative final demand for {gid}: {f[row]}")
    f[product_index["printed_products"]] = printing_output

    resources = ("energy_tj",) + tuple(f"capacity:{aid}" for aid in activities)
    n_resources = len(resources)
    R = np.zeros((n_resources, n_activities), dtype=np.float64)
    b = np.zeros((n_resources,), dtype=np.float64)
    total_month = value("parameters.energy_total") / 12.0
    for aid in activities:
        col = activity_index[aid]
        R[0, col] = value(f"energy_intensity.{aid}")
        R[1 + col, col] = 1.0
        b[1 + col] = value(f"parameters.capacity.{aid}")
    b[0] = value("parameters.energy_available_share") * total_month
    if not np.all(np.isfinite(M)):
        raise ValueError("M contains non-finite values")
    if not np.all(b >= -1e-12):
        raise ValueError("b contains negative limits")
    if not np.all(f >= -1e-12):
        raise ValueError("f contains negative demands")

    return PhysicalSystem(
        scenario=scenario,
        period=inventory["period"],
        products=products,
        activities=activities,
        resources=resources,
        M=M,
        u=u,
        R=R,
        b=b,
        f=f,
    )


def _make_row(
    row_id: str,
    description: str,
    lhs: float,
    rhs: float,
    tolerance: float,
    passed: bool | None = None,
    inequality: bool = False,
) -> dict[str, Any]:
    lhs = float(lhs)
    rhs = float(rhs)
    residual = lhs - rhs
    if passed is None:
        if inequality:
            passed = residual >= -tolerance
        else:
            passed = abs(residual) <= tolerance
    return {
        "id": row_id,
        "description": description,
        "lhs": lhs,
        "rhs": rhs,
        "residual": residual,
        "tolerance": float(tolerance),
        "passed": bool(passed),
    }


def _check_balances(
    inventory: dict[str, Any],
    scenario: str,
    context: tuple[dict[str, Any], dict[str, dict[str, Any]], dict[str, dict[str, Any]]],
) -> list[dict[str, Any]]:
    manifest, entries, extracts = context
    selected = select_scenario(inventory, scenario)
    system = build_system(inventory, scenario)
    rows: list[dict[str, Any]] = []

    def value(key: str) -> float:
        return float(selected[key]["value"])

    # Equation 1: sourced annual grade balances and paper-grade hierarchy.
    for gid in SOURCED_GRADES:
        production = value(f"grades.{gid}.flows.production")
        imports = value(f"grades.{gid}.flows.imports")
        exports = value(f"grades.{gid}.flows.exports")
        rows.append(
            _make_row(
                f"grade_domestic_nonnegative.{gid}",
                "Annual grade supply P + I - E is nonnegative domestic use",
                production + imports - exports,
                0.0,
                1e-6,
                inequality=True,
            )
        )
    for flow, flow_label in (
        ("production", "production"),
        ("imports", "imports"),
        ("exports", "exports"),
    ):
        part = sum(
            value(f"grades.{gid}.flows.{flow}")
            for gid in ("PP_GR", "PP_HS", "PP_PK", "PP_O")
        )
        pp_value = _resolve_cell(
            extracts["for_pp"],
            {
                "freq": "A",
                "unit": "THS_T",
                "prod_wd": "PP",
                "stk_flow": {"production": "PRD", "imports": "IMP", "exports": "EXP"}[flow],
                "geo": "AT",
                "time": "2025",
            },
        ) * 1000.0
        tolerance = 1e-6 * max(1.0, abs(pp_value))
        rows.append(
            _make_row(
                f"grade_hierarchy.{flow}",
                f"Paper-grade {flow_label} of PP_GR, PP_HS, PP_PK, PP_O sums to parent PP",
                part,
                pp_value,
                tolerance,
            )
        )

    # Equation 2: sourced leaf fuel sum equals ENERGY TOTAL; sourced row resolves TOTAL.
    nrg = extracts["nrg_bal_c"]
    nrg_dims = list(nrg["id"])
    siec_index = nrg["dimension"]["siec"]["category"]["index"]
    siec_codes = [
        code for code, _ in sorted(siec_index.items(), key=lambda item: item[1])
    ]
    aggregate_indices = {siec_index[code] for code in ENERGY_SIEC_AGGREGATES}
    leaf_sum = 0.0
    for index, code in enumerate(siec_codes):
        if index in aggregate_indices:
            continue
        leaf_sum += float(nrg.get("value", {}).get(str(index), 0.0))
    total_energy = _resolve_cell(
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
    rows.append(
        _make_row(
            "energy_leaf_sum",
            "Sum of leaf SIEC fuel cells equals TOTAL for FC_IND_PPP_E within 0.01 TJ",
            leaf_sum,
            total_energy,
            0.01,
        )
    )
    sourced_energy = value("parameters.energy_total")
    rows.append(
        _make_row(
            "energy_total_source",
            "Sourced energy_total row resolves to the stored extract TOTAL cell",
            sourced_energy,
            total_energy,
            1e-9 * max(1.0, abs(total_energy)),
        )
    )

    # Baseline activity outputs for equation 4 and closure.
    activity_outputs = {
        aid: _activity_baseline_output_month(selected, aid) for aid in ACTIVITIES
    }

    # Equation 3: activity mass conservation.
    for aid in ACTIVITIES:
        col = ACTIVITIES.index(aid)
        output_row = PRODUCTS.index(ACTIVITY_OUTPUT[aid])
        output_per_unit = value(f"activities.{aid}.output_per_activity_unit")
        if aid in PRIMARY_ACTIVITIES:
            column_sum = float(np.sum(system.M[:, col]))
            rows.append(
                _make_row(
                    f"mass.{aid}",
                    "Primary activity yields one tonne output per activity unit with no inputs or loss",
                    column_sum,
                    output_per_unit,
                    1e-9,
                    passed=(
                        abs(column_sum - output_per_unit) <= 1e-9
                        and abs(system.M[output_row, col] - output_per_unit) <= 1e-9
                    ),
                )
            )
        elif aid == "printing":
            printing_input = value("parameters.printing_paper_input")
            loss = printing_input - 1.0
            column_with_loss = float(np.sum(system.M[:, col])) + loss
            rows.append(
                _make_row(
                    f"mass.{aid}",
                    "Printing column sum plus spoilage loss equals zero",
                    column_with_loss,
                    0.0,
                    1e-9,
                )
            )
        else:
            waste = value(f"parameters.loss_waste_share.{aid}")
            column_with_loss = float(np.sum(system.M[:, col])) + waste
            rows.append(
                _make_row(
                    f"mass.{aid}",
                    "Converting column sum plus material loss equals zero",
                    column_with_loss,
                    0.0,
                    1e-9,
                )
            )

    # Equation 4: monthly supply-use balance for every product.
    printed_row = PRODUCTS.index("printed_products")
    rows.append(
        _make_row(
            "printed_interface.final_demand",
            "Printed-products final demand equals the scenario printing output parameter",
            float(system.f[printed_row]),
            value("parameters.printing_baseline_output"),
            1e-6,
        )
    )
    rows.append(
        _make_row(
            "printed_interface.usable_supply",
            "Printed-products usable supply is zero because it is scenario-only",
            float(system.u[printed_row]),
            0.0,
            1e-6,
        )
    )
    for product in PRODUCTS:
        row_index = PRODUCTS.index(product)
        if product == "printed_products":
            continue
        for quantity in (
            "production",
            "imports_arriving",
            "inventory_drawdown",
            "exports_committed",
            "delivery_commitments",
        ):
            key = f"monthly.{product}.{quantity}"
            if selected[key]["unit"] != "t/month":
                raise ValueError(
                    f"{key} unit {selected[key]['unit']!r} expected 't/month'"
                )
        production_month = value(f"monthly.{product}.production")
        imports_arriving = value(f"monthly.{product}.imports_arriving")
        inventory_drawdown = value(f"monthly.{product}.inventory_drawdown")
        exports_month = value(f"monthly.{product}.exports_committed")
        delivery_commitments = value(f"monthly.{product}.delivery_commitments")
        intermediate = 0.0
        for aid in ACTIVITIES:
            coefficient = min(float(system.M[row_index, ACTIVITIES.index(aid)]), 0.0)
            intermediate += -coefficient * activity_outputs[aid]
        final_demand = float(system.f[row_index])
        lhs = production_month + imports_arriving + inventory_drawdown
        rhs = (
            exports_month
            + delivery_commitments
            + intermediate
            + final_demand
        )
        rows.append(
            _make_row(
                f"monthly_balance.{product}",
                "Monthly supply P/12 + arriving imports + inventory drawdown covers exports, commitments, intermediate use and final demand",
                lhs,
                rhs,
                1e-6,
                inequality=True,
            )
        )

    # Equation 5: energy allocation closure.
    share_sum = sum(
        value(f"parameters.energy_allocation_shares.{aid}")
        for aid in ACTIVITIES
    )
    rows.append(
        _make_row(
            "energy_shares_sum",
            "Activity energy allocation shares sum to one",
            share_sum,
            1.0,
            1e-9,
        )
    )
    allocated_energy = sum(
        float(system.R[0, col]) * activity_outputs[aid]
        for col, aid in enumerate(ACTIVITIES)
    )
    total_month = value("parameters.energy_total") / 12.0
    rows.append(
        _make_row(
            "energy_allocation_closure",
            "Energy intensities times baseline activity outputs equal monthly sector energy",
            allocated_energy,
            total_month,
            1e-9 * max(1.0, abs(total_month)),
        )
    )
    energy_limit = value("parameters.energy_available_share") * total_month
    rows.append(
        _make_row(
            "energy_limit",
            "Energy resource limit equals availability share times monthly sourced energy",
            float(system.b[0]),
            energy_limit,
            1e-9 * max(1.0, abs(energy_limit)),
        )
    )

    # Equation 6: substitution conservation.
    for entry in inventory["parameters"]["substitution"]:
        sid = entry["id"]
        aid = entry["activity"]
        recipe = {
            fibre: value(f"parameters.recipe_shares.{aid}.{fibre}")
            for fibre in FIBRES
        }
        share = value(f"parameters.substitution.{sid}.share_of_fibre")
        modified = dict(recipe)
        modified[entry["from_input"]] -= share
        modified[entry["to_input"]] += share
        total = sum(modified.values())
        bounds_ok = all(-1e-12 <= item <= 1.0 + 1e-12 for item in modified.values())
        rows.append(
            _make_row(
                f"substitution.{sid}",
                "Applying substitution preserves recipe sum one and keeps every share in [0,1]",
                total,
                1.0,
                1e-9,
                passed=(abs(total - 1.0) <= 1e-9 and bounds_ok),
            )
        )

    # Shape, dtype, finiteness, identity and unit invariants.
    n_products = len(PRODUCTS)
    n_activities = len(ACTIVITIES)
    shape_ok = (
        system.M.shape == (n_products, n_activities)
        and system.u.shape == (n_products,)
        and system.R.shape == (1 + n_activities, n_activities)
        and system.b.shape == (1 + n_activities,)
        and system.f.shape == (n_products,)
    )
    rows.append(
        _make_row(
            "shape.arrays",
            "M, u, R, b, f have the documented dimensions",
            0.0,
            0.0,
            0.0,
            passed=shape_ok,
        )
    )
    dtype_ok = all(
        array.dtype == np.float64
        for array in (system.M, system.u, system.R, system.b, system.f)
    )
    rows.append(
        _make_row(
            "dtype.arrays",
            "M, u, R, b, f are finite float64 arrays",
            0.0,
            0.0,
            0.0,
            passed=dtype_ok
            and all(
                np.all(np.isfinite(array))
                for array in (system.M, system.u, system.R, system.b, system.f)
            ),
        )
    )
    rows.append(
        _make_row(
            "bounds.b",
            "All resource limits b are nonnegative",
            0.0,
            float(np.min(system.b)),
            0.0,
            passed=bool(np.all(system.b >= -1e-12)),
        )
    )
    rows.append(
        _make_row(
            "bounds.f",
            "All baseline monthly demand entries f are nonnegative",
            0.0,
            float(np.min(system.f)),
            0.0,
            passed=bool(np.all(system.f >= -1e-12)),
        )
    )
    resources_ok = system.resources == ("energy_tj",) + tuple(
        f"capacity:{aid}" for aid in ACTIVITIES
    )
    rows.append(
        _make_row(
            "resource.names",
            "Resource rows are energy_tj followed by capacity rows in activity order",
            0.0,
            0.0,
            0.0,
            passed=resources_ok,
        )
    )
    identity_residual = 0.0
    for col in range(n_activities):
        for r in range(1, 1 + n_activities):
            expected = 1.0 if r == 1 + col else 0.0
            identity_residual = max(
                identity_residual, abs(float(system.R[r, col]) - expected)
            )
    rows.append(
        _make_row(
            "resource.capacity_identity",
            "Capacity rows of R form the identity matrix",
            0.0,
            0.0,
            identity_residual,
            passed=identity_residual <= 1e-12,
        )
    )
    output_residual = 0.0
    for aid in ACTIVITIES:
        row = PRODUCTS.index(ACTIVITY_OUTPUT[aid])
        col = ACTIVITIES.index(aid)
        expected = value(f"activities.{aid}.output_per_activity_unit")
        output_residual = max(
            output_residual, abs(float(system.M[row, col]) - expected)
        )
    rows.append(
        _make_row(
            "activity.output_coefficients",
            "Each activity column carries its declared output coefficient",
            0.0,
            0.0,
            output_residual,
            passed=output_residual <= 1e-12,
        )
    )
    return rows


def check_balances(
    inventory: dict[str, Any] | None = None, scenario: str = "baseline"
) -> list[dict[str, Any]]:
    if inventory is None:
        inventory = load_inventory()
    if not isinstance(inventory, dict):
        raise TypeError("inventory must be a mapping")
    context = _bound_context(inventory)
    _validate_inventory(inventory, context)
    if scenario not in inventory["scenarios"]:
        raise ValueError(f"unknown scenario {scenario!r}")
    return _check_balances(inventory, scenario, context)


def _main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Resolve and check the Austrian paper and printing physical inventory."
    )
    parser.add_argument("--scenario", default="baseline")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)
    inventory = load_inventory()
    if args.check:
        rows = check_balances(inventory, args.scenario)
        failures = [row for row in rows if not row["passed"]]
        for row in failures:
            print(
                f"FAIL {row['id']}: lhs={row['lhs']:.6g} rhs={row['rhs']:.6g} "
                f"residual={row['residual']:.6g} tolerance={row['tolerance']:.6g}"
            )
        print(
            f"{len(rows) - len(failures)}/{len(rows)} balance checks passed "
            f"for scenario {args.scenario}"
        )
        return 0 if not failures else 1
    print("scenarios:", ", ".join(scenario_names(inventory)))
    system = build_system(inventory, args.scenario)
    print(
        f"scenario {args.scenario}: M{system.M.shape} u{system.u.shape} "
        f"R{system.R.shape} b{system.b.shape} f{system.f.shape}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
