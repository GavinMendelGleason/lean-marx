#!/usr/bin/env python3
"""Standalone checks for the capacity LP solver and its helper calculations."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
CAPACITY_DIR = HERE.parent
sys.path.insert(0, str(CAPACITY_DIR))

import capacity as cap  # noqa: E402


def close(left: float, right: float, tolerance: float = 1e-6) -> bool:
    return abs(float(left) - float(right)) <= tolerance * max(
        1.0, abs(float(left)), abs(float(right))
    )


def make_system(
    M,
    u,
    R,
    b,
    f,
    products,
    activities,
    resources,
    scenario="baseline",
):
    return SimpleNamespace(
        scenario=scenario,
        period="month",
        products=tuple(products),
        activities=tuple(activities),
        resources=tuple(resources),
        M=np.asarray(M, dtype=np.float64),
        u=np.asarray(u, dtype=np.float64),
        R=np.asarray(R, dtype=np.float64),
        b=np.asarray(b, dtype=np.float64),
        f=np.asarray(f, dtype=np.float64),
    )


def check_exact_single_activity():
    M = [[1.0]]
    u = [0.5]
    R = [[1.0]]
    b = [1.0]
    f = [1.0]
    result = cap.solve_lp(
        M,
        u,
        R,
        b,
        f,
        resource_names=["capacity:a"],
        product_names=["P"],
        activity_names=["a"],
    )
    assert result["success"] is True
    assert result["status"] == 0
    assert close(result["lambda"], 1.5), result["lambda"]
    assert close(result["objective"], 1.5), result["objective"]
    assert close(result["x"]["a"], 1.0), result["x"]
    assert close(result["resource_duals"]["capacity:a"], 1.0), result[
        "resource_duals"
    ]

    rows = cap.shadow_prices(M, u, R, b, f, ["capacity:a"])
    assert len(rows) == 1
    row = rows[0]
    assert row["resource"] == "capacity:a"
    assert close(row["dual"], 1.0), row
    assert close(row["fd_plus"], 1.0), row
    assert close(row["fd_minus"], 1.0), row
    assert row["kink"] is False, row
    assert row["matches_bracket"] is True, row


def check_kink_lp():
    M = [[1.0, 1.0]]
    u = [0.0]
    R = [[1.0, 2.0], [1.0, 0.0], [0.0, 1.0]]
    b = [10.0, 10.0, 10.0]
    f = [1.0]
    resources = ["energy", "cap_a", "cap_b"]
    result = cap.solve_lp(
        M, u, R, b, f, resource_names=resources, activity_names=["a", "b"]
    )
    assert close(result["lambda"], 10.0), result["lambda"]
    assert close(result["x"]["a"], 10.0), result["x"]
    assert close(result["x"]["b"], 0.0), result["x"]

    rows = cap.shadow_prices(M, u, R, b, f, resources)
    assert len(rows) == 3
    energy = rows[0]
    assert energy["resource"] == "energy"
    assert close(energy["fd_plus"], 0.5), energy
    assert close(energy["fd_minus"], 1.0), energy
    assert energy["kink"] is True, energy
    assert energy["fd_plus"] is not None and energy["fd_minus"] is not None
    assert 0.5 - 1e-4 <= energy["dual"] <= 1.0 + 1e-4, energy
    assert energy["matches_bracket"] is True, energy

    cap_a = rows[1]
    assert cap_a["resource"] == "cap_a"
    assert close(cap_a["fd_plus"], 0.0, 1e-5), cap_a
    assert close(cap_a["fd_minus"], 0.5), cap_a
    assert cap_a["kink"] is True, cap_a
    assert cap_a["matches_bracket"] is True, cap_a


def check_relaxation():
    system = make_system(
        M=[[1.0]],
        u=[0.0],
        R=[[1.0]],
        b=[0.4],
        f=[1.0],
        products=["P"],
        activities=["a"],
        resources=["r"],
    )
    relaxation = cap.smallest_relaxation(system)
    assert relaxation["already_full"] is False
    assert relaxation["smallest"] is not None
    smallest = relaxation["smallest"]
    assert smallest["name"] == "r", smallest
    assert smallest["kind"] == "resource", smallest
    assert close(smallest["delta"], 0.6), smallest
    assert close(smallest["relative_increase"], 0.6 / 0.4), smallest
    rows = relaxation["relaxation_rows"]
    assert len(rows) == 2
    product_row = [row for row in rows if row["kind"] == "product"][0]
    assert product_row["name"] == "P"
    assert close(product_row["delta"], 0.6), product_row
    assert product_row["relative_increase"] is None, product_row

    full_system = make_system(
        M=[[1.0]],
        u=[0.0],
        R=[[1.0]],
        b=[1.0],
        f=[1.0],
        products=["P"],
        activities=["a"],
        resources=["r"],
    )
    already = cap.smallest_relaxation(full_system)
    assert already["already_full"] is True
    assert already["smallest"] is None
    assert already["relaxation_rows"] == []

    negative_supply = make_system(
        M=[[1.0]],
        u=[-0.5],
        R=[[1.0]],
        b=[1.0],
        f=[1.0],
        products=["P"],
        activities=["a"],
        resources=["r"],
    )
    neg_relax = cap.smallest_relaxation(negative_supply)
    assert neg_relax["already_full"] is False
    neg_rows = {row["name"]: row for row in neg_relax["relaxation_rows"]}
    assert close(neg_rows["P"]["delta"], 0.5), neg_rows
    assert neg_rows["P"]["base"] == -0.5
    assert close(neg_rows["P"]["relative_increase"], 1.0), neg_rows
    assert close(neg_rows["r"]["delta"], 0.5), neg_rows
    assert close(neg_rows["r"]["relative_increase"], 0.5), neg_rows


def check_zero_base_handling():
    system = make_system(
        M=[[1.0]],
        u=[0.0],
        R=[[1.0]],
        b=[0.25],
        f=[1.0],
        products=["P"],
        activities=["a"],
        resources=["r"],
    )
    relaxation = cap.smallest_relaxation(system)
    rows = {row["name"]: row for row in relaxation["relaxation_rows"]}
    assert rows["P"]["base"] == 0.0
    assert close(rows["P"]["delta"], 0.75), rows["P"]
    assert rows["P"]["relative_increase"] is None, rows["P"]
    assert rows["P"]["feasible"] is True, rows["P"]
    assert relaxation["smallest"]["name"] == "r", relaxation["smallest"]


def check_robust_choke_points():
    systems = {}
    for name, scale in (("baseline", 1.0), ("variant", 2.0)):
        systems[name] = make_system(
            M=[[1.0, 0.0], [0.0, 1.0]],
            u=[0.0, 0.0],
            R=[[1.0, 0.0], [0.0, 1.0]],
            b=[1.0 * scale, 1.0],
            f=[1.0, 0.0],
            products=["P", "Q"],
            activities=["a", "b"],
            resources=["binding", "slack"],
            scenario=name,
        )
    table = cap.robust_choke_points(systems)
    assert table["binding"]["robust"] is True, table["binding"]
    assert table["slack"]["robust"] is False, table["slack"]
    for name in systems:
        binding_variant = table["binding"]["variants"][name]
        assert close(binding_variant["reduction"], 0.05 * systems[name].b[0])
        assert binding_variant["reduces"] is True
        slack_variant = table["slack"]["variants"][name]
        assert abs(slack_variant["reduction"]) <= 1e-9
        assert slack_variant["reduces"] is False


def main():
    check_exact_single_activity()
    check_kink_lp()
    check_relaxation()
    check_zero_base_handling()
    check_robust_choke_points()
    print("capacity LP checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
