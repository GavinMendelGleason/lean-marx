"""Focused checks for the production-through-time dynamic model."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RC = HERE.parent / "resource_centrality"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(RC))

import dynamic as dyn
import generator as gen
import valuation as val


def test_workshop_timing_premium():
    A, B, s0 = dyn.workshop_matrices()
    req = np.ones(4)
    d = np.zeros(7)
    d[3] = 60.0
    static = dyn.solve_static_initial(A, B, req, s0, d)
    assert static["success"]
    assert abs(static["cost"] - 11.25) < 1e-8
    assert abs(static["p"][3] - 0.1875) < 1e-8
    t5 = dyn.solve_dynamic(A, B, req, s0, d, 5)
    assert t5["success"]
    assert abs(t5["cost"] - 11.75) < 1e-8
    assert abs(t5["terminal_price"][3] - 0.2125) < 1e-8
    assert abs(t5["dual_gap"]) < 1e-7 and t5["primal_violation"] < 1e-7
    t7 = dyn.solve_dynamic(A, B, req, s0, d, 7)
    assert t7["success"]
    assert abs(t7["cost"] - 11.25) < 1e-8
    assert abs(t7["terminal_price"][3] - 0.1875) < 1e-8


def test_control_matches_static():
    base = gen.design(0, seed=gen.SEED_EXISTING)
    A, B = gen.technology(base, 8, "joint")
    h, _, c = base[4]
    d = np.ones(12)
    sh = val.solve_cost(A, B, 1.0, h, d)
    sc = val.solve_cost(A, B, 1.0, c, d)
    assert sh["status"] == "ok" and sc["status"] == "ok"
    s0 = np.maximum(A @ sh["x"], A @ sc["x"])
    target = s0 + d
    dh = dyn.solve_dynamic(A, B, h, s0, target, 1)
    dc = dyn.solve_dynamic(A, B, c, s0, target, 1)
    assert dh["success"] and dc["success"]
    assert abs(dh["cost"] - sh["cost"]) < 1e-7
    assert abs(dc["cost"] - sc["cost"]) < 1e-7
    assert np.max(np.abs(dh["terminal_price"] - sh["p"])) < 1e-6
    assert np.max(np.abs(dc["terminal_price"] - sc["p"])) < 1e-6
    assert abs(dh["dual_gap"]) < 1e-7 and abs(dc["dual_gap"]) < 1e-7
    assert dh["primal_violation"] < 1e-7 and dc["primal_violation"] < 1e-7
    assert abs(
        dyn.share_distance(dh["terminal_price"], dc["terminal_price"])
        - dyn.share_distance(sh["p"], sc["p"])
    ) < 1e-10


def test_tight_stock_creates_timing_rent():
    base = gen.design(0, seed=gen.SEED_EXISTING)
    A, B = gen.technology(base, 4, "joint")
    h, _, c = base[4]
    d = np.ones(12)
    M = B - A
    sh = val.solve_cost(A, B, 1.0, h, d)
    sc = val.solve_cost(A, B, 1.0, c, d)
    s0base = np.maximum(A @ sh["x"], A @ sc["x"])
    s0 = 0.1 * s0base
    target = s0 + d
    dh = dyn.solve_dynamic(A, B, h, s0, target, 3)
    dc = dyn.solve_dynamic(A, B, c, s0, target, 3)
    assert dh["success"] and dc["success"]
    ratios = [dh["cost"] / sh["cost"], dc["cost"] / sc["cost"]]
    assert max(ratios) > 1 + 1e-4
    viols = [
        float(max(0.0, (M.T @ dh["terminal_price"] - h).max())),
        float(max(0.0, (M.T @ dc["terminal_price"] - c).max())),
    ]
    assert max(viols) > 1e-3
    assert dh["dual_gap"] < 1e-7 and dc["dual_gap"] < 1e-7


def test_share_distance_basics():
    assert dyn.share_distance([1, 1], [2, 2]) == 0.0
    assert abs(dyn.share_distance([1, 0], [0, 1]) - 1.0) < 1e-12
    assert dyn.share_distance([0, 0], [1, 1]) is None


TESTS = [
    test_workshop_timing_premium,
    test_control_matches_static,
    test_tight_stock_creates_timing_rent,
    test_share_distance_basics,
]


def main():
    for test in TESTS:
        test()
        print("ok", test.__name__)
    print(f"{len(TESTS)} tests passed")


if __name__ == "__main__":
    main()
