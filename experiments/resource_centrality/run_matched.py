"""Run controlled substitutions and matching coverage on a frozen grid."""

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
    dataset_label, seed, rep, k, case, g_mode, basket, selected = args
    base = _design(rep, seed)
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
        compute_faces=False,
        compute_one_good=True,
    )
    subs = ana.controlled_substitutions(
        base,
        dataset_label,
        seed,
        rep,
        k,
        case,
        g_mode,
        basket,
        rows,
        econ,
        compute_faces=False,
        selected=selected,
    )
    matches = ana.matching_coverage(rows, econ)
    return subs, matches


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-label", default="existing")
    parser.add_argument("--seed", type=int, default=gen.SEED_EXISTING)
    parser.add_argument("--start-rep", type=int, default=0)
    parser.add_argument("--reps", type=int, default=200)
    parser.add_argument("--degrees", default="2,12")
    parser.add_argument("--cases", default="joint")
    parser.add_argument("--g-modes", default="simple")
    parser.add_argument("--baskets", default="uniform")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    degrees = [int(x) for x in args.degrees.split(",") if x]
    cases = [x for x in args.cases.split(",") if x]
    g_modes = [x for x in args.g_modes.split(",") if x]
    baskets = [x for x in args.baskets.split(",") if x]
    tasks = []
    for rep in range(args.start_rep, args.start_rep + args.reps):
        for k in degrees:
            for case in cases:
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
                                None,
                            )
                        )
    if args.limit:
        tasks = tasks[: args.limit]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"{len(tasks)} matched scenarios -> {out_dir}", flush=True)
    rows = []
    start = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, (subs, matches) in enumerate(pool.map(_task, tasks, chunksize=2)):
            rows.extend(subs)
            rows.extend(matches)
            if (i + 1) % 20 == 0 or i + 1 == len(tasks):
                print(f"{i + 1}/{len(tasks)}; {time.time() - start:.1f}s", flush=True)
    fieldnames = []
    seen = set()
    for row in rows:
        for key in row:
            if key not in seen:
                seen.add(key)
                fieldnames.append(key)
    with open(out_dir / "matched.csv", "w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    k: json.dumps(v, sort_keys=True) if isinstance(v, (list, dict)) else v
                    for k, v in row.items()
                }
            )
    print(json.dumps({"rows": len(rows), "seconds": round(time.time() - start, 2)}))


if __name__ == "__main__":
    main()
