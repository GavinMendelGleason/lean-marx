"""Scenario evaluation, ranking, controlled substitutions and matching."""

import json
import math
import numpy as np

from generator import N, M, common_support_technology, technology
from valuation import (
    ACTIVE_TOL,
    CHECK_TOL,
    COST_TOL,
    TIE_TOL,
    concentration,
    deletion_test,
    distance_to_reference,
    face_ranges,
    feasibility,
    frontier,
    min_norm_face,
    network_position,
    one_good_deletion_counts,
    share_vector,
    solve_cost,
    support_count,
    ubiquity,
)


def basket_definition(name, n=N):
    if name == "uniform":
        return np.ones(n)
    if name == "uneven":
        return np.arange(1, n + 1, dtype=float)
    if name.startswith("one_good:"):
        i = int(name.split(":", 1)[1])
        d = np.zeros(n)
        d[i] = 1.0
        return d
    raise ValueError(f"unknown basket {name!r}")


def get_technology(base, k, case, selected=None):
    if case == "common_support":
        if selected is None:
            selected = [int(base[5])]
        return common_support_technology(base, k, selected)
    return technology(base, k, case)


def resource_vectors(A, base):
    n, m = A.shape
    h, r, c = base[4]
    rows = [
        dict(name="reference", kind="reference", commodity_index=None, vector=c),
        dict(name="hours", kind="hours", commodity_index=None, vector=h),
        dict(name="placebo", kind="placebo", commodity_index=None, vector=r),
    ]
    for j in range(n):
        rows.append(
            dict(
                name=f"commodity_{j:02d}",
                kind="commodity",
                commodity_index=j,
                vector=A[j, :].copy(),
            )
        )
    return rows


def _resource_metrics(A, vec, support_tol=0.0):
    return {
        "support_count": support_count(vec, support_tol),
        "ubiquity": ubiquity(vec, support_tol),
        "concentration": concentration(vec),
        "network_position": network_position(A, vec, support_tol),
    }


def _face_json(ranges):
    if ranges is None:
        return None
    return json.dumps(
        {
            "min": [round(float(x), 12) for x in ranges["mins"]],
            "max": [round(float(x), 12) for x in ranges["maxs"]],
        },
        sort_keys=True,
    )


def _share_json(share):
    if share is None:
        return None
    return json.dumps([round(float(x), 12) for x in share])


