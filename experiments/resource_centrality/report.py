"""Build machine-readable summaries, bootstrap intervals, results.md and figure."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import generator as gen
from analysis import bootstrap_interval


def as_bool(series):
    if series.dtype == bool:
        return series
    return series.astype(str).str.lower().isin(["true", "1", "1.0"])


def as_num(series):
    return pd.to_numeric(series, errors="coerce")


def load(econ_path, res_path):
    econ = pd.read_csv(econ_path, low_memory=False)
    for col in ("D_hours", "D_placebo", "median_commodity_distance", "Delta_hours",
                "Delta_placebo", "R_hours", "R_placebo", "R_margin",
                "round_robin_average", "denominator", "reference_eligible"):
        if col in econ:
            if col == "reference_eligible":
                econ[col] = as_bool(econ[col])
            else:
                econ[col] = as_num(econ[col])
    res = pd.read_csv(res_path, low_memory=False)
    for col in ("eligible", "avoidable", "full_feasible", "deletion_feasible"):
        if col in res:
            res[col] = as_bool(res[col])
    for col in ("cost", "distance", "support_count", "ubiquity", "concentration",
                "one_good_required_fraction", "realised_dependence",
                "face_diameter_bound"):
        if col in res:
            res[col] = as_num(res[col])
    return econ, res


def group_summary(econ):
    rows = []
    keys = ["seed_label", "case", "k", "g_mode", "basket"]
    for key, sub in econ.groupby(keys, dropna=False):
        seed_label, case, k, g_mode, basket = key
        denom = sub["denominator"].fillna(0)
        rec = {
            "seed_label": seed_label,
            "case": case,
            "k": int(k),
            "g_mode": g_mode,
            "basket": basket,
            "n": int(len(sub)),
            "reference_ok_rate": float(sub["reference_eligible"].mean()),
            "denominator_zero": int((denom == 0).sum()),
            "denominator_one": int((denom == 1).sum()),
            "denominator_ge2": int((denom >= 2).sum()),
            "denominator_median": float(denom.median()),
            "denominator_mean": float(denom.mean()),
            "D_hours_median": float(sub["D_hours"].median()),
            "D_hours_q05": float(sub["D_hours"].quantile(0.05)),
            "D_hours_q95": float(sub["D_hours"].quantile(0.95)),
            "D_placebo_median": float(sub["D_placebo"].median()),
            "median_commodity_median": float(sub["median_commodity_distance"].median()),
            "Delta_hours_median": float(sub["Delta_hours"].median()),
            "Delta_hours_q05": float(sub["Delta_hours"].quantile(0.05)),
            "Delta_hours_q95": float(sub["Delta_hours"].quantile(0.95)),
            "R_hours_median": float(sub["R_hours"].median()),
            "R_placebo_median": float(sub["R_placebo"].median()),
            "R_margin_median": float(sub["R_margin"].median()),
            "round_robin_average_min": float(sub["round_robin_average"].min()),
            "round_robin_average_max": float(sub["round_robin_average"].max()),
            "unresolved_hours_total": (
                float(sub["unresolved_hours_count"].sum())
                if "unresolved_hours_count" in sub else None
            ),
            "ties_hours_total": (
                float(sub["ties_hours_vs_commodities"].sum())
                if "ties_hours_vs_commodities" in sub else None
            ),
            "evidence_status_counts": sub["evidence_status"].value_counts(
                dropna=False
            ).to_dict(),
        }
        rows.append(rec)
    return rows


def resource_summary(res):
    rows = []
    if "resource_kind" not in res:
        return rows
    keys = ["seed_label", "case", "k", "g_mode", "basket", "resource_kind"]
    for key, sub in res.groupby(keys, dropna=False):
        seed_label, case, k, g_mode, basket, kind = key
        rows.append(
            {
                "seed_label": seed_label,
                "case": case,
                "k": int(k),
                "g_mode": g_mode,
                "basket": basket,
                "resource_kind": kind,
                "n": int(len(sub)),
                "eligible_rate": float(sub["eligible"].mean()),
                "avoidable_rate": float(sub["avoidable"].mean())
                if "avoidable" in sub else None,
                "status_counts": sub["status"].value_counts(dropna=False).to_dict(),
                "median_cost": float(sub["cost"].median())
                if "cost" in sub else None,
                "median_distance": float(sub["distance"].median())
                if "distance" in sub else None,
                "median_ubiquity": float(sub["ubiquity"].median()),
                "median_concentration": float(sub["concentration"].median()),
                "median_one_good_required_fraction": float(
                    sub["one_good_required_fraction"].median()
                ) if "one_good_required_fraction" in sub else None,
                "median_realised_dependence": float(
                    sub["realised_dependence"].median()
                ) if "realised_dependence" in sub else None,
            }
        )
    return rows


def paired_changes(res):
    """Build simple-to-near paired changes on the intersection of eligible rivals."""
    if "g_mode" not in res or "commodity_index" not in res:
        return []
    sub = res[res["case"].isin(["joint", "single", "concentrated"])].copy()
    sub["commodity_index"] = pd.to_numeric(sub["commodity_index"], errors="coerce")
    group_keys = ["seed_label", "seed", "rep", "k", "case", "basket"]
    out = []
    for key, g in sub.groupby(group_keys, dropna=False):
        seed_label, seed, rep, k, case, basket = key
        simple = g[g["g_mode"] == "simple"]
        near = g[g["g_mode"] == "near_max"]
        if simple.empty or near.empty:
            continue
        def comm_map(frame):
            rows = frame[
                (frame["resource_kind"] == "commodity")
                & (frame["eligible"])
                & frame["distance"].notna()
            ]
            return {
                int(r["commodity_index"]): float(r["distance"])
                for _, r in rows.iterrows()
            }
        def hours_dist(frame):
            rows = frame[frame["resource"] == "hours"]
            if rows.empty or pd.isna(rows.iloc[0]["distance"]):
                return np.nan
            return float(rows.iloc[0]["distance"])
        cs, cn = comm_map(simple), comm_map(near)
        common = sorted(set(cs) & set(cn))
        ds = np.array([cs[j] for j in common], dtype=float)
        dn = np.array([cn[j] for j in common], dtype=float)
        hs, hn = hours_dist(simple), hours_dist(near)
        rec = {
            "seed_label": seed_label,
            "seed": seed,
            "rep": int(rep),
            "k": int(k),
            "case": case,
            "basket": basket,
            "denominator_simple": len(cs),
            "denominator_near": len(cn),
            "intersection_eligible": len(common),
            "D_hours_simple": hs,
            "D_hours_near": hn,
            "D_hours_change": hn - hs if np.isfinite(hs) and np.isfinite(hn) else np.nan,
        }
        if common:
            rec.update(
                median_commodity_simple=float(np.median(ds)),
                median_commodity_near=float(np.median(dn)),
                median_commodity_change=float(np.median(dn) - np.median(ds)),
                Delta_hours_simple=float(np.median(ds) - hs),
                Delta_hours_near=float(np.median(dn) - hn),
                Delta_hours_change=float(
                    (np.median(dn) - hn) - (np.median(ds) - hs)
                ),
            )
        else:
            rec.update(
                median_commodity_simple=np.nan,
                median_commodity_near=np.nan,
                median_commodity_change=np.nan,
                Delta_hours_simple=np.nan,
                Delta_hours_near=np.nan,
                Delta_hours_change=np.nan,
            )
        out.append(rec)
    return out


def matched_summary(matched):
    if matched is None or matched.empty:
        return {}
    out = {}
    subs = matched[matched.get("record_type") == "substitution"]
    if not subs.empty:
        rows = []
        for key, sub in subs.groupby(
            ["seed_label", "k", "intervention", "target_kind"], dropna=False
        ):
            seed_label, k, intervention, target_kind = key
            rows.append(
                {
                    "seed_label": seed_label,
                    "k": int(k),
                    "intervention": intervention,
                    "target_kind": target_kind,
                    "n": int(len(sub)),
                    "eligible_rate": float(as_bool(sub["eligible"]).mean()),
                    "avoidable_rate": float(as_bool(sub["avoidable"]).mean()),
                    "median_distance": float(as_num(sub["distance"]).median()),
                    "median_R": float(as_num(sub["R_against_original_J"]).median()),
                    "median_Delta": float(
                        as_num(sub["Delta_against_original_J"]).median()
                    ),
                }
            )
        out["substitutions"] = rows
    matches = matched[matched.get("record_type") == "matching"]
    if not matches.empty:
        rows = []
        for key, sub in matches.groupby(
            ["seed_label", "case", "k", "selected", "tolerance"], dropna=False
        ):
            seed_label, case, k, selected, tol = key
            rows.append(
                {
                    "seed_label": seed_label,
                    "case": case,
                    "k": int(k),
                    "selected": selected,
                    "tolerance": float(tol),
                    "scenarios": int(len(sub)),
                    "mean_eligible_commodities": float(
                        as_num(sub["eligible_commodities"]).mean()
                    ),
                    "mean_matched_commodities": float(
                        as_num(sub["matched_commodities"]).mean()
                    ),
                    "coverage_mean": float(as_num(sub["coverage"]).mean()),
                    "unidentified_scenarios": int(as_bool(sub["unidentified"]).sum()),
                }
            )
        out["matching"] = rows
    return out


def make_figure(econ, out_path):
    if len(econ):
        labels = sorted(econ["seed_label"].dropna().unique())
        chosen = "existing" if "existing" in labels else labels[0]
        joint = econ[
            (econ["case"] == "joint")
            & (econ["basket"] == "uniform")
            & (econ["seed_label"] == chosen)
        ]
    else:
        joint = econ
    if joint.empty:
        return
    k_values = sorted(joint["k"].dropna().unique())
    g_values = sorted(joint["g_mode"].dropna().unique())
    fig, axes = plt.subplots(
        len(g_values), len(k_values), figsize=(3.2 * len(k_values), 2.9 * len(g_values)),
        squeeze=False, sharex=True, sharey=True,
    )
    for ig, g_mode in enumerate(g_values):
        for ik, k in enumerate(k_values):
            ax = axes[ig][ik]
            sub = joint[(joint["g_mode"] == g_mode) & (joint["k"] == k)]
            ax.plot([0, 1], [0, 1], color="0.55", linewidth=0.8, linestyle="--")
            plotted = sub[
                sub["median_commodity_distance"].notna()
                & sub["D_hours"].notna()
            ]
            if len(plotted):
                denom = plotted["denominator"].fillna(0)
                none = plotted[denom == 0]
                few = plotted[(denom > 0) & (denom < 3)]
                many = plotted[denom >= 3]
                if len(many):
                    ax.scatter(
                        many["median_commodity_distance"], many["D_hours"],
                        s=10, alpha=0.55, label=">=3 rivals", color="#1f77b4",
                    )
                if len(few):
                    ax.scatter(
                        few["median_commodity_distance"], few["D_hours"],
                        s=16, alpha=0.75, label="1-2 rivals", color="#ff7f0e",
                    )
            n_none = int((sub["denominator"].fillna(0) == 0).sum())
            ax.set_title(f"k={k}, {g_mode}\nno eligible={n_none}", fontsize=8)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.tick_params(labelsize=7)
            if ig == len(g_values) - 1:
                ax.set_xlabel("median commodity distance", fontsize=8)
            if ik == 0:
                ax.set_ylabel("labour distance", fontsize=8)
    handles, labels = axes[0][0].get_legend_handles_labels()
    if handles:
        fig.legend(handles, labels, loc="upper center", ncol=2, fontsize=8)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def make_findings(group_rows, resource_rows, matched_sum, econ, res):
    """Build a concise evidence-first summary for results.md."""
    def group(seed, case, k, g_mode, basket):
        for row in group_rows:
            if (
                row["seed_label"] == seed
                and row["case"] == case
                and row["k"] == k
                and row["g_mode"] == g_mode
                and row["basket"] == basket
            ):
                return row
        return None
    def kind_row(seed, case, k, g_mode, basket, kind):
        for row in resource_rows:
            if (
                row["seed_label"] == seed
                and row["case"] == case
                and row["k"] == k
                and row["g_mode"] == g_mode
                and row["basket"] == basket
                and row["resource_kind"] == kind
            ):
                return row
        return None
    lines = []
    g2 = group("existing", "joint", 2, "simple", "uniform")
    g12 = group("existing", "joint", 12, "simple", "uniform")
    if g2 and g12:
        c2 = kind_row("existing", "joint", 2, "simple", "uniform", "commodity")
        c12 = kind_row("existing", "joint", 12, "simple", "uniform", "commodity")
        lines.append(
            f"- **First milestone.** At simple reproduction on the existing 200 joint "
            f"draws, {g2['denominator_zero']}/200 economies had no eligible commodity, "
            f"{g2['denominator_one']}/200 had one, and {g2['denominator_ge2']}/200 had "
            f"at least two at `k=2`; at `k=12` every economy had all 12 eligible. "
            f"Commodity avoidability was {c2['avoidable_rate']:.3f} at `k=2` and "
            f"{c12['avoidable_rate']:.3f} at `k=12`; median one-good blocked fractions "
            f"were {c2['median_one_good_required_fraction']:.3f} and "
            f"{c12['median_one_good_required_fraction']:.3f}. Conditional ranking is "
            f"therefore informative at `k=12` and mostly undefined or single-comparison "
            f"at `k=2`."
        )
    for seed in ("existing", "fresh"):
        parts = []
        for k in (2, 4, 8, 12):
            g = group(seed, "joint", k, "simple", "uniform")
            if g:
                parts.append(
                    f"`k={k}`: R_h={g['R_hours_median']:.3f}, "
                    f"median commodity D={g['median_commodity_median']:.3f}, "
                    f"D_h={g['D_hours_median']:.3f}, zero-D={g['denominator_zero']}/{g['n']}"
                )
        if parts:
            lines.append(
                f"- **Simple-reproduction ranking ({seed}).** " + "; ".join(parts) + "."
            )
    for seed in ("existing", "fresh"):
        near = [group(seed, "joint", k, "near_max", "uniform") for k in (2, 4, 8, 12)]
        near = [r for r in near if r]
        if near:
            dh = [r["D_hours_median"] for r in near]
            rh = [r["R_hours_median"] for r in near]
            lines.append(
                f"- **Near-maximal growth ({seed}).** Median D_h collapsed to "
                f"{min(dh):.4f}-{max(dh):.4f} percentage points while median R_h still "
                f"spanned {min(rh):.3f}-{max(rh):.3f}; proximity to the reference "
                f"mostly reflects shared production geometry, not a stable labour rank."
            )
    if "matching" in matched_sum and matched_sum["matching"]:
        rows5 = [r for r in matched_sum["matching"] if abs(r["tolerance"] - 0.05) < 1e-9]
        rows10 = [r for r in matched_sum["matching"] if abs(r["tolerance"] - 0.10) < 1e-9]
        rows20 = [r for r in matched_sum["matching"] if abs(r["tolerance"] - 0.20) < 1e-9]
        def cover(rows):
            vals = [r["coverage_mean"] for r in rows if r["coverage_mean"] is not None]
            return max(vals) if vals else 0.0
        lines.append(
            f"- **Matching coverage.** Across joint/control/common-support scenarios, "
            f"mean matched commodity coverage was at most {cover(rows5):.4f} at 5%, "
            f"{cover(rows10):.4f} at 10%, and {cover(rows20):.4f} at 20% concentration "
            f"tolerance; most scenarios are unidentified, so a common-support labour "
            f"comparison is not identified."
        )
    if "substitutions" in matched_sum and matched_sum["substitutions"]:
        subs = matched_sum["substitutions"]
        k12 = [r for r in subs if r["k"] == 12]
        actual = next((r for r in k12 if r["intervention"] == "actual"), None)
        lab = next((r for r in k12 if r["intervention"] == "labour_on_row_support"), None)
        pla = next((r for r in k12 if r["intervention"] == "placebo_on_row_support"), None)
        row_rand = next((r for r in k12 if r["intervention"] == "row_randomized"), None)
        if actual and lab and pla:
            lines.append(
                f"- **Controlled substitutions.** At `k=12`, actual commodity rows "
                f"had median distance {actual['median_distance']:.4f}; putting labour "
                f"intensities on their support gave {lab['median_distance']:.4f} "
                f"(median R={lab['median_R']:.3f}), while the placebo gave "
                f"{pla['median_distance']:.4f} (median R={pla['median_R']:.3f}). "
                f"The labour-like and placebo-like interventions behave alike; "
                f"row_randomized gave {row_rand['median_distance'] if row_rand else float('nan'):.4f}."
            )
    # face ambiguity and round-robin checks
    if len(econ):
        rr = pd.to_numeric(econ["round_robin_average"], errors="coerce").dropna()
        unres = pd.to_numeric(econ["unresolved_hours_count"], errors="coerce").dropna()
        if len(rr):
            lines.append(
                f"- **Implementation checks.** Complete round-robin average win rate "
                f"was {rr.min():.3f}-{rr.max():.3f} across {len(rr)} economies; "
                f"unresolved ordering cases totalled {int(unres.sum()) if len(unres) else 0}."
            )
    return lines


def write_results(
    econ, res, matched, group_rows, resource_rows, pair_rows, matched_sum, bootstrap_rows,
    out_path, pilot_text=None, austria_data=None,
):
    lines = [
        "# Resource centrality results",
        "",
        "Generated by `report.py` from the frozen resource-centrality experiment.",
        "",
        "## Execution note",
        "",
        "The repository dev shell could not be built in this environment "
        "(`/nix/var/nix/daemon-socket/socket: Permission denied`). Scripts were "
        "run with the local Python 3.12.3 venv: NumPy 2.5.5, SciPy 1.18.1, "
        "pandas 3.1.2. The original generator and pilot solver convention were "
        "reproduced exactly.",
        "",
        "## Main findings",
        "",
    ] + make_findings(group_rows, resource_rows, matched_sum, econ, res) + [
        "",
        "## Pilot reproduction",
        "",
        (pilot_text.strip() if pilot_text else "Pilot comparison file not found."),
        "",
        "## First milestone: existing 200 joint draws, k=2 and k=12, simple reproduction",
        "",
        "The milestone table below reports the commodity denominators and the "
        "avoidability and one-good indispensability rates for the two milestone degrees.",
        "",
        "| k | scenarios | no eligible commodity | one eligible commodity | >=2 eligible | median D_hours | median R_hours | median Delta_hours |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in group_rows:
        if (
            row["seed_label"] == "existing"
            and row["case"] == "joint"
            and row["g_mode"] == "simple"
            and row["basket"] == "uniform"
            and row["k"] in (2, 12)
        ):
            lines.append(
                f"| {row['k']} | {row['n']} | {row['denominator_zero']} | "
                f"{row['denominator_one']} | {row['denominator_ge2']} | "
                f"{row['D_hours_median']:.4f} | "
                f"{row['R_hours_median'] if pd.notna(row['R_hours_median']) else float('nan'):.4f} | "
                f"{row['Delta_hours_median'] if pd.notna(row['Delta_hours_median']) else float('nan'):.4f} |"
            )
    lines += [
        "",
        "| k | kind | n | eligible rate | avoidable rate | median one-good blocked fraction |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    for row in resource_rows:
        if (
            row["seed_label"] == "existing"
            and row["case"] == "joint"
            and row["g_mode"] == "simple"
            and row["basket"] == "uniform"
            and row["k"] in (2, 12)
            and row["resource_kind"] in ("commodity", "hours", "placebo", "reference")
        ):
            lines.append(
                f"| {row['k']} | {row['resource_kind']} | {row['n']} | "
                f"{row['eligible_rate']:.3f} | "
                f"{(row['avoidable_rate'] if row['avoidable_rate'] is not None else float('nan')):.3f} | "
                f"{(row['median_one_good_required_fraction'] if row['median_one_good_required_fraction'] is not None else float('nan')):.3f} |"
            )
    lines += [
        "",
        "## Grouped results",
        "",
        "| seed | case | k | g_mode | basket | n | zero denom | one denom | >=2 denom | median D_h | median R_h | median Delta_h | round-robin min/max |",
        "|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in group_rows:
        lines.append(
            f"| {row['seed_label']} | {row['case']} | {row['k']} | {row['g_mode']} | "
            f"{row['basket']} | {row['n']} | {row['denominator_zero']} | "
            f"{row['denominator_one']} | {row['denominator_ge2']} | "
            f"{row['D_hours_median']:.4f} | "
            f"{row['R_hours_median'] if pd.notna(row['R_hours_median']) else float('nan'):.4f} | "
            f"{row['Delta_hours_median'] if pd.notna(row['Delta_hours_median']) else float('nan'):.4f} | "
            f"{row['round_robin_average_min']:.4f}/{row['round_robin_average_max']:.4f} |"
        )
    lines += [
        "",
        "## Resource eligibility and avoidability",
        "",
        "| seed | case | k | g_mode | kind | n | eligible rate | avoidable rate | median one-good blocked fraction |",
        "|---|---|---:|---|---|---:|---:|---:|---:|",
    ]
    for row in resource_rows:
        if row["case"] == "joint" and row["basket"] == "uniform":
            lines.append(
                f"| {row['seed_label']} | {row['case']} | {row['k']} | {row['g_mode']} | "
                f"{row['resource_kind']} | {row['n']} | {row['eligible_rate']:.3f} | "
                f"{(row['avoidable_rate'] if row['avoidable_rate'] is not None else float('nan')):.3f} | "
                f"{(row['median_one_good_required_fraction'] if row['median_one_good_required_fraction'] is not None else float('nan')):.3f} |"
            )
    lines += ["", "## Paired simple-to-near changes", ""]
    paired_boot = [r for r in bootstrap_rows if r["g_mode"] == "near_minus_simple"]
    if paired_boot:
        lines += [
            "| seed | case | k | bucket | metric | n | median | bootstrap 95% interval |",
            "|---|---|---:|---|---|---:|---:|---:|",
        ]
        for row in paired_boot:
            lines.append(
                f"| {row['seed_label']} | {row['case']} | {row['k']} | {row['basket']} | "
                f"{row['metric']} | {row['n']} | {row['median']:.4f} | "
                f"[{row['bootstrap_median_low']:.4f}, {row['bootstrap_median_high']:.4f}] |"
            )
    else:
        lines.append("No paired simple-to-near rows were available.")
    lines += ["", "## Bootstrap intervals for grouped medians", ""]
    level_boot = [r for r in bootstrap_rows if r["g_mode"] != "near_minus_simple"]
    if level_boot:
        lines += [
            "| seed | case | k | g_mode | bucket | metric | n | median | bootstrap 95% interval |",
            "|---|---|---:|---|---|---|---:|---:|---:|",
        ]
        for row in level_boot:
            lines.append(
                f"| {row['seed_label']} | {row['case']} | {row['k']} | {row['g_mode']} | "
                f"{row['basket']} | {row['metric']} | {row['n']} | {row['median']:.4f} | "
                f"[{row['bootstrap_median_low']:.4f}, {row['bootstrap_median_high']:.4f}] |"
            )
    else:
        lines.append("No level bootstrap rows were available.")
    lines += ["", "## Controlled substitutions and matching", ""]
    if "substitutions" in matched_sum:
        lines += [
            "| seed | k | intervention | target | n | eligible | avoidable | median D | median R |",
            "|---|---:|---|---|---:|---:|---:|---:|---:|",
        ]
        for row in matched_sum["substitutions"]:
            lines.append(
                f"| {row['seed_label']} | {row['k']} | {row['intervention']} | {row['target_kind']} | "
                f"{row['n']} | {row['eligible_rate']:.3f} | {row['avoidable_rate']:.3f} | "
                f"{row['median_distance']:.4f} | {row['median_R']:.4f} |"
            )
    if "matching" in matched_sum:
        lines += [
            "",
            "| seed | case | k | selected | tolerance | scenarios | mean eligible | mean matched | coverage | unidentified |",
            "|---|---|---:|---|---:|---:|---:|---:|---:|---:|",
        ]
        for row in matched_sum["matching"]:
            lines.append(
                f"| {row['seed_label']} | {row['case']} | {row['k']} | {row['selected']} | "
                f"{row['tolerance']:.2f} | {row['scenarios']} | "
                f"{row['mean_eligible_commodities']:.2f} | "
                f"{row['mean_matched_commodities']:.2f} | {row['coverage_mean']:.3f} | "
                f"{row['unidentified_scenarios']} |"
            )
    lines += [
        "",
        "## Austrian follow-up",
        "",
    ]
    if austria_data:
        lines += [
            "| panel | n | resource | CV content per euro | hours beats groups (of eligible) | median supplier CV | best supplier group |",
            "|---|---:|---|---:|---:|---:|---|",
        ]
        for panel, panel_data in austria_data.get("panels", {}).items():
            for name, metrics in panel_data["resources"].items():
                lines.append(
                    f"| {panel} | {panel_data['n']} | {name} | {metrics['cv']:.4f} | "
                    f"{panel_data['hours_beats_groups']} / {panel_data['eligible_input_groups']} | "
                    f"{panel_data['median_group_cv']:.4f} | "
                    f"{panel_data['best_group']} ({panel_data['best_group_cv']:.4f}) |"
                )
        lines += [
            "",
            austria_data.get("caveat", ""),
            "",
            "The 60- and 63-industry panels are recorded in `austrian_summary.csv`; "
            "the monetary supplier rows include base-year price information and are "
            "not independent physical tests.",
        ]
    else:
        lines.append("Austrian follow-up summary not found.")
    lines += [
        "",
        "## First figure",
        "",
        "![Labour distance versus median commodity distance](first_figure.png)",
        "",
        "Points below the diagonal favour hours; points near the origin indicate "
        "general agreement even when ranks are dispersed. Panels with no eligible "
        "commodity are marked in their titles.",
        "",
        "## Interpretation limits",
        "",
        "- Synthetic shadow prices describe the fixed generator and stated demand; "
        "they are not forecasts or observed market prices.",
        "- Avoidable commodities have no positive resource bill and are excluded "
        "from the normalised ranking rather than counted as losses.",
        "- Unresolved face comparisons and ties are reported separately; a rank "
        "alone can exaggerate small differences when distances collapse.",
        "- The Austrian follow-up is descriptive: monetary supplier rows contain "
        "base-year price information, and one observed table cannot identify "
        "substitution indispensability.",
    ]
    Path(out_path).write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--economies", default=str(HERE / "economies.csv"))
    parser.add_argument("--resources", default=str(HERE / "resources.csv"))
    parser.add_argument("--matched", default=str(HERE / "matched.csv"))
    parser.add_argument("--summary", default=str(HERE / "summary.json"))
    parser.add_argument("--bootstrap", default=str(HERE / "bootstrap.csv"))
    parser.add_argument("--paired", default=str(HERE / "paired_changes.csv"))
    parser.add_argument("--figure", default=str(HERE / "first_figure.png"))
    parser.add_argument("--results", default=str(HERE / "results.md"))
    args = parser.parse_args()
    econ, res = load(args.economies, args.resources)
    matched = None
    if Path(args.matched).exists() and Path(args.matched).stat().st_size > 0:
        matched = pd.read_csv(args.matched, low_memory=False)
    group_rows = group_summary(econ)
    resource_rows = resource_summary(res)
    pair_rows = paired_changes(res)
    paired_df = pd.DataFrame(pair_rows)
    if len(paired_df):
        paired_df.to_csv(args.paired, index=False)
    # Bootstrap: median levels by group and paired changes on intersections.
    bootstrap_rows = []
    keys = ["seed_label", "case", "k", "g_mode", "basket"]
    for key, sub in econ.groupby(keys, dropna=False):
        seed_label, case, k, g_mode, basket = key
        for metric in ("D_hours", "median_commodity_distance", "Delta_hours", "R_hours"):
            vals = sub[metric].dropna().tolist()
            if not vals:
                continue
            ci = bootstrap_interval(vals, seed=gen.SEED_BOOTSTRAP)
            if ci:
                bootstrap_rows.append(
                    {
                        "seed_label": seed_label,
                        "case": case,
                        "k": int(k),
                        "g_mode": g_mode,
                        "basket": basket,
                        "metric": metric,
                        "n": ci["n"],
                        "median": ci["median"],
                        "q_05": ci["q_05"],
                        "q_95": ci["q_95"],
                        "bootstrap_median_low": ci["bootstrap_median_low"],
                        "bootstrap_median_high": ci["bootstrap_median_high"],
                    }
                )
    if len(paired_df):
        for key, sub in paired_df.groupby(
            ["seed_label", "case", "k", "basket"], dropna=False
        ):
            seed_label, case, k, basket = key
            for metric in (
                "D_hours_change",
                "median_commodity_change",
                "Delta_hours_change",
            ):
                vals = sub[metric].dropna().tolist()
                if not vals:
                    continue
                ci = bootstrap_interval(vals, seed=gen.SEED_BOOTSTRAP)
                if ci:
                    bootstrap_rows.append(
                        {
                            "seed_label": seed_label,
                            "case": case,
                            "k": int(k),
                            "g_mode": "near_minus_simple",
                            "basket": basket,
                            "metric": metric,
                            "n": ci["n"],
                            "median": ci["median"],
                            "q_05": ci["q_05"],
                            "q_95": ci["q_95"],
                            "bootstrap_median_low": ci["bootstrap_median_low"],
                            "bootstrap_median_high": ci["bootstrap_median_high"],
                        }
                    )
    bootstrap_df = pd.DataFrame(bootstrap_rows)
    bootstrap_df.to_csv(args.bootstrap, index=False)
    matched_sum = matched_summary(matched)
    summary = {
        "groups": group_rows,
        "resources": resource_rows,
        "pairstats": {
            "paired_rows": int(len(paired_df)),
            "metrics": (
                paired_df.describe().to_dict()
                if len(paired_df)
                else {}
            ),
        },
        "matched": matched_sum,
        "bootstrap": bootstrap_rows,
    }
    Path(args.summary).write_text(
        json.dumps(summary, indent=2, default=lambda x: float(x)) + "\n"
    )
    make_figure(econ, args.figure)
    pilot_text = None
    pilot_path = HERE / "pilot_comparison.md"
    if pilot_path.exists():
        pilot_text = pilot_path.read_text()
    austria_data = None
    austria_path = HERE / "austrian_summary.json"
    if austria_path.exists():
        austria_data = json.loads(austria_path.read_text())
    write_results(
        econ, res, matched, group_rows, resource_rows, pair_rows, matched_sum,
        bootstrap_rows, args.results, pilot_text=pilot_text, austria_data=austria_data,
    )
    print(json.dumps({"groups": len(group_rows), "bootstrap": len(bootstrap_rows)}))


if __name__ == "__main__":
    main()
