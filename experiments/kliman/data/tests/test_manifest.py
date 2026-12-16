"""The stored extracts match the provenance manifest offline."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path, PurePosixPath
import hashlib
import json
import re
import sys

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[4]
MANIFEST_PATH = ROOT / "experiments" / "kliman" / "data" / "extracts" / "manifest.json"

ARCHIVE_URL = "https://www.statistik.at/fileadmin/user_upload/Online_Input-Output-Tabelle.zip"
ARCHIVE_SHA256 = "cdcd9469d0275e3d81d6193f26ce89b8f54de1d895dd5954df4b47758c71e4fe"
EXTRACT_HASHES = {
    "E_tab27.xlsx": "c716f530898700ba8b1284006f86ee374fe4c120d1d25cb8acf98d008bdf8646",
    "E_tab29.xlsx": "9855b10b8016e142786485dc2d4ed7e5bb5e4720be0b7a18c3f4312a660a9115",
    "E_tab32.xlsx": "bb3001723e65a8b4d52d4a6ddd9f263c90c844fb9309c303ca0541c7f9b8e399",
    "E_tab34.xlsx": "7208dda8e50281749cc89cdab74860e4d9a52db7704b3dc57a5a8ef2c468670f",
}
EXPECTED_DIR = "experiments/kliman/data/extracts/statistik_austria/"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    with MANIFEST_PATH.open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)

    assert manifest.get("schema_version") == 1, "manifest schema_version must be 1"
    entries = manifest.get("extracts")
    assert isinstance(entries, list), "manifest extracts must be a list"
    assert len(entries) == 4, f"manifest must have exactly 4 extracts, got {len(entries)}"

    seen_files: set[str] = set()
    seen_paths: set[str] = set()
    for entry in entries:
        assert isinstance(entry, dict), "each manifest entry must be an object"
        raw_path = entry.get("path")
        assert isinstance(raw_path, str) and raw_path, "entry path must be a nonempty string"
        posix_path = PurePosixPath(raw_path)
        assert not posix_path.is_absolute(), f"entry path must be repo-relative: {raw_path}"
        assert ".." not in posix_path.parts, f"entry path must not traverse upward: {raw_path}"
        assert raw_path.startswith(EXPECTED_DIR), (
            f"entry path must be under {EXPECTED_DIR}: {raw_path}"
        )
        filename = posix_path.name
        assert filename in EXTRACT_HASHES, f"unexpected extract filename: {filename}"
        assert filename not in seen_files, f"duplicate extract filename in manifest: {filename}"
        assert raw_path not in seen_paths, f"duplicate extract path in manifest: {raw_path}"
        seen_files.add(filename)
        seen_paths.add(raw_path)

        expected_member = f"Online_Input-Output-Tabellen/{filename}"
        assert entry.get("source_url") == ARCHIVE_URL, (
            f"{filename}: source_url must equal the Statistics Austria archive URL"
        )
        assert entry.get("source_archive_url") == ARCHIVE_URL, (
            f"{filename}: source_archive_url must equal the Statistics Austria archive URL"
        )
        assert entry.get("archive_sha256") == ARCHIVE_SHA256, (
            f"{filename}: archive_sha256 must equal {ARCHIVE_SHA256}"
        )
        assert entry.get("archive_member") == expected_member, (
            f"{filename}: archive_member must be {expected_member}"
        )
        fetch_date = entry.get("fetch_date_utc")
        assert isinstance(fetch_date, str) and fetch_date.strip(), (
            f"{filename}: fetch_date_utc must be a nonempty string"
        )
        parsed = datetime.fromisoformat(fetch_date.replace("Z", "+00:00"))
        assert parsed.tzinfo is not None, f"{filename}: fetch_date_utc must carry a timezone"
        assert entry.get("response_format") == "XLSX", (
            f"{filename}: response_format must be XLSX"
        )

        expected_sha = EXTRACT_HASHES[filename]
        recorded_sha = entry.get("sha256")
        assert recorded_sha == expected_sha, (
            f"{filename}: manifest sha256 {recorded_sha!r} must equal expected {expected_sha}"
        )
        stored_path = ROOT / raw_path
        assert stored_path.is_file(), f"{filename}: stored extract is missing at {raw_path}"
        actual_sha = sha256_file(stored_path)
        assert actual_sha == recorded_sha, (
            f"{filename}: stored bytes sha256 {actual_sha} does not match manifest {recorded_sha}"
        )
        assert actual_sha == expected_sha, (
            f"{filename}: stored bytes sha256 {actual_sha} does not match expected {expected_sha}"
        )
        assert re.fullmatch(r"[0-9a-f]{64}", recorded_sha), (
            f"{filename}: sha256 must be 64 lowercase hex characters"
        )
        assert len(entry.get("source_url", "")) > 0
        assert "://" in entry.get("source_url", "")

    assert seen_files == set(EXTRACT_HASHES), (
        f"manifest must cover exactly {sorted(EXTRACT_HASHES)}, got {sorted(seen_files)}"
    )

    print(
        "ok: manifest records schema 1, four Statistics Austria extracts with URL, "
        "archive SHA-256, members, fetch dates and stored byte hashes matching"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