def evaluate_resource(
    A,
    B,
    g,
    d,
    q,
    vec,
    name,
    kind,
    commodity_index,
    full_feasible,
    full_one_good,
    ref_share,
    ref_plan_x,
    compute_faces=True,
    compute_one_good=True,
    support_tol=0.0,
    precomputed_sol=None,
):
    n, m = A.shape
    M = B - g * A
    metrics = _resource_metrics(A, vec, support_tol)
    base = {
        "resource": name,
        "resource_kind": kind,
        "commodity_index": commodity_index,
        "full_feasible": bool(full_feasible),
        "support_count": metrics["support_count"],
        "ubiquity": metrics["ubiquity"],
        "concentration": metrics["concentration"],
        "network_position": metrics["network_position"],
        "solver_status": None,
        "status": None,
        "cost": None,
        "dual_cost": None,
        "primal_dual_gap": None,
        "primal_violation": None,
        "dual_violation": None,
        "deletion_feasible": None,
        "deletion_status": None,
        "avoidable": None,
        "eligible": False,
        "distance": None,
        "face_status": None,
        "face_diameter_bound": None,
        "face_min": None,
        "face_max": None,
        "share_norm": None,
        "one_good_evaluated": None,
        "one_good_blocked": None,
        "one_good_required_fraction": None,
        "realised_dependence": None,
    }
    if not full_feasible:
        base["status"] = "order_infeasible"
        return base, None
    sol = precomputed_sol if precomputed_sol is not None else solve_cost(A, B, g, vec, d)
    base.update(
        solver_status=sol["status"],
        cost=sol["cost"],
        dual_cost=sol["dual_cost"],
        primal_dual_gap=sol["primal_dual_gap"],
        primal_violation=sol["primal_violation"],
        dual_violation=sol["dual_violation"],
    )
    deletion = deletion_test(A, B, g, vec, d, support_tol=support_tol)
    base.update(
        deletion_feasible=deletion["deletion_feasible"],
        deletion_status=deletion["deletion_status"],
    )
    avoidable = bool(deletion["deletion_feasible"])
    base["avoidable"] = avoidable
    if compute_one_good:
        og = one_good_deletion_counts(
            A, B, g, vec, full_feasible_orders=full_one_good, support_tol=support_tol
        )
        base.update(
            one_good_evaluated=og["one_good_evaluated"],
            one_good_blocked=og["one_good_blocked"],
            one_good_required_fraction=og["one_good_blocked_fraction"],
        )
    if ref_plan_x is not None:
        active = ref_plan_x > ACTIVE_TOL
        if active.any():
            base["realised_dependence"] = float(
                np.mean((vec > support_tol)[active])
            )
    eligible = (
        not avoidable
        and sol["status"] == "ok"
        and sol["cost"] is not None
        and sol["cost"] > COST_TOL
    )
    if sol["status"] != "ok":
        base["status"] = sol["status"]
    elif avoidable:
        base["status"] = "avoidable"
    elif sol["cost"] is not None and sol["cost"] <= COST_TOL:
        base["status"] = "zero_cost_without_deletion"
    else:
        base["status"] = "ok"
    base["eligible"] = bool(eligible)

    face = None
    if eligible:
        share = min_norm_face(M, vec, d, sol["cost"], q, sol["p"])
        if share is None:
            base["face_status"] = "min_norm_failed_fallback"
            share = share_vector(sol["p"], q)
        else:
            base["face_status"] = "ok"
        if share is None:
            base["eligible"] = False
            base["status"] = "share_failure"
        else:
            base["share_norm"] = _share_json(share)
            if ref_share is not None:
                base["distance"] = distance_to_reference(share, ref_share)
            if compute_faces:
                ranges = face_ranges(M, vec, d, sol["cost"], q, representative=share)
                if ranges is None:
                    base["face_status"] = "range_failure"
                else:
                    base["face_diameter_bound"] = ranges["diameter_bound"]
                    base["face_min"] = _share_json(ranges["mins"])
                    base["face_max"] = _share_json(ranges["maxs"])
                    face = dict(
                        resource=name,
                        resource_kind=kind,
                        commodity_index=commodity_index,
                        face_status=base["face_status"],
                        diameter_bound=ranges["diameter_bound"],
                        min_coordinates=ranges["mins"].tolist(),
                        max_coordinates=ranges["maxs"].tolist(),
                        representative=share.tolist(),
                    )
    return base, face


def rank_against(D, competitor_distances):
    """Return (R, Delta, wins, ties, losses) for one resource distance.

    Higher R and positive Delta favour the candidate: competitors with a
    larger distance lie farther from the reference.  Exact ties split half a
    point, using the frozen absolute tolerance TIE_TOL.
    """
    values = np.asarray(
        [v for v in competitor_distances if v is not None], dtype=float
    )
    if D is None or len(values) == 0:
        return None, None, None, None, None
    wins = int(np.sum(values > D + TIE_TOL))
    ties = int(np.sum(np.abs(values - D) <= TIE_TOL))
    losses = len(values) - wins - ties
    R = (wins + 0.5 * ties) / len(values)
    Delta = float(np.median(values) - D)
    return R, Delta, wins, ties, losses


def _round_robin(values):
    """Complete round robin; lower distance wins, ties split a point."""
    m = len(values)
    if m < 2:
        return {
            "count": m,
            "average_win_rate": None,
            "max_deviation": None,
            "tie_pairs": 0,
        }
    points = np.zeros(m)
    tie_pairs = 0
    for i in range(m):
        for j in range(i + 1, m):
            gap = values[i] - values[j]
            if abs(gap) <= TIE_TOL:
                points[i] += 0.5
                points[j] += 0.5
                tie_pairs += 1
            elif gap < 0:
                points[i] += 1.0
            else:
                points[j] += 1.0
    rates = points / (m - 1)
    return {
        "count": m,
        "average_win_rate": float(np.mean(rates)),
        "max_deviation": float(np.max(np.abs(rates - 0.5))),
        "tie_pairs": tie_pairs,
    }


