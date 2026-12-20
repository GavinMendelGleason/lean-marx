"""Combine raw run directories into the final experiment CSV outputs."""

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read_rows(path):
    if not path.exists() or path.stat().st_size == 0:
        return [], []
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader), list(reader.fieldnames or [])


def write_rows(path, rows, fieldnames=None):
    if fieldnames is None:
        fieldnames = []
        seen = set()
        for row in rows:
            for key in row:
                if key not in seen:
                    seen.add(key)
                    fieldnames.append(key)
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows -> {path}")


def combine(paths, out):
    rows = []
    fields = []
    seen = set()
    for path in paths:
        part, part_fields = read_rows(path)
        rows.extend(part)
        for key in part_fields:
            if key not in seen:
                seen.add(key)
                fields.append(key)
    write_rows(out, rows, fields)


def main():
    run_dirs = [
        "existing_joint",
        "existing_controls",
        "existing_uneven",
        "existing_one_good",
        "existing_common_support",
    ]
    if (HERE / "results" / "fresh_joint" / "economies.csv").exists():
        run_dirs.append("fresh_joint")
    combine(
        [HERE / "results" / d / "resources.csv" for d in run_dirs],
        HERE / "resources.csv",
    )
    combine(
        [HERE / "results" / d / "faces.csv" for d in run_dirs],
        HERE / "faces.csv",
    )
    combine(
        [HERE / "results" / d / "economies.csv" for d in run_dirs],
        HERE / "economies.csv",
    )
    matched_rows, matched_fields = [], []
    seen = set()
    # Substitutions from the matched runner; coverage from all runs.
    subs_path = HERE / "results" / "existing_matched" / "matched.csv"
    rows, fields = read_rows(subs_path)
    for row in rows:
        if row.get("record_type") != "substitution":
            continue
        matched_rows.append(row)
    for path in [
        HERE / "results" / "existing_joint" / "matching.csv",
        HERE / "results" / "existing_controls" / "matching.csv",
        HERE / "results" / "existing_common_support" / "matching.csv",
        HERE / "results" / "fresh_joint" / "matching.csv",
    ]:
        rows, fields = read_rows(path)
        matched_rows.extend(rows)
        for key in fields:
            if key not in seen:
                seen.add(key)
                matched_fields.append(key)
    for row in matched_rows:
        for key in row:
            if key not in seen:
                seen.add(key)
                matched_fields.append(key)
    # preserve a stable union including substitution fields
    subs_rows, subs_fields = read_rows(subs_path)
    all_fields = []
    fset = set()
    for key in subs_fields + matched_fields:
        if key not in fset:
            fset.add(key)
            all_fields.append(key)
    write_rows(HERE / "matched.csv", matched_rows, all_fields)


if __name__ == "__main__":
    main()
