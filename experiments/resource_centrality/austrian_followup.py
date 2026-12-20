"""Summarise the existing Austrian 2019 table for the resource comparison.

Reads the fixed-technique companion archive directly; writes the 60- and
63-industry panel summaries.  This is a descriptive follow-up, not a test of
substitution indispensability (which requires independent process data).
"""

import argparse
import csv
import io
import json
import zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent


def _read_zip_csv(zf, name):
    text = zf.read(name).decode("utf-8")
    return list(csv.reader(io.StringIO(text)))


def load_archive(path):
    with zipfile.ZipFile(path) as zf:
        fields, *rows = _read_zip_csv(zf, "data/components.csv")
        codes = [row[0] for row in rows]
        d = dict(zip(fields[1:], np.array([r[1:] for r in rows], float).T))
        assert len(codes) == len(set(codes)) == 74
        assert np.array_equal(d["own"] + d["employee"], d["hours"])
        assert np.min(d["employee"]) > 0

        def square(name):
            header, *matrix = _read_zip_csv(zf, f"data/{name}.csv")
            assert header[1:] == codes == [r[0] for r in matrix]
            return np.array([r[1:] for r in matrix], float)

        supply = square("supply")
        use = square("use")
        imports = square("imports")
        output = supply.sum(0)
        flows = (supply.T / supply.sum(1)) @ (use - imports)
        mapping = _read_zip_csv(zf, "data/mapping.csv")[1:]
        keys = sorted(set(r[1] for r in mapping))
        R = np.array([[k == group for k in keys] for _, group in mapping], float)
        n = len(keys)
        X = R.T @ output
        A = (R.T @ flows @ R) / X
        G = np.linalg.inv(np.eye(n) - A.T)
        pay = d["wages"] + d["soc"]
        hours = (R.T @ d["hours"]) / X
        hdr, *records = _read_zip_csv(zf, "data/energy.csv")
        energy = {r[0]: dict(zip(hdr[1:], r[1:])) for r in records}

        def series(col):
            return np.array([float(energy[k][col]) for k in keys])

        net = series("NETDOM_EUSE")
        bases = {
            "hours": hours,
            "compensation": (R.T @ pay) / X,
            "electricity": series("P26") / X,
            "petroleum": sum(series(f"P{i}") for i in range(14, 22)) / X,
            "crude": series("P12") / X,
            "net_energy": net / X,
            "energy_purpose": series("NETDOM_EUSE_EP") / X,
        }
    return np.array(keys), X, A, G, bases


def cv(a):
    return float(np.std(a) / np.mean(a))


def panel_summary(keys, A, G, bases, mask):
    rows = (A @ G.T)[:, mask]
    nonzero = rows.sum(1) > 1e-11
    scores = np.std(rows[nonzero], axis=1) / np.mean(rows[nonzero], axis=1)
    hours_cv = cv((G @ bases["hours"])[mask])
    resources = {
        name: {
            "cv": cv((G @ vec)[mask]),
            "min": float(np.min((G @ vec)[mask])),
            "max": float(np.max((G @ vec)[mask])),
        }
        for name, vec in bases.items()
    }
    beating = {
        str(code): float(score)
        for code, score in zip(keys[nonzero], scores)
        if score <= hours_cv
    }
    return {
        "n": int(mask.sum()),
        "hours_cv": hours_cv,
        "resources": resources,
        "eligible_input_groups": int(nonzero.sum()),
        "hours_beats_groups": int((scores > hours_cv).sum()),
        "best_group": str(keys[nonzero][np.argmin(scores)]),
        "best_group_cv": float(np.min(scores)),
        "groups_beating_hours": beating,
        "median_group_cv": float(np.median(scores)),
        "excluded_groups": [str(k) for k in keys[~nonzero]],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--archive", default=str(ROOT / "docs" / "random-feasible-economies.zip")
    )
    parser.add_argument("--out-json", default=str(HERE / "austrian_summary.json"))
    parser.add_argument("--out-csv", default=str(HERE / "austrian_summary.csv"))
    args = parser.parse_args()
    keys, X, A, G, bases = load_archive(args.archive)
    broad = ~np.isin(keys, ["D", "T", "C19"])
    all_mask = np.ones(len(keys), dtype=bool)
    result = {
        "source": "docs/random-feasible-economies.zip data (2019 Austrian domestic table)",
        "spectral_radius": float(max(abs(np.linalg.eigvals(A)))),
        "panels": {
            "broad_60": panel_summary(keys, A, G, bases, broad),
            "all_63": panel_summary(keys, A, G, bases, all_mask),
        },
        "caveat": (
            "Monetary supplier rows contain base-year price information; the "
            "single observed table has no substitution data, so indispensability "
            "under alternative techniques is unobserved."
        ),
    }
    Path(args.out_json).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    rows = []
    for panel, summary in result["panels"].items():
        for name, metrics in summary["resources"].items():
            rows.append(
                {
                    "panel": panel,
                    "n": summary["n"],
                    "resource": name,
                    "cv": metrics["cv"],
                    "min": metrics["min"],
                    "max": metrics["max"],
                    "hours_beats_groups": summary["hours_beats_groups"],
                    "eligible_input_groups": summary["eligible_input_groups"],
                    "median_group_cv": summary["median_group_cv"],
                    "best_group": summary["best_group"],
                    "best_group_cv": summary["best_group_cv"],
                }
            )
    fieldnames = list(rows[0].keys())
    with open(args.out_csv, "w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"panels": list(result["panels"])}, indent=2))


if __name__ == "__main__":
    main()