def summarize_economy(
    rows,
    faces,
    ref_row,
    seed_label,
    seed,
    rep,
    k,
    case,
    g_mode,
    g_value,
    basket,
    selected=None,
    compute_faces=True,
):
    """Compute denominators, ranks and unresolved-ordering diagnostics."""
    n = N
    by_name = {r["resource"]: r for r in rows}
    ref_diam = ref_row["face_diameter_bound"] if ref_row else None
    ref_share_ok = ref_row is not None and ref_row["eligible"]
    commodities = [r for r in rows if r["resource_kind"] == "commodity"]
    J = [
        r
        for r in commodities
        if r["eligible"] and r["distance"] is not None
    ]
    h = by_name["hours"]
    r = by_name["placebo"]
    denominator = len(J)
    out = {
        "seed_label": seed_label,
        "seed": seed,
        "rep": rep,
        "k": k,
        "case": case,
        "selected": json.dumps(selected) if selected is not None else None,
        "g_mode": g_mode,
        "g_value": g_value,
        "basket": basket,
        "reference_eligible": bool(ref_share_ok),
        "reference_status": ref_row["status"] if ref_row else None,
        "denominator": denominator,
        "denominator_fraction": denominator / n,
        "single_comparison": denominator == 1,
        "hours_eligible": bool(h["eligible"] and h["distance"] is not None),
        "placebo_eligible": bool(r["eligible"] and r["distance"] is not None),
        "D_hours": h["distance"],
        "D_placebo": r["distance"],
        "median_commodity_distance": None,
        "Delta_hours": None,
        "Delta_placebo": None,
        "R_hours": None,
        "R_placebo": None,
        "R_margin": None,
        "Delta_margin": None,
        "ties_hours_vs_commodities": None,
        "unresolved_hours_count": None,
        "unresolved_placebo_count": None,
        "unresolved_all_pairs": None,
        "rank_hours_best": None,
        "rank_hours_worst": None,
        "evidence_status": None,
        "round_robin_count": None,
        "round_robin_average": None,
        "round_robin_max_deviation": None,
        "round_robin_tie_pairs": None,
        "ref_face_diameter_bound": ref_diam,
    }
    if not ref_share_ok:
        out["evidence_status"] = "no_reference"
        return out
    if h["distance"] is None:
        out["evidence_status"] = "hours_undefined"
        return out
    D_h = h["distance"]
    D_r = r["distance"] if r["distance"] is not None else None
    Ds = np.array([x["distance"] for x in J], dtype=float)
    out["median_commodity_distance"] = float(np.median(Ds)) if denominator else None
    if denominator == 0:
        out["evidence_status"] = "no_eligible_commodities"
    else:
        med = out["median_commodity_distance"]
        out["Delta_hours"] = med - D_h
        R_h, Delta_h, wins, ties, losses = rank_against(D_h, Ds)
        out["Delta_hours"] = Delta_h
        out["ties_hours_vs_commodities"] = ties
        out["R_hours"] = R_h
        if D_r is not None:
            out["Delta_placebo"] = med - D_r
            R_r, Delta_r, wins_r, ties_r, losses_r = rank_against(D_r, Ds)
            out["Delta_placebo"] = Delta_r
            out["R_placebo"] = R_r
            out["R_margin"] = R_h - R_r
            out["Delta_margin"] = out["Delta_hours"] - out["Delta_placebo"]
        else:
            ties_r = 0
        # Pairwise unresolved comparisons against the two focal resources.
        if compute_faces and ref_diam is not None and h["face_diameter_bound"] is not None:
            diam_h = h["face_diameter_bound"]
            unresolved_h = 0
            for j in J:
                if j["face_diameter_bound"] is None:
                    unresolved_h = None
                    break
                gap = abs(j["distance"] - D_h)
                if gap > TIE_TOL and gap <= diam_h + j["face_diameter_bound"] + 2 * ref_diam:
                    unresolved_h += 1
            out["unresolved_hours_count"] = unresolved_h
            if D_r is not None and r["face_diameter_bound"] is not None:
                diam_r = r["face_diameter_bound"]
                unresolved_r = 0
                for j in J:
                    if j["face_diameter_bound"] is None:
                        unresolved_r = None
                        break
                    gap = abs(j["distance"] - D_r)
                    if gap > TIE_TOL and gap <= diam_r + j["face_diameter_bound"] + 2 * ref_diam:
                        unresolved_r += 1
                out["unresolved_placebo_count"] = unresolved_r
            # all candidate pairs (hours, placebo, commodities)
            candidates = [h] + ([r] if D_r is not None else []) + J
            all_unres = 0
            ok = True
            for i in range(len(candidates)):
                for j in range(i + 1, len(candidates)):
                    a, b = candidates[i], candidates[j]
                    if a["distance"] is None or b["distance"] is None:
                        continue
                    if (
                        a["face_diameter_bound"] is None
                        or b["face_diameter_bound"] is None
                    ):
                        ok = False
                        break
                    gap = abs(a["distance"] - b["distance"])
                    if (
                        gap > TIE_TOL
                        and gap
                        <= a["face_diameter_bound"]
                        + b["face_diameter_bound"]
                        + 2 * ref_diam
                    ):
                        all_unres += 1
                if not ok:
                    break
            out["unresolved_all_pairs"] = all_unres if ok else None
            # best/worst rank treats unresolved rivals as behind/ahead.
            ahead = 0
            unresolved_for_rank = 0
            ties_for_rank = 0
            for j in J:
                gap = j["distance"] - D_h
                if abs(gap) <= TIE_TOL:
                    ties_for_rank += 1
                    continue
                un = (
                    j["face_diameter_bound"] is not None
                    and abs(gap) <= diam_h + j["face_diameter_bound"] + 2 * ref_diam
                )
                if un:
                    unresolved_for_rank += 1
                elif gap < 0:
                    ahead += 1
            out["rank_hours_best"] = 1 + ahead + 0.5 * ties_for_rank
            out["rank_hours_worst"] = (
                1 + ahead + unresolved_for_rank + 0.5 * ties_for_rank
            )
        # Complete round robin among all defined non-reference candidates.
        defined = []
        if h["distance"] is not None:
            defined.append(h["distance"])
        if D_r is not None:
            defined.append(D_r)
        defined.extend(x["distance"] for x in J)
        rr = _round_robin(defined)
        out["round_robin_count"] = rr["count"]
        out["round_robin_average"] = rr["average_win_rate"]
        out["round_robin_max_deviation"] = rr["max_deviation"]
        out["round_robin_tie_pairs"] = rr["tie_pairs"]
        out["evidence_status"] = "ok" if denominator else "no_eligible_commodities"
    return out


