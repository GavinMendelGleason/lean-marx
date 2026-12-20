"""Run a frozen grid of resource-centrality scenarios."""

import argparse
import csv
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import generator as gen
import analysis as ana


@lru_cache(maxsize=64)
def _design(rep, seed):
    return gen.design(rep, seed=seed)


def _task(args):
    (
        dataset_label,
        seed,
        rep,
        k,
        case,
        g_mode,
        basket,
        selected_mode,
        compute_faces,
        compute_one_good,
    ) = args
    base = _design(rep, seed)
    selected = None
    if case == "common_support":
        target = int(base[5])
        if selected_mode == "target":
            selected = [target]
        elif selected_mode == "target_pair":
            selected = [target, (target + 1) % gen.N]
        else:
            raise ValueError(selected_mode)
    rows, faces, econ, _ = ana.evaluate_scenario(
        base,
        dataset_label,
        seed,
        rep,
        k,
        case,
        g_mode,
        basket,
        selected=selected,
        compute_faces=compute_faces,
        compute_one_good=compute_one_good,
    )
    return rows, faces, econ


def parse_list(value, cast=str):
    if value == "":
        return []
    return [cast(x) for x in value.split(",") if x != ""]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-label", default="existing")
    parser.add_argument("--seed", type=int, default=gen.SEED_EXISTING)
    parser.add_argument("--start-rep", type=int, default=0)
    parser.add_argument("--reps", type=int, default=200)
    parser.add_argument("--degrees", default="2,4,8,12")
    parser.add_argument("--cases", default="joint")
    parser.add_argument("--g-modes", default="simple")
    parser.add_argument("--baskets", default="uniform")
    parser.add_argument("--selected-modes", default="target")
    parser.add_argument("--compute-faces", type=int, default=1)
    parser.add_argument("--compute-one-good", type=int, default=1)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    degrees = parse_list(args.degrees, int)
    cases = parse_list(args.cases)
    g_modes = parse_list(args.g_modes)
    baskets = parse_list(args.baskets)
    selected_modes = parse_list(args.selected_modes)
    tasks = []
    for rep in range(args.start_rep, args.start_rep + args.reps):
        for k in degrees:
            for case in cases:
                if case == "common_support":
                    if k == 12:
                        continue
                    modes = [m for m in selected_modes]
                    if k < 4:
                        modes = [m for m in modes if m == "target"]
                else:
                    modes = [None]
                for selected_mode in modes:
                    for g_mode in g_modes:
                        for basket in baskets:
                            tasks.append(
                                (
                                    args.dataset_label,
                                    args.seed,
                                    rep,
                                    k,
                                    case,
                                    g_mode,
                                    basket,
                                    selected_mode,
                                    bool(args.compute_faces),
                                    bool(args.compute_one_good),
                                )
                            )
    if args.limit:
        tasks = tasks[: args.limit]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"{len(tasks)} scenarios -> {out_dir}", flush=True)
    all_rows, all_faces, all_econs = [], [], []
    start = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, (rows, faces, econ) in enumerate(pool.map(_task, tasks, chunksize=4)):
            all_rows.extend(rows)
            all_faces.extend(faces)
            all_econs.append(econ)
            if (i + 1) % 100 == 0 or i + 1 == len(tasks):
                print(
                    f"{i + 1}/{len(tasks)} scenarios; {time.time() - start:.1f}s",
                    flush=True,
                )

    def write_csv(path, rows):
        if not rows:
            path.write_text("")
            return
        fieldnames = []
        seen = set()
        for row in rows:
            for key in row:
                if key not in seen:
                    seen.add(key)
                    fieldnames.append(key)
        with open(path, "w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                clean = {}
                for key, val in row.items():
                    if isinstance(val, (list, dict)):
                        clean[key] = json.dumps(val, sort_keys=True)
                    else:
                        clean[key] = val
                writer.writerow(clean)

    write_csv(out_dir / "resources.csv", all_rows)
    write_csv(out_dir / "faces.csv", all_faces)
    write_csv(out_dir / "economies.csv", all_econs)
    print(
        json.dumps(
            {
                "scenarios": len(all_econs),
                "resources": len(all_rows),
                "faces": len(all_faces),
                "seconds": round(time.time() - start, 2),
                "out_dir": str(out_dir),
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
