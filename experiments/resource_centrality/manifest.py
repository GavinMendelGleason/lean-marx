"""Write the seed and provenance manifest for the experiment."""

import argparse
import csv
import hashlib
import json
import platform
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))

import generator as gen


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--economies", default=str(HERE / "economies.csv"))
    parser.add_argument("--out", default=str(HERE / "seed_manifest.json"))
    args = parser.parse_args()
    versions = {"python": platform.python_version()}
    for module in ("numpy", "scipy", "pandas"):
        try:
            versions[module] = __import__(module).__version__
        except Exception as exc:
            versions[module] = f"unavailable: {exc}"
    counts = {}
    if Path(args.economies).exists():
        with open(args.economies, newline="") as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            key = (row.get("seed_label"), row.get("case"), row.get("g_mode"), row.get("basket"))
            counts[str(key)] = counts.get(str(key), 0) + 1
    inputs = {}
    for name in (
        "docs/labour-resource-comparison-plan.md",
        "docs/sparse-von-neumann.zip",
        "docs/random-feasible-economies.zip",
    ):
        path = ROOT / name
        if path.exists():
            inputs[name] = sha256(path)
    manifest = {
        "seeds": {
            "existing": gen.SEED_EXISTING,
            "fresh": gen.SEED_FRESH,
            "bootstrap": gen.SEED_BOOTSTRAP,
        },
        "generator": {
            "n": gen.N,
            "m": gen.M,
            "degrees": list(gen.DEGREES),
            "cases": list(gen.CASES),
        },
        "input_sha256": inputs,
        "software": versions,
        "scenario_counts": counts,
        "outputs": {
            name: sha256(HERE / name)
            for name in (
                "resources.csv",
                "faces.csv",
                "economies.csv",
                "matched.csv",
                "bootstrap.csv",
                "summary.json",
                "resources.csv.gz",
                "faces.csv.gz",
            )
            if (HERE / name).exists()
        },
    }
    Path(args.out).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"out": args.out, "scenario_groups": len(counts)}))


if __name__ == "__main__":
    main()
