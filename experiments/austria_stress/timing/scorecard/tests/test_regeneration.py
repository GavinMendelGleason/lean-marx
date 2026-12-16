#!/usr/bin/env python3
"""Contract test: byte-exact offline regeneration of the stored scorecard results."""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[5]
SCORECARD_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = SCORECARD_DIR / "results"
SCORECARD_SCRIPT = SCORECARD_DIR / "scorecard.py"
PANEL_DIR = REPO_ROOT / "experiments" / "austria_stress" / "timing" / "panel"
PANEL_JSON_PATH = PANEL_DIR / "data" / "sts_inppd_m.json"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(PANEL_DIR) not in sys.path:
    sys.path.insert(0, str(PANEL_DIR))

from experiments.austria_stress.timing.panel import panel as panel_module

EXPECTED_RESULT_FILES = {
    "valid_rows_by_origin.csv",
    "valid_row_counts.csv",
    "mae_summary.csv",
    "yearly_mae.csv",
    "paired_rows_fresh.csv",
    "paired_rows_episode.csv",
    "paired_by_origin_month.csv",
    "paired_by_sector.csv",
    "sensitivity_drop_sector.csv",
    "sensitivity_drop_quarter.csv",
    "named_terms.csv",
    "shuffle_mae.csv",
    "scorecard.json",
    "scorecard.md",
}

REQUIRED_TOP_LEVEL = {
    "schema_version",
    "panel_extract_sha256",
    "design",
    "valid_row_counts",
    "valid_rows_by_origin",
    "fits",
    "mae_summary",
    "yearly_mae",
    "paired_rows_fresh",
    "paired_rows_episode",
    "paired_by_origin_month",
    "paired_by_sector",
    "sensitivity_drop_sector",
    "sensitivity_drop_quarter",
    "named_terms",
    "shuffle",
    "shuffle_mae",
    "decision",
    "counterexamples",
}

FORBIDDEN_KEY_TOKENS = (
    "timestamp",
    "datetime",
    "generated_at",
    "created_at",
    "session",
    "hostname",
    "host_id",
    "environment",
    "elapsed",
    "run_id",
)


def run_cli(arguments: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCORECARD_SCRIPT), *arguments],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )


def scan_forbidden_keys(value: object, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            lowered = key.lower()
            for token in FORBIDDEN_KEY_TOKENS:
                assert token not in lowered, (
                    f"forbidden environment/timestamp key {key!r} at {path}"
                )
            scan_forbidden_keys(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            scan_forbidden_keys(child, f"{path}[{index}]")


def read_result_directory(directory: Path) -> dict[str, bytes]:
    return {
        path.name: path.read_bytes()
        for path in sorted(directory.iterdir())
        if path.is_file()
    }


def main() -> int:
    stored = read_result_directory(RESULTS_DIR)
    assert set(stored) == EXPECTED_RESULT_FILES, (
        f"stored results files mismatch: {sorted(set(stored) ^ EXPECTED_RESULT_FILES)}"
    )

    pycache_before = sorted(
        str(path)
        for path in SCORECARD_DIR.rglob("__pycache__")
        if path.is_dir()
    )

    data_bytes = PANEL_JSON_PATH.read_bytes()
    digest = hashlib.sha256(data_bytes).hexdigest()
    manifest = panel_module.load_manifest()
    assert manifest["extracts"][0]["sha256"] == digest, (
        "manifest SHA-256 disagrees with stored panel bytes"
    )
    verified_bytes = panel_module.verify_extract()
    assert verified_bytes == data_bytes, (
        "panel.verify_extract() did not return the stored panel bytes"
    )
    assert hashlib.sha256(verified_bytes).hexdigest() == digest

    stored_json = json.loads(stored["scorecard.json"].decode("utf-8"))
    assert stored_json.get("schema_version") == 1, (
        f"unexpected schema_version {stored_json.get('schema_version')!r}"
    )
    missing = REQUIRED_TOP_LEVEL - set(stored_json)
    assert not missing, f"stored scorecard.json missing sections: {sorted(missing)}"
    assert stored_json["panel_extract_sha256"] == digest, (
        "stored panel_extract_sha256 does not match independent panel SHA-256"
    )
    scan_forbidden_keys(stored_json)

    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        out_a = Path(tmp_a) / "results_a"
        out_b = Path(tmp_b) / "results_b"

        result_a = run_cli(["--output-dir", str(out_a)])
        assert result_a.returncode == 0, (
            f"CLI generation A failed ({result_a.returncode}): "
            f"{result_a.stderr}"
        )
        generated_a = read_result_directory(out_a)
        assert set(generated_a) == EXPECTED_RESULT_FILES, (
            "generated result set A does not contain exactly the 14 result files"
        )
        for name in sorted(EXPECTED_RESULT_FILES):
            assert generated_a[name] == stored[name], (
                f"generated file {name} differs from stored {name}"
            )

        result_b = run_cli(["--output-dir", str(out_b)])
        assert result_b.returncode == 0, (
            f"CLI generation B failed ({result_b.returncode}): "
            f"{result_b.stderr}"
        )
        generated_b = read_result_directory(out_b)
        assert set(generated_b) == EXPECTED_RESULT_FILES, (
            "generated result set B does not contain exactly the 14 result files"
        )
        for name in sorted(EXPECTED_RESULT_FILES):
            assert generated_b[name] == generated_a[name], (
                f"two independent generations differ for {name}"
            )
            assert generated_b[name] == stored[name], (
                f"generated file B {name} differs from stored {name}"
            )

        generated_json = json.loads(generated_a["scorecard.json"].decode("utf-8"))
        assert generated_json.get("schema_version") == 1
        assert not (REQUIRED_TOP_LEVEL - set(generated_json))
        assert generated_json["panel_extract_sha256"] == digest, (
            "regenerated panel_extract_sha256 does not match independent panel SHA-256"
        )
        scan_forbidden_keys(generated_json)

        check_stored = run_cli(["--check"])
        assert check_stored.returncode == 0, (
            f"--check on stored results failed ({check_stored.returncode}): "
            f"{check_stored.stderr}"
        )
        assert "ok:" in check_stored.stdout, (
            f"--check did not report success: {check_stored.stdout!r}"
        )

        tampered_dir = Path(tmp_b) / "tampered"
        tampered_dir.mkdir()
        for name, content in stored.items():
            (tampered_dir / name).write_bytes(content)
        target = tampered_dir / "valid_row_counts.csv"
        original_bytes = target.read_bytes()
        target.write_bytes(original_bytes + b"#\n")
        assert target.read_bytes() != original_bytes

        check_tampered = run_cli(["--check", "--output-dir", str(tampered_dir)])
        assert check_tampered.returncode != 0, (
            "--check accepted a tampered result directory"
        )
        assert "mismatch" in check_tampered.stderr, (
            f"--check mismatch message missing: {check_tampered.stderr!r}"
        )
        assert "valid_row_counts.csv" in check_tampered.stderr, (
            f"--check did not identify tampered file: {check_tampered.stderr!r}"
        )

    after_stored = read_result_directory(RESULTS_DIR)
    assert after_stored == stored, "test modified stored results files"

    pycache_after = sorted(
        str(path)
        for path in SCORECARD_DIR.rglob("__pycache__")
        if path.is_dir()
    )
    assert pycache_after == pycache_before, (
        f"bytecode cache appeared in repository: {pycache_after}"
    )

    print(
        "ok: 14 stored result files regenerated byte-identically, "
        "panel digest verified, --check accepts stored and rejects tampered"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
