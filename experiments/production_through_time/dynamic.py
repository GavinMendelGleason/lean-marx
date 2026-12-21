"""Finite-horizon production-through-time LP and dynamic prices.

A process committed on day t consumes A[:, j] from stock s_t and delivers
B[:, j] to stock s_{t+1}.  The timing constraint is A x_t <= s_t; the balance is
s_{t+1} = s_t - A x_t + B x_t.  Direct requirement `req` is paid per batch over
the horizon.  The terminal dual price is the shadow price of the final stock
requirement, and is compared with the static feasible price.

For a finite horizon with initial stock s0 and final requirement target:
min req^T sum_t x_t
s.t. s_{t+1} = s_t - A x_t + B x_t,  A x_t <= s_t,  s_0 = s0,  s_T >= target,
     x_t >= 0, s_t >= 0.
"""

import numpy as np
from scipy.optimize import linprog

LP_OPTIONS = {
    "primal_feasibility_tolerance": 1e-9,
    "dual_feasibility_tolerance": 1e-9,
}


def share_distance(p, q):
    """Total variation between price shares normalised with q=1_n."""
    p = np.asarray(p, dtype=float)
    q = np.asarray(q, dtype=float)
    sp = float(p.sum())
    sq = float(q.sum())
    if sp <= 1e-14 or sq <= 1e-14:
        return None
    return float(0.5 * np.sum(np.abs(p / sp - q / sq)))


def solve_dynamic(A, B, req, s0, target, T):
    """Solve the finite-horizon stock-flow LP and return primal/dual data."""
    A = np.asarray(A, dtype=float)
    B = np.asarray(B, dtype=float)
    req = np.asarray(req, dtype=float)
    s0 = np.asarray(s0, dtype=float)
    target = np.asarray(target, dtype=float)
    n, m = A.shape
    N = T * m + T * n

    def ix(t, j):
        return t * m + j

    def is_(t, i):
        return T * m + (t - 1) * n + i  # t >= 1

    c = np.zeros(N)
    c[: T * m] = np.tile(req, T)
    rows, rhs = [], []
    # Timing feasibility A x_t <= s_t.
    for t in range(T):
        for i in range(n):
            row = np.zeros(N)
            row[t * m : (t + 1) * m] = A[i, :]
            if t >= 1:
                row[is_(t, i)] -= 1.0
            rows.append(row)
            rhs.append(s0[i] if t == 0 else 0.0)
    # Final stock s_T >= target  <=>  -s_T <= -target.
    for i in range(n):
        row = np.zeros(N)
        row[is_(T, i)] = -1.0
        rows.append(row)
        rhs.append(-target[i])

    eq, beq = [], []
    for t in range(T):
        for i in range(n):
            row = np.zeros(N)
            row[t * m : (t + 1) * m] = -A[i, :] + B[i, :]
            if t == 0:
                row[is_(1, i)] -= 1.0
                eq.append(row)
                beq.append(-s0[i])
            else:
                row[is_(t, i)] += 1.0
                row[is_(t + 1, i)] -= 1.0
                eq.append(row)
                beq.append(0.0)

    res = linprog(
        c,
        A_ub=np.asarray(rows),
        b_ub=np.asarray(rhs),
        A_eq=np.asarray(eq),
        b_eq=np.asarray(beq),
        bounds=[(0, None)] * N,
        method="highs-ds",
        options=LP_OPTIONS,
    )
    out = {
        "status": "ok" if res.success else f"failure_{res.status}",
        "success": bool(res.success),
        "message": res.message,
        "cost": None,
        "x": None,
        "s": None,
        "terminal_price": None,
        "dual_gap": None,
        "primal_violation": None,
    }
    if not res.success:
        return out
    x = res.x[: T * m].reshape(T, m)
    s = res.x[T * m :].reshape(T, n)
    cost = float(res.fun)
    marginal_ineq = res.ineqlin.marginals
    marginal_eq = res.eqlin.marginals
    dual_obj = float(
        np.asarray(beq) @ marginal_eq + np.asarray(rhs) @ marginal_ineq
    )
    pi_raw = -np.asarray(marginal_ineq[-n:], dtype=float)
    pi = np.maximum(pi_raw, 0.0)
    # Residuals on the returned primal; dual objective is from HiGHS marginals.
    timing_viol = max(0.0, float((np.asarray(rows) @ res.x - np.asarray(rhs)).max()))
    eq_viol = max(0.0, float(np.abs(np.asarray(eq) @ res.x - np.asarray(beq)).max()))
    out.update(
        cost=cost,
        x=x,
        s=s,
        terminal_price=pi,
        terminal_price_raw=pi_raw,
        dual_gap=abs(cost - dual_obj),
        primal_violation=max(timing_viol, eq_viol),
        dual_objective=dual_obj,
    )
    return out


def solve_static_initial(A, B, req, s0, d):
    """Static (no timing) LP with initial stock: min req.x s.t. s0+Mx >= d."""
    A = np.asarray(A, dtype=float)
    B = np.asarray(B, dtype=float)
    req = np.asarray(req, dtype=float)
    s0 = np.asarray(s0, dtype=float)
    d = np.asarray(d, dtype=float)
    M = B - A
    res = linprog(
        req,
        A_ub=-M,
        b_ub=-(d - s0),
        bounds=[(0, None)] * A.shape[1],
        method="highs-ds",
        options=LP_OPTIONS,
    )
    if not res.success:
        return {"success": False, "cost": None, "x": None, "p": None}
    resd = linprog(
        -(d - s0),
        A_ub=M.T,
        b_ub=req,
        bounds=[(0, None)] * A.shape[0],
        method="highs-ds",
        options=LP_OPTIONS,
    )
    return {
        "success": bool(resd.success),
        "cost": float(res.fun),
        "x": res.x,
        "p": resd.x if resd.success else None,
    }


def workshop_matrices():
    """A, B and initial stock from docs/production-through-time.html."""
    A = np.array(
        [
            [10, 10, 0, 0],
            [0, 0, 7, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1],
            [1, 1, 1, 1],
        ],
        float,
    )
    B = np.array(
        [
            [0, 0, 0, 0],
            [8, 7, 0, 0],
            [2, 3, 0, 0],
            [0, 0, 10, 0],
            [0, 0, 1, 1],
            [0, 0, 0, 0],
            [1, 1, 1, 1],
        ],
        float,
    )
    s0 = np.array([60, 0, 0, 0, 1, 1, 3], float)
    return A, B, s0