def evaluate_scenario(
    base,
    seed_label,
    seed,
    rep,
    k,
    case,
    g_mode,
    basket,
    selected=None,
    compute_faces=True,
    compute_one_good=True,
    support_tol=0.0,
):
    """Evaluate all resources and return resource rows, faces and economy row."""
    A, B = get_technology(base, k, case, selected=selected)
    d = basket_definition(basket)
    q = np.ones(N)
    g_info = {"status": "ok", "g_star": None, "g_value": None}
    if g_mode == "simple":
        g = 1.0
        g_info["g_value"] = g
    elif g_mode == "near_max":
        try:
            g_star, _, _ = frontier(A, B)
            g = 0.99 * g_star
            g_info.update(g_star=float(g_star), g_value=float(g))
        except Exception as exc:  # recorded as a scenario failure
            g_info.update(status=f"frontier_failure:{exc}", g_value=None)
            g = None
    else:
        raise ValueError(f"unknown growth mode {g_mode!r}")
    base_scenario = {
        "seed_label": seed_label,
        "seed": seed,
        "rep": rep,
        "k": k,
        "case": case,
        "selected": json.dumps(selected) if selected is not None else None,
        "g_mode": g_mode,
        "g_value": g_info["g_value"],
        "g_star": g_info["g_star"],
        "basket": basket,
        "scenario_status": g_info["status"],
    }
    if g is None:
        rows = [
            {
                "resource": res["name"],
                "resource_kind": res["kind"],
                "commodity_index": res["commodity_index"],
                "full_feasible": False,
                "status": g_info["status"],
                "eligible": False,
            }
            for res in resource_vectors(A, base)
        ]
        econ = {
            **base_scenario,
            "reference_eligible": False,
            "denominator": 0,
            "evidence_status": g_info["status"],
        }
        return rows, [], econ, base_scenario
    M = B - g * A
    full_test = feasibility(M, d)
    full_feasible = full_test["feasible"]
    if full_feasible and compute_one_good:
        full_one_good = [feasibility(M, np.eye(N)[i]) for i in range(N)]
    else:
        full_one_good = None
    if not full_feasible:
        rows = []
        for res in resource_vectors(A, base):
            row, _ = evaluate_resource(
                A, B, g, d, q, res["vector"], res["name"], res["kind"],
                res["commodity_index"], False, full_one_good, None, None,
                compute_faces=compute_faces, compute_one_good=compute_one_good,
                support_tol=support_tol,
            )
            rows.append(row)
        econ = summarize_economy(
            rows, [], None, seed_label, seed, rep, k, case, g_mode, g,
            basket, selected=selected, compute_faces=compute_faces
        )
        econ.update(base_scenario)
        for row in rows:
            row.update(base_scenario)
        return rows, [], econ, base_scenario
    # Reference first; its plan gives the active-process diagnostic.
    ref_res = dict(name="reference", kind="reference", commodity_index=None, vector=base[4][2])
    ref_sol = solve_cost(A, B, g, ref_res["vector"], d)
    ref_row, ref_face = evaluate_resource(
        A, B, g, d, q, ref_res["vector"], "reference", "reference", None,
        True, full_one_good, None, None, compute_faces=compute_faces,
        compute_one_good=compute_one_good, support_tol=support_tol,
        precomputed_sol=ref_sol,
    )
    ref_share = json.loads(ref_row["share_norm"]) if ref_row["share_norm"] is not None else None
    ref_plan_x = ref_sol["x"] if ref_row["solver_status"] == "ok" else None
    rows = []
    faces = []
    if ref_face is not None:
        faces.append({**base_scenario, **ref_face})
    rows.append(ref_row)
    for res in resource_vectors(A, base)[1:]:
        row, face = evaluate_resource(
            A, B, g, d, q, res["vector"], res["name"], res["kind"],
            res["commodity_index"], True, full_one_good, ref_share, ref_plan_x,
            compute_faces=compute_faces, compute_one_good=compute_one_good,
            support_tol=support_tol,
        )
        rows.append(row)
        if face is not None:
            faces.append({**base_scenario, **face})
    econ = summarize_economy(
        rows, faces, ref_row, seed_label, seed, rep, k, case, g_mode, g,
        basket, selected=selected, compute_faces=compute_faces
    )
    econ.update(base_scenario)
    for row in rows:
        row.update(base_scenario)
    return rows, faces, econ, base_scenario


