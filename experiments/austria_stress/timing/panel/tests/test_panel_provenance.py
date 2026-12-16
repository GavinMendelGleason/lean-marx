#!/usr/bin/env python3
"""Contract test: versioned panel provenance, hash verification and offline load."""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib
import json
import math
import re
import socket
import tempfile
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

PANEL_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[5]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(PANEL_DIR) not in sys.path:
    sys.path.insert(0, str(PANEL_DIR))

import panel as panel_module
from experiments.austria_stress.common import (
    MANUFACTURING_DIVISIONS,
    read_eurostat_extract,
)

DATA_PATH = PANEL_DIR / "data" / "sts_inppd_m.json"
MANIFEST_PATH = PANEL_DIR / "data" / "manifest.json"
EXPECTED_RELATIVE_PATH = (
    "experiments/austria_stress/timing/panel/data/sts_inppd_m.json"
)
EXPECTED_DIVISIONS = tuple(MANUFACTURING_DIVISIONS) + ("D35",)
EXPECTED_URL_KEYS = {
    "format",
    "lang",
    "geo",
    "sinceTimePeriod",
    "untilTimePeriod",
    "nace_r2",
    "indic_bt",
    "s_adj",
    "unit",
}


def install_network_guards():
    original_socket = socket.socket
    original_create_connection = socket.create_connection
    original_urlopen = urllib.request.urlopen
    tripped = []

    def blocked(*args, **kwargs):
        tripped.append((args, kwargs))
        raise AssertionError("network call attempted during panel provenance test")

    socket.socket = blocked
    socket.create_connection = blocked
    urllib.request.urlopen = blocked
    return (original_socket, original_create_connection, original_urlopen), tripped


def restore_network_guards(originals):
    original_socket, original_create_connection, original_urlopen = originals
    socket.socket = original_socket
    socket.create_connection = original_create_connection
    urllib.request.urlopen = original_urlopen


