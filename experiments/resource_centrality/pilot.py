"""Reproduce the 200-draw sparse von Neumann pilot (seed 20261220)."""

import argparse
import csv
import io
import json
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))

import generator as gen
import valuation as val


def _one(task):
    rep, k = task
    base = gen.design(rep, seed=gen.SEED_EXISTING)
    A, B = gen.technology(base, k, "joint")
    h, r, c = base[4]
    target = int(base[5])
    g, _, _ = val.frontier(A, B)
    row = {"rep": rep, "k": k, "alpha": g}
    for name, f in (("static", 1.0 / g), ("near", 0.99)):
        labour, rival, price, commodity = [
            val.shadow_original(A, B, g * f, z) for z in (h, r, c, A[target])
        ]
        row[f"{name}_labour"] = val.tv(labour, price)
        row[f"{name}_rival"] = val.tv(rival, price)
        row[f"{name}_commodity"] = (
            None if commodity is None else val.tv(commodity, price)
        )
        row[f"{name}_zero"] = int(commodity is None)
        row[f"{name}_win"] = float(row[f"{name}_labour"] < row[f"{name}_rival"])
    return row


def load_archived_joint_rows():
    archive = ROOT / "docs" / "sparse-von-neumann.zip"
    if not archive.exists():
        return {}
    with zipfile.ZipFile(archive) as zf:
        text = zf.read("runs.csv").decode("utf-8")
    rows = {}
    for row in csv.DictReader(io.StringIO(text)):
        if row["case"] != "joint":
            continue
        key = (int(row["rep"]), int(row["k"]))
        rows[key] = row
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--reps", type=int, default=200)
    parser.add_argument("--out", default=str(HERE / "pilot_reproduction.csv"))
    parser.add_argument("--comparison", default=str(HERE / "pilot_comparison.md"))
    args = parser.parse_args()
    tasks = [(rep, k) for rep in range(args.reps) for k in gen.DEGREES]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(_one, tasks, chunksize=8))
    rows.sort(key=lambda r: (r["rep"], r["k"]))
    fieldnames = list(rows[0].keys())
    with open(args.out, "w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    archived = load_archived_joint_rows()
    comparisons = []
    if archived:
        max_diff = 0.0
        compared = 0
        for row in rows:
            old = archived.get((row["rep"], row["k"]))
            if not old:
                continue
            compared += 1
            for key in ("alpha", "static_labour", "static_rival", "near_labour", "near_rival"):
                if old[key] not in ("", "None"):
                    max_diff = max(max_diff, abs(float(old[key]) - float(row[key])))
            assert int(old["static_zero"]) == row["static_zero"]
        comparisons.append(
            dict(compared=compared, max_abs_diff=max_diff)
        )
    summary = []
    for k in gen.DEGREES:
        sub = [r for r in rows if r["k"] == k]
        summary.append(
            {
                "k": k,
                "draws": len(sub),
                "static_wins": sum(r["static_win"] for r in sub),
                "static_win_rate": float(np.mean([r["static_win"] for r in sub])),
                "near_wins": sum(r["near_win"] for r in sub),
                "near_win_rate": float(np.mean([r["near_win"] for r in sub])),
                "zero_cost_goods": sum(r["static_zero"] for r in sub),
                "median_static_labour": float(
                    np.median([r["static_labour"] for r in sub])
                ),
                "median_static_rival": float(
                    np.median([r["static_rival"] for r in sub])
                ),
            }
        )
    lines = [
        "# Pilot reproduction: 200 joint-production base draws (seed 20261220)",
        "",
        "Original solver convention: `experiment.py` from "
        "`docs/sparse-von-neumann.zip`, using `shadow_original` at simple "
        "reproduction (`g = 1/g*`) and near maximal growth (`0.99`).",
        "",
        "| k | draws | static win rate | near win rate | zero-cost goods | median static labour | median static rival |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summary:
        lines.append(
            f"| {s['k']} | {s['draws']} | {s['static_win_rate']:.3f} | "
            f"{s['near_win_rate']:.3f} | {s['zero_cost_goods']} | "
            f"{s['median_static_labour']:.6f} | {s['median_static_rival']:.6f} |"
        )
    lines += ["", "## Archived comparison", ""]
    if comparisons:
        c = comparisons[0]
        lines.append(
            f"Compared {c['compared']} archived joint rows; maximum absolute "
            f"difference in `alpha`, `static_labour`, `static_rival`, "
            f"`near_labour`, `near_rival` was `{c['max_abs_diff']:.3e}`; "
            "all `static_zero` totals matched."
        )
    else:
        lines.append("No archived pilot rows were available for comparison.")
    Path(args.comparison).write_text("\n".join(lines) + "\n")
    print(json.dumps({"summary": summary, "comparison": comparisons}, indent=2))


if __name__ == "__main__":
    main()