def controlled_substitutions(
    base,
    seed_label,
    seed,
    rep,
    k,
    case,
    g_mode,
    basket,
    scenario_rows,
    scenario_econ,
    compute_faces=False,
    rng_seed=None,
    selected=None,
):
    """Generate row-permutation and labour/placebo support substitutions.

    For each commodity row with support S and magnitudes m:
    - row_randomized: place m on a uniformly sampled support of size |S|;
    - labour_on_row_support: place labour values h[S] on S;
    - labour_on_random_support: place the same h[S] magnitudes on a sampled
      support of size |S|;
    - analogous placebo_on_row_support/placebo_on_random_support.
    Also report the unmodified actual row for reference.  A,W and B stay fixed.
    """
    A, B = get_technology(base, k, case, selected=selected)
    d = basket_definition(basket)
    q = np.ones(N)
    if g_mode == "simple":
        g = 1.0
    else:
        g = scenario_econ.get("g_value")
    if g is None:
        return []
    Mmat = B - g * A
    full_test = feasibility(Mmat, d)
    full_feasible = full_test["feasible"]
    if not full_feasible:
        return []
    full_one_good = [feasibility(Mmat, np.eye(N)[i]) for i in range(N)]
    ref_row = next(r for r in scenario_rows if r["resource"] == "reference")
    ref_share = json.loads(ref_row["share_norm"]) if ref_row["share_norm"] is not None else None
    ref_ranges = None
    if ref_row["face_diameter_bound"] is not None:
        ref_ranges = {"diameter_bound": ref_row["face_diameter_bound"]}
    ref_sol = solve_cost(A, B, g, base[4][2], d)
    ref_plan_x = ref_sol["x"] if ref_sol["status"] == "ok" else None
    J = [
        (r["resource"], r["distance"], r["face_diameter_bound"])
        for r in scenario_rows
        if r["resource_kind"] == "commodity"
        and r["eligible"]
        and r["distance"] is not None
    ]
    h = base[4][0]
    rvec = base[4][1]
    if rng_seed is None:
        rng_seed = [seed, rep, k, sum(map(ord, case)), sum(map(ord, basket))]
    rng = np.random.default_rng(rng_seed)
    rows_out = []
    for j in range(N):
        vec = A[j, :].copy()
        S = np.where(vec > 0)[0]
        s = len(S)
        if s == 0:
            continue
        mags = vec[S]
        T = rng.permutation(A.shape[1])[:s]
        variants = []
        row_perm = np.zeros(A.shape[1])
        row_perm[T] = rng.permutation(mags)
        variants.append(("row_randomized", "commodity", row_perm))
        h_sel = h[S]
        lab_row = np.zeros(A.shape[1])
        lab_row[S] = h_sel
        variants.append(("labour_on_row_support", "hours", lab_row))
        lab_rand = np.zeros(A.shape[1])
        lab_rand[T] = rng.permutation(h_sel)
        variants.append(("labour_on_random_support", "hours", lab_rand))
        r_sel = rvec[S]
        pla_row = np.zeros(A.shape[1])
        pla_row[S] = r_sel
        variants.append(("placebo_on_row_support", "placebo", pla_row))
        pla_rand = np.zeros(A.shape[1])
        pla_rand[T] = rng.permutation(r_sel)
        variants.append(("placebo_on_random_support", "placebo", pla_rand))
        actual = (
            "actual",
            "commodity",
            vec,
        )
        for intervention, target_kind, v in [actual] + variants:
            row, _ = evaluate_resource(
                A, B, g, d, q, v, f"{target_kind}:{j:02d}:{intervention}",
                target_kind, j, True, full_one_good, ref_share, ref_plan_x,
                compute_faces=compute_faces, compute_one_good=False,
            )
            # Rank against the original J (do not redefine J per intervention).
            D = row["distance"]
            R = None
            Delta = None
            if D is not None and J:
                ds = np.array([x[1] for x in J], dtype=float)
                R, Delta, _, _, _ = rank_against(D, ds)
            rows_out.append(
                {
                    **{
                        kk: scenario_econ.get(kk)
                        for kk in ("seed_label", "seed", "rep", "k", "case", "g_mode", "basket")
                    },
                    "record_type": "substitution",
                    "source_commodity": j,
                    "intervention": intervention,
                    "target_kind": target_kind,
                    "support_count": row["support_count"],
                    "ubiquity": row["ubiquity"],
                    "concentration": row["concentration"],
                    "avoidable": row["avoidable"],
                    "status": row["status"],
                    "eligible": row["eligible"],
                    "cost": row["cost"],
                    "distance": D,
                    "R_against_original_J": R,
                    "Delta_against_original_J": Delta,
                    "face_diameter_bound": row["face_diameter_bound"],
                    "one_good_evaluated": row["one_good_evaluated"],
                    "one_good_blocked": row["one_good_blocked"],
                }
            )
    return rows_out


