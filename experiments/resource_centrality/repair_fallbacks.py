"""Recompute scenarios whose minimum-norm face previously fell back.

The first SLSQP pass failed on a small subset of optimal faces; min_norm_face
now falls back to trust-constr.  This script replaces those scenario rows in
the combined outputs without rerunning the full grid.
"""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import generator as gen
import analysis as ana

KEY_COLS = ("seed_label", "seed", "rep", "k", "case", "selected", "g_mode", "basket")


def norm_key(row):
    return tuple("" if row.get(k) in (None, "", "None") else str(row.get(k)) for k in KEY_COLS)


def _task(key):
    seed_label, seed, rep, k, case, selected_s, g_mode, basket = key
    seed, rep, k = int(seed), int(rep), int(k)
    selected = json.loads(selected_s) if selected_s and selected_s != "[ ]" else None
    base = gen.design(rep, seed=seed)
    rows, faces, econ, _ = ana.evaluate_scenario(
        base, seed_label, seed, rep, k, case, g_mode, basket,
        selected=selected, compute_faces=True, compute_one_good=True,
    )
    return rows, faces, econ


def replace_rows(path, affected, new_rows):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        fields = list(reader.fieldnames or [])
        kept = []
        for row in reader:
            if norm_key(row) not in affected:
                kept.append(row)
    seen = set(fields)
    for row in new_rows:
        for key in row:
            if key not in seen:
                seen.add(key)
                fields.append(key)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in kept:
            writer.writerow(row)
        for row in new_rows:
            writer.writerow(
                {
                    k: json.dumps(v, sort_keys=True) if isinstance(v, (list, dict)) else v
                    for k, v in row.items()
                }
            )
    tmp.replace(path)
    return len(kept) + len(new_rows)


def main():
    res_path = HERE / "resources.csv"
    affected = set()
    with res_path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row.get("face_status") == "min_norm_failed_fallback":
                affected.add(norm_key(row))
    print(f"{len(affected)} affected scenarios")
    with ProcessPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(_task, sorted(affected), chunksize=4))
    new_rows, new_faces, new_econs = [], [], []
    for rows, faces, econ in results:
        new_rows.extend(rows)
        new_faces.extend(faces)
        new_econs.append(econ)
    print(
        replace_rows(HERE / "resources.csv", affected, new_rows),
        "resources rows",
    )
    print(replace_rows(HERE / "faces.csv", affected, new_faces), "faces rows")
    print(replace_rows(HERE / "economies.csv", affected, new_econs), "economies rows")


if __name__ == "__main__":
    main()
