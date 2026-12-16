#!/usr/bin/env python3
"""Contract test: the design commit precedes every stored post-2023 observation."""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import json
import math
import re
import socket
import subprocess
import tempfile
import urllib.request
from pathlib import Path

PANEL_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[5]
OWNED = "experiments/austria_stress/timing/panel"
DESIGN_PATH = OWNED + "/DESIGN.md"
PERIOD_RE = re.compile(r"^\d{4}-(?:0[1-9]|1[0-2])$")
OBSERVATION_KEY_RE = re.compile(
    r"[\"']?(20(?:2[4-9]|[3-9]\d)-(?:0[1-9]|1[0-2]))[\"']?\s*:\s*-?\d+(?:\.\d+)?"
)


def install_network_guards():
    original_socket = socket.socket
    original_create_connection = socket.create_connection
    original_urlopen = urllib.request.urlopen
    tripped = []

    def blocked(*args, **kwargs):
        tripped.append((args, kwargs))
        raise AssertionError("network call attempted during git-history test")

    socket.socket = blocked
    socket.create_connection = blocked
    urllib.request.urlopen = blocked
    return (original_socket, original_create_connection, original_urlopen), tripped


def restore_network_guards(originals):
    original_socket, original_create_connection, original_urlopen = originals
    socket.socket = original_socket
    socket.create_connection = original_create_connection
    urllib.request.urlopen = original_urlopen


def git(*args):
    return subprocess.run(
        ["git", "-C", str(REPO_ROOT), *args],
        capture_output=True,
        check=False,
    )


def git_text(*args):
    proc = git(*args)
    if proc.returncode != 0:
        raise AssertionError(
            f"git {' '.join(args)} failed ({proc.returncode}): "
            f"{proc.stderr.decode('utf-8', 'replace')}"
        )
    return proc.stdout.decode("utf-8")


def _dimension_ordinal_codes(label: str, dimension_data: object, size: int) -> list[str]:
    if not isinstance(dimension_data, dict):
        raise AssertionError(f"{label}: dimension metadata is not an object")
    category = dimension_data.get("category")
    if not isinstance(category, dict):
        raise AssertionError(f"{label}: dimension has no category object")
    positions = category.get("index")
    if positions is None:
        positions = category.get("label")
    if not isinstance(positions, dict):
        raise AssertionError(f"{label}: dimension category has no index mapping")
    ordinal_codes: list[str | None] = [None] * size
    for code, ordinal in positions.items():
        if isinstance(ordinal, bool) or not isinstance(ordinal, int):
            raise AssertionError(
                f"{label}: category position for {code!r} is not an integer: "
                f"{ordinal!r}"
            )
        if ordinal < 0 or ordinal >= size:
            raise AssertionError(
                f"{label}: category position {ordinal} for {code!r} is outside "
                f"0..{size - 1}"
            )
        if ordinal_codes[ordinal] is not None:
            raise AssertionError(
                f"{label}: duplicate category position {ordinal}"
            )
        ordinal_codes[ordinal] = str(code)
    if any(code is None for code in ordinal_codes):
        raise AssertionError(
            f"{label}: category index does not cover all {size} positions"
        )
    return [str(code) for code in ordinal_codes]