def matching_coverage(scenario_rows, scenario_econ, tolerances=(0.05, 0.10, 0.20)):
    """Check coverage of commodity rows matching hours' structural profile."""
    h = next((r for r in scenario_rows if r["resource"] == "hours"), None)
    if h is None or not h.get("eligible"):
        return []
    commodities = [r for r in scenario_rows if r["resource_kind"] == "commodity"]
    out = []
    for tol in tolerances:
        matched = []
        eligible_commodities = [r for r in commodities if r.get("eligible")]
        for r in eligible_commodities:
            conc_ok = (
                h["concentration"] is not None
                and r["concentration"] is not None
                and abs(r["concentration"] - h["concentration"])
                <= tol * abs(h["concentration"])
            )
            support_ok = r["support_count"] == h["support_count"]
            deletion_ok = r["one_good_blocked"] == h["one_good_blocked"]
            if conc_ok and support_ok and deletion_ok:
                matched.append(r)
        out.append(
            {
                **{
                    kk: scenario_econ.get(kk)
                    for kk in ("seed_label", "seed", "rep", "k", "case", "g_mode", "basket")
                },
                "record_type": "matching",
                "tolerance": tol,
                "eligible_commodities": len(eligible_commodities),
                "matched_commodities": len(matched),
                "coverage": (
                    len(matched) / len(eligible_commodities)
                    if eligible_commodities
                    else None
                ),
                "unidentified": len(matched) == 0,
                "hours_support": h["support_count"],
                "hours_one_good_blocked": h["one_good_blocked"],
                "hours_concentration": h["concentration"],
            }
        )
    return out


def bootstrap_interval(values, seed=20261223, reps=10000, quantiles=(0.025, 0.5, 0.975)):
    """Median bootstrap over complete base draws."""
    values = np.asarray([v for v in values if v is not None], dtype=float)
    if len(values) == 0:
        return None
    rng = np.random.default_rng(seed)
    draws = rng.choice(values, size=(reps, len(values)), replace=True)
    med = np.median(draws, axis=1)
    return {
        "n": int(len(values)),
        "median": float(np.median(values)),
        "q_05": float(np.quantile(values, 0.05)),
        "q_95": float(np.quantile(values, 0.95)),
        "bootstrap_median_low": float(np.quantile(med, quantiles[0])),
        "bootstrap_median_high": float(np.quantile(med, quantiles[2])),
    }
