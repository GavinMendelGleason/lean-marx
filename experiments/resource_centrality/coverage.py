"""Compute matching coverage rows from a resources.csv file."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

SCENARIO_KEYS = (
    "seed_label",
    "seed",
    "rep",
    "k",
    "case",
    "selected",
    "g_mode",
    "g_value",
    "basket",
)


def parse_bool(value):
    if isinstance(value, bool):
        return value
    return str(value).lower() == "true"


def parse_float(value):
    if value in ("", None, "None"):
        return None
    return float(value)


def parse_int(value):
    if value in ("", None, "None"):
        return None
    return int(float(value))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--resources", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--tolerances", default="0.05,0.1,0.2")
    args = parser.parse_args()
    tolerances = [float(x) for x in args.tolerances.split(",") if x]
    groups = defaultdict(list)
    with open(args.resources, newline="") as stream:
        for row in csv.DictReader(stream):
            key = tuple(row.get(k, "") for k in SCENARIO_KEYS)
            groups[key].append(row)
    out_rows = []
    for key, rows in groups.items():
        scenario = dict(zip(SCENARIO_KEYS, key))
        h = None
        commodities = []
        for row in rows:
            row["eligible"] = parse_bool(row.get("eligible", False))
            row["support_count"] = parse_int(row.get("support_count"))
            row["one_good_blocked"] = parse_int(row.get("one_good_blocked"))
            row["concentration"] = parse_float(row.get("concentration"))
            if row.get("resource") == "hours":
                h = row
            if row.get("resource_kind") == "commodity":
                commodities.append(row)
        if h is None or not h["eligible"]:
            continue
        eligible = [r for r in commodities if r["eligible"]]
        for tol in tolerances:
            matched = []
            for r in eligible:
                conc_ok = (
                    h["concentration"] is not None
                    and r["concentration"] is not None
                    and abs(r["concentration"] - h["concentration"])
                    <= tol * abs(h["concentration"])
                )
                if (
                    conc_ok
                    and r["support_count"] == h["support_count"]
                    and r["one_good_blocked"] == h["one_good_blocked"]
                ):
                    matched.append(r)
            out_rows.append(
                {
                    **scenario,
                    "record_type": "matching",
                    "tolerance": tol,
                    "eligible_commodities": len(eligible),
                    "matched_commodities": len(matched),
                    "coverage": len(matched) / len(eligible) if eligible else None,
                    "unidentified": len(matched) == 0,
                    "hours_support": h["support_count"],
                    "hours_one_good_blocked": h["one_good_blocked"],
                    "hours_concentration": h["concentration"],
                }
            )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = []
    seen = set()
    for row in out_rows:
        for k in row:
            if k not in seen:
                seen.add(k)
                fieldnames.append(k)
    with open(out_path, "w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in out_rows:
            writer.writerow(
                {
                    k: json.dumps(v, sort_keys=True) if isinstance(v, (list, dict)) else v
                    for k, v in row.items()
                }
            )
    print(json.dumps({"groups": len(groups), "rows": len(out_rows)}))


if __name__ == "__main__":
    main()
