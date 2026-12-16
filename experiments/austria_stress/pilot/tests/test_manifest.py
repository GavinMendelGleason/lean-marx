#!/usr/bin/env python3
"""Stored extracts are present and match their manifest's SHA-256 provenance."""

import hashlib
import json
import re
import sys
from pathlib import Path


EXPECTED_EXTRACT_PATHS = (
    "experiments/austria_stress/pilot/extracts/statistik_austria/E_tab32.xlsx",
    "experiments/austria_stress/pilot/extracts/statistik_austria/E_tab34.xlsx",
    "experiments/austria_stress/pilot/extracts/eurostat/sts_inppd_m.json",
    "experiments/austria_stress/pilot/extracts/eurostat/sts_inpr_m.json",
)

STATISTIK_AUSTRIA_PATHS = (
    "experiments/austria_stress/pilot/extracts/statistik_austria/E_tab32.xlsx",
    "experiments/austria_stress/pilot/extracts/statistik_austria/E_tab34.xlsx",
)

EUROSTAT_PATHS = (
    "experiments/austria_stress/pilot/extracts/eurostat/sts_inppd_m.json",
    "experiments/austria_stress/pilot/extracts/eurostat/sts_inpr_m.json",
)

LOWER_HEX_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def non_empty_string(value):
    return isinstance(value, str) and value.strip() != ""


def load_manifest(repo_root):
    manifest_path = (
        repo_root
        / "experiments"
        / "austria_stress"
        / "pilot"
        / "extracts"
        / "manifest.json"
    )
    assert manifest_path.is_file(), (
        f"stored-extract manifest is missing: {manifest_path}"
    )
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def check_manifest_shape(manifest):
    assert isinstance(manifest, dict), "manifest is not a JSON object"
    assert manifest.get("schema_version") == 1, (
        f"manifest schema_version is {manifest.get('schema_version')!r}, expected 1"
    )
    extracts = manifest.get("extracts")
    assert isinstance(extracts, list), "manifest extracts is not a list"
    assert len(extracts) == len(EXPECTED_EXTRACT_PATHS), (
        f"manifest has {len(extracts)} extract entries, "
        f"expected {len(EXPECTED_EXTRACT_PATHS)}"
    )
    for entry in extracts:
        assert isinstance(entry, dict), "manifest extract entry is not an object"
        assert isinstance(entry.get("path"), str), "manifest entry lacks a path string"
    paths = [entry["path"] for entry in extracts]
    assert len(paths) == len(set(paths)), f"duplicate manifest paths: {paths}"
    assert set(paths) == set(EXPECTED_EXTRACT_PATHS), (
        f"manifest paths {sorted(set(paths))} do not equal "
        f"expected {sorted(EXPECTED_EXTRACT_PATHS)}"
    )
    return extracts


def check_entry_file_and_hash(repo_root, entry):
    path = entry["path"]
    stored_file = repo_root / path
    assert stored_file.is_file(), f"stored extract is missing or not a file: {path}"
    recorded = entry.get("sha256")
    assert isinstance(recorded, str) and LOWER_HEX_SHA256.fullmatch(recorded), (
        f"manifest sha256 for {path} is not a lowercase 64-hex string: {recorded!r}"
    )
    recomputed = hashlib.sha256(stored_file.read_bytes()).hexdigest()
    assert recomputed == recorded, (
        f"sha256 mismatch for {path}: recomputed {recomputed} != manifest {recorded}"
    )


def check_entry_provenance(entry):
    path = entry["path"]
    assert non_empty_string(entry.get("source_url")), (
        f"manifest source_url for {path} is missing or empty"
    )
    assert non_empty_string(entry.get("fetch_date_utc")), (
        f"manifest fetch_date_utc for {path} is missing or empty"
    )
    assert non_empty_string(entry.get("response_format")), (
        f"manifest response_format for {path} is missing or empty"
    )
    if path in EUROSTAT_PATHS:
        assert entry["response_format"] == "JSON-stat 2.0", (
            f"manifest response_format for {path} is "
            f"{entry['response_format']!r}, expected 'JSON-stat 2.0'"
        )


def check_statistik_austria_provenance(entry):
    path = entry["path"]
    assert non_empty_string(entry.get("source_archive_url")), (
        f"manifest source_archive_url for {path} is missing or empty"
    )
    archive_sha = entry.get("archive_sha256")
    assert isinstance(archive_sha, str) and LOWER_HEX_SHA256.fullmatch(archive_sha), (
        f"manifest archive_sha256 for {path} is not a lowercase 64-hex string: "
        f"{archive_sha!r}"
    )
    assert non_empty_string(entry.get("archive_member")), (
        f"manifest archive_member for {path} is missing or empty"
    )


def check_openpyxl():
    import openpyxl

    module_file = getattr(openpyxl, "__file__", None)
    assert non_empty_string(module_file), (
        "dev-shell openpyxl module has no __file__"
    )
    version = getattr(openpyxl, "__version__", None)
    assert non_empty_string(version), (
        "dev-shell openpyxl module has no __version__"
    )


def main():
    repo_root = Path(__file__).resolve().parents[4]
    manifest = load_manifest(repo_root)
    extracts = check_manifest_shape(manifest)
    for entry in extracts:
        check_entry_file_and_hash(repo_root, entry)
        check_entry_provenance(entry)
        if entry["path"] in STATISTIK_AUSTRIA_PATHS:
            check_statistik_austria_provenance(entry)
    check_openpyxl()
    print(
        "ok: four stored extracts match manifest sha256 provenance "
        "and openpyxl is available in the dev shell"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