def parse_post_2023_observations(text: str, label: str) -> dict:
    try:
        obj = json.loads(text)
    except Exception as exc:
        raise AssertionError(f"{label}: malformed JSON: {exc}") from exc
    if not isinstance(obj, dict):
        raise AssertionError(f"{label}: JSON root is not an object")
    if "dimension" not in obj and "value" not in obj:
        return {}
    if "dimension" not in obj or "value" not in obj:
        raise AssertionError(f"{label}: malformed JSON-stat object")

    ids = obj.get("id")
    sizes = obj.get("size")
    if not isinstance(ids, list) or not ids or not all(
        isinstance(name, str) for name in ids
    ):
        raise AssertionError(f"{label}: JSON-stat 'id' must be a list of names")
    if not isinstance(sizes, list) or len(sizes) != len(ids) or not all(
        isinstance(size, int) and not isinstance(size, bool) and size > 0
        for size in sizes
    ):
        raise AssertionError(f"{label}: JSON-stat 'size' must be positive integers")
    if "time" not in ids:
        raise AssertionError(f"{label}: JSON-stat has no time dimension")

    dimension = obj["dimension"]
    if not isinstance(dimension, dict):
        raise AssertionError(f"{label}: dimension is not an object")
    ordinal_codes_by_dimension = []
    for dimension_name, size in zip(ids, sizes):
        if dimension_name not in dimension:
            raise AssertionError(
                f"{label}: missing metadata for dimension {dimension_name!r}"
            )
        ordinal_codes_by_dimension.append(
            _dimension_ordinal_codes(
                f"{label}:{dimension_name}",
                dimension[dimension_name],
                size,
            )
        )

    strides = [1] * len(sizes)
    for position in range(len(sizes) - 2, -1, -1):
        strides[position] = strides[position + 1] * sizes[position + 1]
    total_cells = math.prod(sizes)

    raw_values = obj["value"]
    if isinstance(raw_values, list):
        if len(raw_values) != total_cells:
            raise AssertionError(
                f"{label}: value array has {len(raw_values)} cells, "
                f"expected {total_cells}"
            )
        items = list(enumerate(raw_values))
    elif isinstance(raw_values, dict):
        items = []
        seen_indices = set()
        for raw_key, value in raw_values.items():
            try:
                flat_index = int(raw_key)
            except (TypeError, ValueError) as exc:
                raise AssertionError(
                    f"{label}: value key {raw_key!r} is not an integer index"
                ) from exc
            if flat_index < 0 or flat_index >= total_cells:
                raise AssertionError(
                    f"{label}: value index {flat_index} is outside "
                    f"0..{total_cells - 1}"
                )
            if flat_index in seen_indices:
                raise AssertionError(
                    f"{label}: duplicate flat value index {flat_index}"
                )
            seen_indices.add(flat_index)
            items.append((flat_index, value))
    else:
        raise AssertionError(f"{label}: value must be an object or array")

    time_position = ids.index("time")
    observations = {}
    for flat_index, raw_value in items:
        if isinstance(raw_value, bool) or not isinstance(raw_value, (int, float)):
            continue
        number = float(raw_value)
        if not math.isfinite(number):
            continue
        ordinals = [
            (flat_index // strides[position]) % sizes[position]
            for position in range(len(ids))
        ]
        codes = [
            ordinal_codes_by_dimension[position][ordinal]
            for position, ordinal in enumerate(ordinals)
        ]
        period = codes[time_position]
        if not PERIOD_RE.match(period) or period <= "2023-12":
            continue
        coordinates = tuple(
            (ids[position], codes[position])
            for position in range(len(ids))
            if position != time_position
        )
        observations[(coordinates, period)] = number
    return observations


def summarize_changed(changed) -> str:
    parts = []
    for path, mapping in changed:
        periods = sorted({period for (_, period) in mapping})
        ordered_items = sorted(
            mapping.items(),
            key=lambda item: (item[0][0], item[0][1]),
        )
        sample = ordered_items[:10]
        cells = []
        for (coordinates, period), value in sample:
            coordinate_text = ",".join(
                f"{dimension}={code}" for dimension, code in coordinates
            ) or "time-only"
            cells.append(f"{coordinate_text}@{period}={value!r}")
        remainder = (
            f" (+{len(ordered_items) - len(sample)} more cells)"
            if len(ordered_items) > len(sample)
            else ""
        )
        parts.append(
            f"{path} periods={','.join(periods)} cells: "
            + "; ".join(cells)
            + remainder
        )
    return " | ".join(parts)


def main() -> int:
    originals, tripped = install_network_guards()
    try:
        proc = git(
            "log",
            "--diff-filter=A",
            "--format=%H",
            "--",
            DESIGN_PATH,
        )
        if proc.returncode != 0:
            raise AssertionError(
                f"git log failed: {proc.stderr.decode('utf-8', 'replace')}"
            )
        design_commits = [
            line.strip() for line in proc.stdout.decode("utf-8").splitlines() if line.strip()
        ]
        assert len(design_commits) == 1, (
            f"expected exactly one add commit for {DESIGN_PATH}, got {design_commits!r}"
        )
        design_commit = design_commits[0]

        proc = git("cat-file", "-e", f"{design_commit}:{DESIGN_PATH}")
        assert proc.returncode == 0, (
            f"design path {DESIGN_PATH} missing at design commit {design_commit}"
        )

        tree_files = [
            line
            for line in git_text(
                "ls-tree", "-r", "--name-only", design_commit, "--", OWNED
            ).splitlines()
            if line
        ]
        assert len(tree_files) == 1 and set(tree_files) == {DESIGN_PATH}, (
            f"design commit tree under {OWNED} must contain only {DESIGN_PATH}, "
            f"got {tree_files!r}"
        )
        assert not any(path.endswith(".json") for path in tree_files), (
            f"design commit tree contains a JSON observation file: {tree_files!r}"
        )

        design_text = git_text("show", f"{design_commit}:{DESIGN_PATH}")
        try:
            parsed_design = json.loads(design_text)
        except Exception:
            parsed_design = None
        if isinstance(parsed_design, dict):
            assert "dimension" not in parsed_design and "value" not in parsed_design, (
                "DESIGN.md parses as a JSON-stat observation object"
            )
        match = OBSERVATION_KEY_RE.search(design_text)
        assert match is None, (
            f"DESIGN.md contains a numeric post-2023 observation keyed to "
            f"{match.group(1)!r}"
        )

        commits = [
            line.strip()
            for line in git_text("rev-list", "--reverse", "--topo-order", "HEAD").splitlines()
            if line.strip()
        ]
        assert commits, "repository has no commits reachable from HEAD"

        commit_observations: dict[str, dict[str, dict]] = {}
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_root = Path(temporary_directory)
            for commit in commits:
                paths = [
                    line
                    for line in git_text(
                        "ls-tree", "-r", "--name-only", commit, "--", OWNED
                    ).splitlines()
                    if line
                ]
                obs_by_path = {}
                for path in paths:
                    if not path.endswith(".json"):
                        continue
                    proc = git("show", f"{commit}:{path}")
                    if proc.returncode != 0:
                        raise AssertionError(
                            f"cannot read blob {commit}:{path}: "
                            f"{proc.stderr.decode('utf-8', 'replace')}"
                        )
                    blob_path = temporary_root / "blob.json"
                    blob_path.write_bytes(proc.stdout)
                    text = blob_path.read_text(encoding="utf-8")
                    obs_by_path[path] = parse_post_2023_observations(
                        text, f"{commit}:{path}"
                    )
                commit_observations[commit] = obs_by_path

        observation_commits = []
        for commit in commits:
            parent_line = git_text("rev-list", "--parents", "-n", "1", commit).strip()
            tokens = parent_line.split()
            parents = tokens[1:]
            parent_observations = (
                commit_observations.get(parents[0], {}) if parents else {}
            )
            current_observations = commit_observations.get(commit, {})
            changed = []
            for path, mapping in current_observations.items():
                previous = parent_observations.get(path, {})
                if mapping and mapping != previous:
                    changed.append((path, mapping))
            if changed:
                observation_commits.append((commit, changed))

        has_numeric_post_2023 = any(
            math.isfinite(value)
            for _, changed in observation_commits
            for _, mapping in changed
            for (_, period), value in mapping.items()
            if period > "2023-12"
        )
        assert observation_commits and has_numeric_post_2023, (
            "control assertion failed: no commit introducing or changing stored "
            "post-2023 numeric observations was found"
        )

        for commit, changed in observation_commits:
            detail = summarize_changed(changed)
            if commit == design_commit:
                raise AssertionError(
                    f"strict ordering fails: design commit {design_commit} itself "
                    f"introduces post-2023 observations: {detail}"
                )
            proc = git("merge-base", "--is-ancestor", design_commit, commit)
            if proc.returncode != 0:
                raise AssertionError(
                    f"strict ordering fails: post-2023 observation commit {commit} "
                    f"is not a descendant of design commit {design_commit}; "
                    f"observations: {detail}"
                )
    finally:
        restore_network_guards(originals)

    assert not tripped, f"network guard tripped: {tripped!r}"
    print(
        f"ok: design commit {design_commit} precedes "
        f"{len(observation_commits)} post-2023 observation commit(s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
