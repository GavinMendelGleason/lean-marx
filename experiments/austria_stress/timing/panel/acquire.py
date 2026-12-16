#!/usr/bin/env python3
"""Fetch and store the frozen Austria monthly producer price extract.

Network access happens only when this script is run explicitly.  The script
refuses to fetch until the timing design document is committed in git history,
stores the response body byte-exact, and writes its provenance manifest.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True

PANEL_DIR = Path(__file__).resolve().parent
REPO_ROOT = PANEL_DIR.parents[3]
DESIGN_RELATIVE_PATH = "experiments/austria_stress/timing/panel/DESIGN.md"
DESIGN_PATH = PANEL_DIR / "DESIGN.md"
DATA_PATH = PANEL_DIR / "data" / "sts_inppd_m.json"
MANIFEST_PATH = PANEL_DIR / "data" / "manifest.json"

SOURCE_URL = (
    "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
    "sts_inppd_m?format=JSON&lang=en&geo=AT"
    "&sinceTimePeriod=2016-01&untilTimePeriod=2025-12"
    "&nace_r2=C10&nace_r2=C13&nace_r2=C14&nace_r2=C15&nace_r2=C16"
    "&nace_r2=C17&nace_r2=C18&nace_r2=C20&nace_r2=C21&nace_r2=C22"
    "&nace_r2=C23&nace_r2=C24&nace_r2=C25&nace_r2=C26&nace_r2=C27"
    "&nace_r2=C28&nace_r2=C29&nace_r2=C30&nace_r2=C31&nace_r2=C32"
    "&nace_r2=C33&nace_r2=D35"
    "&indic_bt=PRC_PRR_DOM&s_adj=NSA&unit=I21"
)

MAX_ATTEMPTS = 5
REQUEST_TIMEOUT_SECONDS = 60
TRANSIENT_HTTP_CODES = frozenset({408, 425, 429, 500, 502, 503, 504})

PUBLICATION_REVISION_LIMITS = (
    "The Eurostat JSON-stat dissemination response exposes dataset-level "
    "updated/dissemination timestamps and latest-vintage values only; it does "
    "not expose per-observation publication dates, a release calendar, or "
    "vintage/revision history."
)


def design_commit_exists() -> bool:
    """Return true when DESIGN.md is committed in git history."""

    in_head = subprocess.run(
        ["git", "cat-file", "-e", f"HEAD:{DESIGN_RELATIVE_PATH}"],
        cwd=REPO_ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if in_head.returncode != 0:
        return False
    history = subprocess.run(
        ["git", "log", "--format=%H", "--", DESIGN_RELATIVE_PATH],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return history.returncode == 0 and bool(history.stdout.strip())


def fetch_bytes(url: str) -> bytes:
    """Fetch the URL with bounded retries on transient network/HTTP errors."""

    request = urllib.request.Request(
        url, headers={"User-Agent": "austria-stress-timing-panel/1.0"}
    )
    last_error: BaseException | None = None
    for attempt in range(MAX_ATTEMPTS):
        try:
            with urllib.request.urlopen(
                request, timeout=REQUEST_TIMEOUT_SECONDS
            ) as response:
                status = getattr(response, "status", response.getcode())
                if status != 200:
                    raise urllib.error.HTTPError(
                        url, status, f"unexpected HTTP status {status}", None, None
                    )
                body = response.read()
            if not body:
                raise ValueError("Eurostat response body is empty")
            json.loads(body.decode("utf-8"))
            return body
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in TRANSIENT_HTTP_CODES or attempt == MAX_ATTEMPTS - 1:
                raise
        except (
            urllib.error.URLError,
            TimeoutError,
            ConnectionError,
            OSError,
            UnicodeDecodeError,
            json.JSONDecodeError,
            ValueError,
        ) as exc:
            last_error = exc
            if attempt == MAX_ATTEMPTS - 1:
                raise
        delay = min(30, 2 ** (attempt + 1))
        time.sleep(delay)
    assert last_error is not None
    raise last_error


def build_metadata(data: dict) -> dict:
    """Extract the publication/revision metadata actually exposed by the API."""

    status_value = data.get("status")
    metadata = {
        "updated": data.get("updated"),
        "version": data.get("version"),
        "class": data.get("class"),
        "label": data.get("label"),
        "source": data.get("source"),
        "id": data.get("id"),
        "size": data.get("size"),
        "status_present": "status" in data and status_value is not None,
    }
    extension = data.get("extension")
    if isinstance(extension, dict):
        metadata["extension"] = extension
    else:
        metadata["extension"] = extension if extension is not None else None
    metadata["top_level_keys"] = sorted(data.keys())
    metadata["publication_revision_limits"] = PUBLICATION_REVISION_LIMITS
    return metadata


def main() -> int:
    if not DESIGN_PATH.is_file() or not design_commit_exists():
        print(
            "refusing to fetch: DESIGN.md is not committed in git history",
            file=sys.stderr,
        )
        return 1

    body = fetch_bytes(SOURCE_URL)
    payload = json.loads(body.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Eurostat response JSON root is not an object")

    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_bytes(body)
    digest = hashlib.sha256(body).hexdigest()
    fetch_date_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    entry = {
        "path": "experiments/austria_stress/timing/panel/data/sts_inppd_m.json",
        "source_url": SOURCE_URL,
        "fetch_date_utc": fetch_date_utc,
        "sha256": digest,
        "response_format": "JSON-stat 2.0",
        "response_metadata": build_metadata(payload),
        "publication_revision_limits": PUBLICATION_REVISION_LIMITS,
    }
    manifest = {"schema_version": 1, "extracts": [entry]}
    MANIFEST_PATH.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"stored {DATA_PATH} ({len(body)} bytes)")
    print(f"sha256 {digest}")
    print(f"fetch_date_utc {fetch_date_utc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
