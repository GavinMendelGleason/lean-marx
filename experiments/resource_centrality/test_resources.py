"""Focused checks for the resource-centrality valuation machinery."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import analysis as ana
import generator as gen
import valuation as val


def test_generator_shapes_and_controls():
    base = gen.design(0)
    ranks, B, weights, budgets, costs, target = base
    assert ranks.shape == (12, 24)
    assert B.shape == (12, 24)
    assert np.all((B > 0).sum(0) == 2) and np.all((B > 0).sum(1) == 4)
    for case in gen.CASES:
        for k in gen.DEGREES:
            A, Bout = gen.technology(base, k, case)
            assert A.shape == (12, 24)
            assert np.all((A > 0).sum(0) == k)
            assert np.all((A > 0).sum(1) == 2 * k)
            assert np.allclose(A.sum(0), budgets)
            if case == "single":
                assert np.all((Bout > 0).sum(0) == 1)
            else:
                assert np.all((Bout > 0).sum(0) == 2)


def test_deletion_matches_minimum_cost():
    base = gen.design(0)
    rows, _, econ, _ = ana.evaluate_scenario(
        base, "existing", gen.SEED_EXISTING, 0, 8, "joint", "simple",
        "uniform", compute_faces=False, compute_one_good=True,
    )
    assert econ["reference_eligible"]
    checked = 0
    for row in rows:
        if not row["full_feasible"]:
            continue
        if row["avoidable"]:
            assert row["cost"] is None or row["cost"] <= val.CHECK_TOL
            assert not row["eligible"]
            checked += 1
        else:
            if row["solver_status"] == "ok":
                assert row["cost"] > val.COST_TOL or row["resource"] != "reference"
                assert row["eligible"] or row["status"] == "share_failure"
                checked += 1
        if row["one_good_evaluated"] is not None:
            assert 0 <= row["one_good_blocked"] <= row["one_good_evaluated"]
    assert checked >= 10


def test_scaling_invariance():
    base = gen.design(0)
    A, B = gen.technology(base, 8, "joint")
    g = 1.0
    M = B - g * A
    q = np.ones(12)
    h = base[4][0]
    sol = val.solve_cost(A, B, g, h, q)
    assert sol["status"] == "ok" and sol["cost"] > val.COST_TOL
    share = val.min_norm_face(M, h, q, sol["cost"], q, sol["p"])
    assert share is not None
    for lam in (0.5, 2.0):
        sol2 = val.solve_cost(A, B, g, h, lam * q)
        assert sol2["status"] == "ok"
        assert np.isclose(sol2["cost"], lam * sol["cost"], rtol=1e-8)
        assert val.deletion_test(A, B, g, h, lam * q)["deletion_feasible"] == val.deletion_test(A, B, g, h, q)["deletion_feasible"]
        share2 = val.min_norm_face(M, h, lam * q, sol2["cost"], q, sol2["p"])
        assert share2 is not None
        assert np.allclose(share2, share, atol=1e-7)
    # scaling a direct requirement preserves normalized shares and cost scale
    sol3 = val.solve_cost(A, B, g, 2.0 * h, q)
    assert np.isclose(sol3["cost"], 2.0 * sol["cost"], rtol=1e-8)
    share3 = val.min_norm_face(M, 2.0 * h, q, sol3["cost"], q, sol3["p"])
    assert share3 is not None and np.allclose(share3, share, atol=1e-7)
    assert val.deletion_test(A, B, g, 2.0 * h, q)["deletion_feasible"] == val.deletion_test(A, B, g, h, q)["deletion_feasible"]


def test_two_good_nonunique_fixture():
    A = np.ones((2, 3))
    B = np.array([[2, 3, 0.5], [2, 0.5, 3]])
    g, _, _ = val.frontier(A, B)
    assert abs(g - 2.0) < 1e-8
    assert abs(val.width(A, B, g) - 0.2) < 1e-7
    # Explicit non-unique optimal face: shares are the whole segment [0,1].
    M = np.array([[1.0, 0.0, 1.0], [0.0, 1.0, 1.0]])
    a = np.array([2.0, 2.0, 2.0])
    d = np.array([1.0, 1.0])
    q = np.ones(2)
    C = 2.0
    p_seed = np.array([1.0, 1.0])
    share = val.min_norm_face(M, a, d, C, q, p_seed)
    assert share is not None
    assert np.allclose(share, [0.5, 0.5], atol=1e-8)
    ranges = val.face_ranges(M, a, d, C, q)
    assert ranges is not None
    assert np.allclose(ranges["mins"], [0.0, 0.0], atol=1e-8)
    assert np.allclose(ranges["maxs"], [1.0, 1.0], atol=1e-8)
    assert abs(ranges["diameter_bound"] - 1.0) < 1e-8


def test_label_exchange():
    base = gen.design(0)
    costs = base[4].copy()
    costs[[0, 1]] = costs[[1, 0]]
    swapped = (base[0], base[1], base[2], base[3], costs, base[5])
    r1, _, e1, _ = ana.evaluate_scenario(
        base, "existing", gen.SEED_EXISTING, 0, 8, "joint", "simple",
        "uniform", compute_faces=False, compute_one_good=False,
    )
    r2, _, e2, _ = ana.evaluate_scenario(
        swapped, "existing", gen.SEED_EXISTING, 0, 8, "joint", "simple",
        "uniform", compute_faces=False, compute_one_good=False,
    )
    assert np.isclose(e1["D_hours"], e2["D_placebo"], atol=1e-7)
    assert np.isclose(e1["D_placebo"], e2["D_hours"], atol=1e-7)


def test_tie_handling_and_round_robin_identity():
    R, Delta, wins, ties, losses = ana.rank_against(0.2, [0.2, 0.2])
    assert ties == 2 and wins == 0 and losses == 0
    assert abs(R - 0.5) < 1e-12 and abs(Delta) < 1e-12
    rr = ana._round_robin([0.2, 0.2])
    assert rr["tie_pairs"] == 1 and abs(rr["average_win_rate"] - 0.5) < 1e-12
    rng = np.random.default_rng(7)
    for m in range(2, 16):
        values = rng.random(m)
        rr = ana._round_robin(values)
        assert abs(rr["average_win_rate"] - 0.5) < 1e-12
        assert rr["max_deviation"] <= 0.5 + 1e-12
    # a three-way tie still allocates half a point per tie
    rr = ana._round_robin([0.3, 0.3, 0.3])
    assert rr["tie_pairs"] == 3 and abs(rr["average_win_rate"] - 0.5) < 1e-12


def test_min_norm_face_and_ranges():
    base = gen.design(0)
    rows, faces, econ, _ = ana.evaluate_scenario(
        base, "existing", gen.SEED_EXISTING, 0, 8, "joint", "simple",
        "uniform", compute_faces=True, compute_one_good=False,
    )
    assert econ["reference_eligible"]
    assert len(faces) >= 1
    M = gen.technology(base, 8, "joint")
    for row in rows:
        if not row["eligible"] or row["share_norm"] is None:
            continue
        assert row["face_diameter_bound"] is not None
        assert row["face_diameter_bound"] >= -1e-12
        share = np.array(__import__("json").loads(row["share_norm"]))
        assert abs(share.sum() - 1.0) < 1e-7
        assert share.min() >= -1e-8
        if row["face_min"] and row["face_max"]:
            lo = np.array(__import__("json").loads(row["face_min"]))
            hi = np.array(__import__("json").loads(row["face_max"]))
            assert np.all(share >= lo - 1e-6) and np.all(share <= hi + 1e-6)


def test_min_norm_fallback_and_structural_zeros():
    # A case where SLSQP failed and trust-constr is the fallback.
    base = gen.design(246, seed=gen.SEED_FRESH)
    A, B = gen.technology(base, 8, "joint")
    g = 1.0
    M = B - g * A
    d = np.ones(12)
    vec = A[7, :]
    sol = val.solve_cost(A, B, g, vec, d)
    share = val.min_norm_face(M, vec, d, sol["cost"], d, sol["p"])
    assert share is not None
    assert abs(float(share.sum()) - 1.0) < 1e-6
    assert float((M.T @ share - vec / sol["cost"]).max()) <= 1e-6
    assert share.min() >= -1e-7
    # Structural zeros are exact in the generator; a small positive floor
    # changes the deletion test, so the zero convention is reported explicitly.
    base0 = gen.design(0)
    A0, B0 = gen.technology(base0, 2, "joint")
    assert float(A0[A0 > 0].min()) > 1e-8
    row = A0[0, :]
    assert val.deletion_test(A0, B0, 1.0, row, d)["deletion_feasible"]
    perturbed = row.copy()
    perturbed[perturbed == 0] = 1e-6
    assert not val.deletion_test(A0, B0, 1.0, perturbed, d)["deletion_feasible"]


TESTS = [
    test_generator_shapes_and_controls,
    test_deletion_matches_minimum_cost,
    test_scaling_invariance,
    test_two_good_nonunique_fixture,
    test_label_exchange,
    test_tie_handling_and_round_robin_identity,
    test_min_norm_face_and_ranges,
    test_min_norm_fallback_and_structural_zeros,
]


def main():
    for test in TESTS:
        test()
        print("ok", test.__name__)
    print(f"{len(TESTS)} tests passed")


if __name__ == "__main__":
    main()