def main() -> int:
    originals, tripped = install_network_guards()
    try:
        manifest = panel_module.load_manifest()
        with MANIFEST_PATH.open("r", encoding="utf-8") as handle:
            manifest_direct = json.load(handle)
        assert manifest == manifest_direct, "manifest loader differs from direct JSON"

        schema_version = manifest.get("schema_version")
        assert (
            isinstance(schema_version, int)
            and not isinstance(schema_version, bool)
            and schema_version == 1
        ), f"manifest schema_version must be integer 1, got {schema_version!r}"

        extracts = manifest.get("extracts")
        assert isinstance(extracts, list) and len(extracts) == 1, (
            f"manifest extracts must be a one-entry list, got {extracts!r}"
        )
        entry = extracts[0]
        assert isinstance(entry, dict), "manifest extract entry is not an object"
        assert entry.get("path") == EXPECTED_RELATIVE_PATH, (
            f"manifest path mismatch: {entry.get('path')!r} != "
            f"{EXPECTED_RELATIVE_PATH!r}"
        )

        parts = urllib.parse.urlsplit(entry["source_url"])
        query = urllib.parse.parse_qs(parts.query, keep_blank_values=True)
        assert parts.scheme == "https", f"source_url scheme is {parts.scheme!r}"
        assert parts.netloc == "ec.europa.eu", f"source_url netloc is {parts.netloc!r}"
        assert parts.path == "/eurostat/api/dissemination/statistics/1.0/data/sts_inppd_m", (
            f"source_url path is {parts.path!r}"
        )
        assert parts.fragment == "", f"source_url fragment is {parts.fragment!r}"
        assert set(query.keys()) == EXPECTED_URL_KEYS, (
            f"source_url query keys mismatch: {sorted(query.keys())!r}"
        )

        single_valued = {
            "format": ["JSON"],
            "lang": ["en"],
            "geo": ["AT"],
            "sinceTimePeriod": ["2016-01"],
            "untilTimePeriod": ["2025-12"],
            "indic_bt": ["PRC_PRR_DOM"],
            "s_adj": ["NSA"],
            "unit": ["I21"],
        }
        for key, expected in single_valued.items():
            assert query.get(key) == expected, (
                f"source_url parameter {key!r} is {query.get(key)!r}, "
                f"expected {expected!r}"
            )

        nace_values = query.get("nace_r2", [])
        expected_nace = set(EXPECTED_DIVISIONS)
        assert len(nace_values) == 22, (
            f"source_url nace_r2 must have 22 values, got {len(nace_values)}: "
            f"{nace_values!r}"
        )
        assert len(set(nace_values)) == 22, (
            f"source_url nace_r2 has duplicate codes: {nace_values!r}"
        )
        assert set(nace_values) == expected_nace, (
            f"source_url nace_r2 codes mismatch: "
            f"{sorted(set(nace_values) ^ expected_nace)!r}"
        )

        fetch_date = entry.get("fetch_date_utc")
        assert isinstance(fetch_date, str) and re.match(
            r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", fetch_date
        ), f"fetch_date_utc is not a UTC second-resolution timestamp: {fetch_date!r}"
        parsed_fetch = datetime.fromisoformat(fetch_date.replace("Z", "+00:00"))
        assert parsed_fetch.tzinfo is not None, "fetch_date_utc has no timezone"
        assert parsed_fetch.utcoffset() == timedelta(0), (
            f"fetch_date_utc offset is {parsed_fetch.utcoffset()!r}, expected UTC"
        )

        sha256_value = entry.get("sha256")
        assert isinstance(sha256_value, str) and re.match(
            r"^[0-9a-f]{64}$", sha256_value
        ), f"sha256 must be lowercase 64 hex, got {sha256_value!r}"

        stored_bytes = DATA_PATH.read_bytes()
        recomputed = hashlib.sha256(stored_bytes).hexdigest()
        assert recomputed == sha256_value, (
            f"stored extract sha256 {recomputed} does not match manifest "
            f"{sha256_value}"
        )
        verified_bytes = panel_module.verify_extract()
        assert verified_bytes == stored_bytes, (
            "verify_extract() did not return the stored extract bytes used for digest"
        )

        assert entry.get("response_format") == "JSON-stat 2.0", (
            f"response_format is {entry.get('response_format')!r}"
        )

        raw = json.loads(stored_bytes.decode("utf-8"))
        assert isinstance(raw, dict), "stored extract JSON root is not an object"
        metadata = entry.get("response_metadata")
        assert isinstance(metadata, dict), "response_metadata is not an object"
        for key in (
            "updated",
            "extension",
            "status_present",
            "top_level_keys",
            "publication_revision_limits",
        ):
            assert key in metadata, f"response_metadata is missing {key!r}"
        assert metadata["updated"] == raw.get("updated"), (
            f"metadata updated {metadata['updated']!r} != raw updated "
            f"{raw.get('updated')!r}"
        )
        assert metadata["extension"] == raw.get("extension"), (
            "metadata extension differs from raw response extension"
        )
        assert metadata["top_level_keys"] == sorted(raw.keys()), (
            f"metadata top_level_keys {metadata['top_level_keys']!r} != "
            f"sorted raw keys {sorted(raw.keys())!r}"
        )
        expected_status_present = "status" in raw and raw["status"] is not None
        assert metadata["status_present"] == expected_status_present, (
            f"metadata status_present {metadata['status_present']!r} != "
            f"{expected_status_present!r}"
        )
        assert (
            metadata["publication_revision_limits"]
            == entry["publication_revision_limits"]
        ), "publication_revision_limits differs between entry and response_metadata"

        extension = metadata["extension"]
        assert isinstance(extension, dict), "response extension is not an object"
        annotations = extension.get("annotation")
        assert isinstance(annotations, list), "response extension has no annotation list"
        annotation_by_type: dict[str, list[dict]] = {}
        for item in annotations:
            if isinstance(item, dict) and isinstance(item.get("type"), str):
                annotation_by_type.setdefault(item["type"], []).append(item)
        for annotation_type in (
            "DISSEMINATION_TIMESTAMP_DATA",
            "DISSEMINATION_TIMESTAMP_GLOBAL",
            "DISSEMINATION_TIMESTAMP_PLANNED",
            "UPDATE_DATA",
        ):
            matching = annotation_by_type.get(annotation_type, [])
            assert matching, f"extension annotation {annotation_type} is absent"
            assert any(item.get("date") == raw.get("updated") for item in matching), (
                f"extension annotation {annotation_type} does not carry the updated "
                f"timestamp {raw.get('updated')!r}"
            )
        structure_entries = annotation_by_type.get("UPDATE_STRUCTURE", [])
        assert structure_entries, "extension annotation UPDATE_STRUCTURE is absent"
        assert any(
            isinstance(item.get("date"), str) and item["date"]
            for item in structure_entries
        ), "UPDATE_STRUCTURE annotation has no date"
        assert raw.get("updated") == "2026-12-16T11:00:00+0100", (
            f"raw updated timestamp is {raw.get('updated')!r}"
        )
        assert any(
            item.get("date") == "2026-12-16T11:00:00+0100"
            for item in annotation_by_type.get("DISSEMINATION_TIMESTAMP_DATA", [])
        ), "DISSEMINATION_TIMESTAMP_DATA date does not match observed timestamp"
        assert any(
            item.get("date") == "2026-12-05T11:00:00+0100"
            for item in structure_entries
        ), "UPDATE_STRUCTURE date does not match observed timestamp"

        limits = entry.get("publication_revision_limits")
        assert isinstance(limits, str) and limits.strip(), (
            "publication_revision_limits must be a non-empty string"
        )
        lowered_limits = limits.lower()
        assert "does not expose" in lowered_limits or "not expose" in lowered_limits, (
            f"publication_revision_limits does not state non-exposure: {limits!r}"
        )
        for phrase in (
            "per-observation publication dates",
            "release calendar",
            "vintage/revision history",
        ):
            assert phrase in lowered_limits, (
                f"publication_revision_limits is missing explicit phrase {phrase!r}: "
                f"{limits!r}"
            )

        monthly = panel_module.load_panel()
        assert isinstance(monthly, panel_module.MonthlyPanel), (
            "load_panel() did not return a MonthlyPanel"
        )
        assert len(EXPECTED_DIVISIONS) == 22
        assert set(monthly.values.keys()) == set(EXPECTED_DIVISIONS), (
            f"panel divisions mismatch: "
            f"{sorted(set(monthly.values.keys()) ^ set(EXPECTED_DIVISIONS))!r}"
        )
        assert isinstance(monthly.periods, tuple) and len(monthly.periods) == 120, (
            f"monthly.periods must be a 120-tuple, got "
            f"{type(monthly.periods).__name__} len {len(monthly.periods)}"
        )
        assert monthly.periods[0] == "2016-01", (
            f"first period is {monthly.periods[0]!r}"
        )
        assert monthly.periods[-1] == "2025-12", (
            f"last period is {monthly.periods[-1]!r}"
        )
        for earlier, later in zip(monthly.periods, monthly.periods[1:]):
            assert panel_module.month_shift(earlier, 1) == later, (
                f"periods {earlier!r} -> {later!r} do not shift by one month"
            )
        shifted_periods = tuple(
            panel_module.month_shift("2016-01", step) for step in range(120)
        )
        assert monthly.periods == shifted_periods, (
            "monthly.periods is not the 0..119 month shift of 2016-01"
        )

        for division in EXPECTED_DIVISIONS:
            series = monthly.values[division]
            assert set(series.keys()) == set(monthly.periods), (
                f"division {division} period keys do not match panel periods"
            )
            assert len(series) == 120, (
                f"division {division} has {len(series)} periods, expected 120"
            )
            for period in monthly.periods:
                value = series[period]
                assert (
                    isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and math.isfinite(float(value))
                ), f"division {division} period {period} value not finite numeric: {value!r}"

        raw_sizes = raw.get("size")
        assert isinstance(raw_sizes, list) and raw_sizes, (
            f"raw size is not a non-empty list: {raw_sizes!r}"
        )
        assert all(
            isinstance(size, int) and not isinstance(size, bool) and size > 0
            for size in raw_sizes
        ), f"raw size contains invalid dimensions: {raw_sizes!r}"
        assert math.prod(raw_sizes) == 22 * 120, (
            f"raw size product {math.prod(raw_sizes)} != 22*120=2640"
        )
        assert 22 in raw_sizes and 120 in raw_sizes, (
            f"raw size {raw_sizes!r} does not declare 22 series x 120 months"
        )
        raw_values = raw.get("value")
        if isinstance(raw_values, list):
            assert len(raw_values) == 2640, (
                f"raw value array has {len(raw_values)} cells, expected 2640"
            )
            raw_numeric_values = raw_values
        elif isinstance(raw_values, dict):
            assert len(raw_values) == 2640, (
                f"raw value map has {len(raw_values)} cells, expected 2640"
            )
            assert set(raw_values.keys()) == {str(index) for index in range(2640)}, (
                "raw value map keys do not cover positions 0..2639 exactly"
            )
            raw_numeric_values = [raw_values[str(index)] for index in range(2640)]
        else:
            raise AssertionError(
                f"raw value must be object or array, got {type(raw_values).__name__}"
            )
        for index, value in enumerate(raw_numeric_values):
            assert (
                value is not None
                and not isinstance(value, bool)
                and isinstance(value, (int, float))
                and math.isfinite(float(value))
            ), f"raw value cell {index} is null/missing/non-finite: {value!r}"

        extract = read_eurostat_extract(DATA_PATH)
        decoded: dict[tuple[str, str], float] = {}
        for row in extract.rows:
            division = row.dimensions.get("nace_r2")
            assert division in set(EXPECTED_DIVISIONS), (
                f"decoded extract row has unexpected nace_r2 {division!r}"
            )
            for period, value in row.values.items():
                key = (division, period)
                assert key not in decoded, f"duplicate decoded cell {key!r}"
                decoded[key] = float(value)
        assert len(decoded) == 22 * 120, (
            f"decoded extract has {len(decoded)} cells, expected 2640"
        )
        for division in EXPECTED_DIVISIONS:
            for period in monthly.periods:
                key = (division, period)
                assert key in decoded, f"missing decoded cell {key!r}"
                assert monthly.value(division, period) == decoded[key], (
                    f"panel value at {division}@{period} "
                    f"{monthly.value(division, period)!r} != raw decoded "
                    f"{decoded[key]!r}"
                )

        with tempfile.TemporaryDirectory() as temporary_directory:
            tampered_path = Path(temporary_directory) / "sts_inppd_m.json"
            tampered = json.loads(stored_bytes.decode("utf-8"))
            tampered_values = tampered["value"]
            changed = False
            if isinstance(tampered_values, list):
                for index, value in enumerate(tampered_values):
                    if (
                        isinstance(value, (int, float))
                        and not isinstance(value, bool)
                    ):
                        tampered_values[index] = float(value) + 1.0
                        changed = True
                        break
            elif isinstance(tampered_values, dict):
                for key in sorted(tampered_values.keys(), key=lambda item: int(item)):
                    value = tampered_values[key]
                    if (
                        isinstance(value, (int, float))
                        and not isinstance(value, bool)
                    ):
                        tampered_values[key] = float(value) + 1.0
                        changed = True
                        break
            assert changed, "could not locate a numeric cell to tamper"
            tampered_bytes = json.dumps(
                tampered, ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8")
            assert tampered_bytes != stored_bytes, (
                "tampered JSON bytes are identical to stored bytes"
            )
            tampered_path.write_bytes(tampered_bytes)
            reparsed = json.loads(tampered_bytes.decode("utf-8"))
            tampered_cells = reparsed["value"]
            assert len(tampered_cells) == 2640, (
                f"tampered copy does not preserve 2640 cells: {len(tampered_cells)}"
            )
            if isinstance(tampered_cells, dict):
                tampered_cell_values = [tampered_cells[str(i)] for i in range(2640)]
            else:
                tampered_cell_values = list(tampered_cells)
            assert all(
                value is not None
                and not isinstance(value, bool)
                and isinstance(value, (int, float))
                and math.isfinite(float(value))
                for value in tampered_cell_values
            ), "tampered copy is not a valid JSON-stat with 2640 numeric values"
            assert reparsed["dimension"] == raw["dimension"], (
                "tampered copy changed dimensions"
            )
            assert reparsed["size"] == raw["size"], "tampered copy changed size"
            assert reparsed["id"] == raw["id"], "tampered copy changed id"

            raised = False
            error_message = ""
            try:
                panel_module.load_panel(
                    manifest_path=MANIFEST_PATH, data_path=tampered_path
                )
            except ValueError as exc:
                raised = True
                error_message = str(exc)
            assert raised, (
                "tampered valid JSON-stat copy was accepted; load_panel did not "
                "raise ValueError for the manifest hash mismatch"
            )
            message_lower = error_message.lower()
            assert "sha256" in message_lower and (
                "mismatch" in message_lower or "does not match" in message_lower
            ), f"ValueError does not name the sha256 mismatch: {error_message!r}"

        again = panel_module.load_panel()
        assert isinstance(again, panel_module.MonthlyPanel), (
            "load_panel() failed on untouched stored files after tampered-copy test"
        )
        assert again.values == monthly.values, (
            "load_panel() result changed after tampered-copy test"
        )
        assert DATA_PATH.read_bytes() == stored_bytes, (
            "stored extract bytes changed during test"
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
        "ok: manifest provenance, hash verification, response metadata and "
        "offline 22x120 panel verified"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
