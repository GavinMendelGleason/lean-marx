"""Sparse von Neumann generator used by the resource-centrality experiment.

This reproduces the base-draw design from ``docs/sparse-von-neumann.zip``
(``experiment.py``) and adds the common-support intervention described in the
labour-resource comparison plan.  The original generator is unchanged: the
fresh replication uses the same function with seed 20261222.
"""

import numpy as np
from scipy.optimize import linear_sum_assignment

SEED_EXISTING = 20261220
SEED_FRESH = 20261222
SEED_BOOTSTRAP = 20261223
N = 12
M = 24
DEGREES = (2, 4, 8, 12)
CASES = ("joint", "single", "concentrated")


def design(rep, seed=SEED_EXISTING):
    """Return one paired base draw from the original sparse generator."""
    rng = np.random.default_rng([seed, rep])
    n = N
    m = 2 * n
    order = rng.permutation(n)
    prev = np.empty(n, int)
    prev[order] = np.roll(order, 1)
    ranks = np.zeros((n, m), int)
    B = np.tile(np.eye(n), 2)
    for t in range(2):
        used = np.zeros((n, n), bool)
        for k in range(n):
            col = np.arange(n)
            if k == 0:
                row = prev
            else:
                _, row = linear_sum_assignment(
                    np.where(used.T, 1e6, rng.random((n, n)))
                )
            assert not used[row, col].any()
            ranks[row, col + t * n] = k + 1
            used[row, col] = True
        _, second = linear_sum_assignment(rng.random((n, n)) + 2 * n * np.eye(n))
        B[second, col + t * n] = rng.uniform(0.10, 0.45, n)
    assert np.all((B > 0).sum(0) == 2) and np.all((B > 0).sum(1) == 4)
    weights = rng.uniform(0.5, 1.5, (n, m))
    budgets = rng.uniform(0.4, 0.7, m)
    costs = rng.lognormal(size=(3, m))
    target = rng.integers(n)
    return ranks, B, weights, budgets, costs, target


def technology(base, k, case):
    """Return (A, B) for one degree and production variant."""
    ranks, B, weights, budgets, _, _ = base
    n, m = B.shape
    w = weights * (ranks <= k)
    w = w / w.sum(0)
    if case == "single":
        B = np.tile(np.eye(n), 2)
    if case == "concentrated":
        # Leave 70% of each input budget on the mandatory predecessor.
        other = w * (ranks != 1)
        w = 0.70 * (ranks == 1) + 0.30 * other / other.sum(0)
    A = w * budgets
    assert np.all((A > 0).sum(0) == k) and np.all((A > 0).sum(1) == 2 * k)
    assert np.allclose(A.sum(0), budgets)
    return A, B


def common_support_technology(base, k, selected):
    """Enter selected goods in every process, keeping degree k and budgets.

    Selected goods are forced into every process.  The remaining ``k - len``
    inputs are the highest-ranked non-selected goods for that process from the
    original generator, so the rest of the sparse design is retained.  Input
    weights are renormalised to the original process budget.  Outputs and
    budgets are unchanged.
    """
    ranks, B, weights, budgets, _, _ = base
    n, m = B.shape
    selected = sorted(set(int(j) for j in selected))
    if len(selected) > k:
        raise ValueError("selected support larger than input degree")
    keep = np.zeros((n, m), dtype=bool)
    for col in range(m):
        keep[selected, col] = True
        remaining = [int(r) for r in np.argsort(ranks[:, col]) if r not in selected]
        need = k - len(selected)
        keep[remaining[:need], col] = True
    assert np.all(keep.sum(0) == k)
    w = weights * keep
    w = w / w.sum(0)
    A = w * budgets
    assert np.all((A > 0).sum(0) == k)
    assert np.allclose(A.sum(0), budgets)
    return A, B


def main_products():
    """Main product of process column j in the two-block generator."""
    return np.arange(M) % N
