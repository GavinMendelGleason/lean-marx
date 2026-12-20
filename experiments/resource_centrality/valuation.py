"""Linear-programming valuations, deletion tests and optimal-face utilities."""

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, minimize

LP_OPTIONS = dict(primal_feasibility_tolerance=1e-9, dual_feasibility_tolerance=1e-9)
CHECK_TOL = 1e-7
COST_TOL = 1e-10
ACTIVE_TOL = 1e-7
TIE_TOL = 1e-9


def lp(c, M, b, E=None, h=None, free_last=False):
    """Solve a deterministic HiGHS LP in the original companion convention."""
    limits = [(0, None)] * len(c)
    if free_last:
        limits[-1] = (None, None)
    res = linprog(
        c,
        A_ub=M,
        b_ub=b,
        A_eq=E,
        b_eq=h,
        bounds=limits,
        method="highs-ds",
        options=LP_OPTIONS,
    )
    if not res.success:
        raise RuntimeError(res.message)
    return res


def game(A, B, g):
    """Return (t, p, x) for the growth-maximisation LP at factor g."""
    n, m = A.shape
    M = B - g * A
    res = lp(
        np.r_[np.zeros(n), 1],
        np.c_[M.T, -np.ones(m)],
        np.zeros(m),
        [np.r_[np.ones(n), 0]],
        [1],
        True,
    )
    p = res.x[:n]
    x = -res.ineqlin.marginals
    assert min(p) >= -1e-8 and min(x) >= -1e-8
    assert abs(p.sum() - 1) < 1e-7 and abs(x.sum() - 1) < 1e-7
    assert (M.T @ p).max() <= res.fun + 1e-7 and (M @ x).min() >= res.fun - 1e-7
    return res.fun, p, x


def frontier(A, B):
    """Find the maximum balanced expansion factor and supporting pair."""
    lo = 0.0
    hi = max(B.sum(0) / A.sum(0))
    g = (lo + hi) / 2
    for _ in range(70):
        t, p, x = game(A, B, g)
        der = p @ A @ x
        if abs(t) < 2e-11 and der > 1e-8:
            return g, p, x
        if t >= 0:
            lo = g
        else:
            hi = g
        new = g + t / der if der > 1e-10 else lo
        g = new if lo + 1e-13 < new < hi - 1e-13 else (lo + hi) / 2
    raise RuntimeError("No verified root")


def width(A, B, g):
    """LP formulation of the l-infinity diameter of the normalised price set."""
    n, m = A.shape
    M = (B - g * A).T
    one = np.ones(n)
    bounds = []
    for e in np.eye(n):
        low = lp(e, M, np.zeros(m), [one], [1])
        high = lp(-e, M, np.zeros(m), [one], [1])
        bounds.append(-high.fun - low.fun)
    return max(0.0, max(bounds))


def shadow_original(A, B, g, cost):
    """Original companion solver-selected normalised dual price."""
    n = A.shape[0]
    M = B - g * A
    res = lp(-np.ones(n), M.T, cost)
    x = -res.ineqlin.marginals
    assert (M @ x).min() >= 1 - 1e-6 and np.isclose(cost @ x, -res.fun, rtol=1e-6, atol=1e-7)
    return res.x / (-res.fun) if -res.fun > 1e-10 else None


def tv(a, b):
    return 0.5 * np.abs(a - b).sum()


def _status(res):
    if res.success:
        return "ok"
    if res.status == 2:
        return "infeasible"
    if res.status == 3:
        return "unbounded"
    return f"solver_failure:{res.message}"


def feasibility(M, d):
    """Check whether M x >= d has a nonnegative solution."""
    m = M.shape[1]
    res = linprog(
        np.zeros(m),
        A_ub=-M,
        b_ub=-d,
        bounds=[(0, None)] * m,
        method="highs-ds",
        options=LP_OPTIONS,
    )
    if res.success:
        x = res.x
        viol = max(0.0, float((d - M @ x).max()))
        return {
            "feasible": viol <= CHECK_TOL,
            "status": "ok" if viol <= CHECK_TOL else "infeasible_numerical",
            "violation": viol,
            "x": x,
        }
    return {
        "feasible": False,
        "status": _status(res),
        "violation": None,
        "x": None,
    }


def solve_cost(A, B, g, a, d):
    """Solve primal min a.x and dual max d.p for one direct requirement."""
    n, m = A.shape
    M = B - g * A
    res_p = linprog(
        a,
        A_ub=-M,
        b_ub=-d,
        bounds=[(0, None)] * m,
        method="highs-ds",
        options=LP_OPTIONS,
    )
    out = {
        "status": _status(res_p),
        "cost": None,
        "dual_cost": None,
        "primal_dual_gap": None,
        "primal_violation": None,
        "dual_violation": None,
        "x": None,
        "p": None,
    }
    if not res_p.success:
        return out
    cost = float(res_p.fun)
    x = res_p.x
    res_d = linprog(
        -d,
        A_ub=M.T,
        b_ub=a,
        bounds=[(0, None)] * n,
        method="highs-ds",
        options=LP_OPTIONS,
    )
    if not res_d.success:
        out["status"] = f"dual_{_status(res_d)}"
        out["cost"] = cost
        out["x"] = x
        return out
    p = res_d.x
    dual_cost = float(-res_d.fun)
    primal_violation = max(0.0, float((d - M @ x).max()))
    dual_violation = max(0.0, float((M.T @ p - a).max()))
    nonneg_x = max(0.0, float(-x.min()))
    nonneg_p = max(0.0, float(-p.min()))
    violation = max(primal_violation, dual_violation, nonneg_x, nonneg_p)
    gap = abs(cost - dual_cost)
    status = out["status"]
    if violation > CHECK_TOL or gap > CHECK_TOL:
        status = "certificate_failure"
    out.update(
        status=status,
        cost=cost,
        dual_cost=dual_cost,
        primal_dual_gap=gap,
        primal_violation=max(primal_violation, nonneg_x),
        dual_violation=max(dual_violation, nonneg_p),
        x=x,
        p=p,
    )
    return out


def deletion_test(A, B, g, a, d, support_tol=0.0):
    """Delete processes with positive a and test feasibility of the order."""
    M = B - g * A
    keep = a <= support_tol
    if not keep.any():
        return {
            "deletion_feasible": False,
            "deletion_status": "no_kept_process",
            "deletion_violation": None,
        }
    test = feasibility(M[:, keep], d)
    return {
        "deletion_feasible": test["feasible"],
        "deletion_status": test["status"],
        "deletion_violation": test["violation"],
    }


def share_vector(p, q):
    """Map a nonnegative dual price vector to shares for reference basket q."""
    denom = float(q @ p)
    if denom <= COST_TOL:
        return None
    return (q * p) / denom


def distance_to_reference(share, ref_share):
    if share is None or ref_share is None:
        return None
    return float(0.5 * np.abs(share - ref_share).sum())


def _trust_primary(M, a, C, q, u0):
    n = M.shape[0]
    Amat = np.vstack([q[None, :], M.T])
    lb = np.r_[1.0, np.full(M.shape[1], -np.inf)]
    ub = np.r_[1.0, a / C]
    try:
        res = minimize(
            lambda u: float(u @ u),
            u0,
            jac=lambda u: 2.0 * u,
            hess=lambda u: 2.0 * np.eye(n),
            method="trust-constr",
            bounds=Bounds(0.0, np.inf),
            constraints=[LinearConstraint(Amat, lb, ub)],
            options={"gtol": 1e-12, "xtol": 1e-12, "barrier_tol": 1e-12, "maxiter": 2000},
        )
    except Exception:
        return None
    u = np.maximum(res.x, 0.0)
    if abs(float(q @ u) - 1.0) > 1e-6 or float((M.T @ u - a / C).max()) > 1e-6:
        return None
    if float(u @ u) > float(u0 @ u0) + 1e-6:
        return None
    return u


def _trust_general(M, a, d, C, q, z0, n):
    Amat_eq = np.zeros((2, n + 1))
    Amat_eq[0, :n] = q
    Amat_eq[1, :n] = d
    Amat_eq[1, n] = -C
    lb_eq = np.array([1.0, 0.0])
    ub_eq = np.array([1.0, 0.0])
    Amat_ub = np.zeros((M.shape[1], n + 1))
    Amat_ub[:, :n] = M.T
    Amat_ub[:, n] = -a
    hess = np.zeros((n + 1, n + 1))
    hess[:n, :n] = 2.0 * np.eye(n)
    try:
        res = minimize(
            lambda z: float(z[:n] @ z[:n]),
            z0,
            jac=lambda z: np.r_[2.0 * z[:n], 0.0],
            hess=lambda z: hess,
            method="trust-constr",
            bounds=Bounds(0.0, np.inf),
            constraints=[
                LinearConstraint(Amat_eq, lb_eq, ub_eq),
                LinearConstraint(Amat_ub, np.full(M.shape[1], -np.inf), np.zeros(M.shape[1])),
            ],
            options={"gtol": 1e-12, "xtol": 1e-12, "barrier_tol": 1e-12, "maxiter": 2000},
        )
    except Exception:
        return None
    u = np.maximum(res.x[:n], 0.0)
    t = res.x[n]
    if (
        t <= 0
        or abs(float(q @ u) - 1.0) > 1e-6
        or abs(float(d @ u - C * t)) > 1e-6
        or float((M.T @ u - t * a).max()) > 1e-6
    ):
        return None
    if float(u @ u) > float(z0[:n] @ z0[:n]) + 1e-6:
        return None
    return u


def min_norm_face(M, a, d, C, q, p_seed):
    """Find the minimum Euclidean-norm share on the optimal dual face."""
    n = M.shape[0]
    if C <= COST_TOL:
        return None
    denom = float(q @ p_seed)
    if denom <= COST_TOL:
        return None
    if np.allclose(d, q, rtol=0.0, atol=1e-14):
        u0 = (q * p_seed) / denom
        def fun(u):
            return float(u @ u)
        def jac(u):
            return 2.0 * u
        cons = [
            {"type": "eq", "fun": lambda u: float(q @ u - 1.0), "jac": lambda u: q},
            {"type": "ineq", "fun": lambda u: a / C - M.T @ u, "jac": lambda u: -M.T},
        ]
        res = minimize(
            fun, u0, jac=jac, method="SLSQP", bounds=[(0, None)] * n,
            constraints=cons, options={"ftol": 1e-12, "maxiter": 2000, "disp": False},
        )
        u = None
        if res.success:
            candidate = np.maximum(res.x, 0.0)
            if (
                abs(float(q @ candidate) - 1.0) <= 1e-6
                and float((M.T @ candidate - a / C).max()) <= 1e-6
            ):
                u = candidate
        if u is None:
            u = _trust_primary(M, a, C, q, u0)
        return u
    u0 = (q * p_seed) / denom
    t0 = 1.0 / denom
    z0 = np.r_[u0, t0]
    def fun(z):
        u = z[:n]
        return float(u @ u)
    def jac(z):
        g = np.zeros(n + 1)
        g[:n] = 2.0 * z[:n]
        return g
    A_eq = np.zeros((2, n + 1))
    A_eq[0, :n] = q
    A_eq[1, :n] = d
    A_eq[1, n] = -C
    b_eq = np.array([1.0, 0.0])
    def eq(z):
        return A_eq @ z - b_eq
    def eq_jac(z):
        return A_eq
    def ineq(z):
        u, t = z[:n], z[n]
        return t * a - M.T @ u
    def ineq_jac(z):
        J = np.zeros((M.shape[1], n + 1))
        J[:, :n] = -M.T
        J[:, n] = a
        return J
    res = minimize(
        fun, z0, jac=jac, method="SLSQP",
        bounds=[(0, None)] * (n + 1),
        constraints=[
            {"type": "eq", "fun": eq, "jac": eq_jac},
            {"type": "ineq", "fun": ineq, "jac": ineq_jac},
        ],
        options={"ftol": 1e-12, "maxiter": 2000, "disp": False},
    )
    u = None
    if res.success:
        candidate = np.maximum(res.x[:n], 0.0)
        t = res.x[n]
        if (
            t > 0
            and abs(float(q @ candidate) - 1.0) <= 1e-6
            and abs(float(d @ candidate - C * t)) <= 1e-6
            and float((M.T @ candidate - t * a).max()) <= 1e-6
        ):
            u = candidate
    if u is None:
        u = _trust_general(M, a, d, C, q, z0, n)
    return u


def face_ranges(M, a, d, C, q, representative=None):
    """Coordinate ranges of the normalised optimal-face share vector.

    For the primary basket d=q, if the active equality/inequality normals at
    the representative span R^n the optimal face has one point; its coordinate
    ranges are zero by linear programming optimality.  Only an ambiguous face
    (rank deficient active normals) needs the coordinate-range LPs.
    """
    n = M.shape[0]
    if C <= COST_TOL:
        return None
    if np.allclose(d, q, rtol=0.0, atol=1e-14):
        if representative is not None:
            rows = [q.copy()]
            for i in range(n):
                if representative[i] <= 1e-8:
                    e = np.zeros(n)
                    e[i] = 1.0
                    rows.append(e)
            slack = (M.T @ representative) - (a / C)
            for j in range(M.shape[1]):
                if slack[j] >= -1e-8:
                    rows.append(M[:, j].copy())
            # Remove numerical near-dependencies before the rank decision.
            A_active = np.vstack(rows)
            if np.linalg.matrix_rank(A_active, tol=1e-8) == n:
                mins = np.asarray(representative, dtype=float)
                return {
                    "mins": mins.copy(),
                    "maxs": mins.copy(),
                    "ranges": np.zeros(n),
                    "diameter_bound": 0.0,
                    "unique_by_active_rank": True,
                }
        A_eq = q[None, :]
        b_eq = np.array([1.0])
        A_ub = M.T
        b_ub = a / C
        bounds = [(0, None)] * n
        obj = np.eye(n)
    else:
        A_eq = np.zeros((2, n + 1))
        A_eq[0, :n] = q
        A_eq[1, :n] = d
        A_eq[1, n] = -C
        b_eq = np.array([1.0, 0.0])
        A_ub = np.zeros((M.shape[1], n + 1))
        A_ub[:, :n] = M.T
        A_ub[:, n] = -a
        b_ub = np.zeros(M.shape[1])
        bounds = [(0, None)] * (n + 1)
        obj = np.zeros((n, n + 1))
        obj[:, :n] = np.eye(n)
    mins, maxs = [], []
    for i in range(n):
        lo = linprog(
            obj[i], A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
            bounds=bounds, method="highs-ds", options=LP_OPTIONS,
        )
        hi = linprog(
            -obj[i], A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
            bounds=bounds, method="highs-ds", options=LP_OPTIONS,
        )
        if not lo.success or not hi.success:
            return None
        mins.append(float(lo.fun))
        maxs.append(float(-hi.fun))
    ranges = np.maximum(0.0, np.array(maxs) - np.array(mins))
    return {
        "mins": np.array(mins),
        "maxs": np.array(maxs),
        "ranges": ranges,
        "diameter_bound": float(0.5 * ranges.sum()),
        "unique_by_active_rank": False,
    }


def one_good_deletion_counts(A, B, g, a, full_feasible_orders=None, support_tol=0.0):
    """Count one-good orders blocked by deleting processes that use a."""
    n = A.shape[0]
    M = B - g * A
    keep = a <= support_tol
    blocked = 0
    evaluated = 0
    statuses = []
    for good in range(n):
        d = np.zeros(n)
        d[good] = 1.0
        if full_feasible_orders is None:
            full = feasibility(M, d)
        else:
            full = full_feasible_orders[good]
        if not full["feasible"]:
            statuses.append("full_infeasible")
            continue
        evaluated += 1
        if not keep.any():
            blocked += 1
            statuses.append("blocked")
            continue
        red = feasibility(M[:, keep], d)
        if red["feasible"]:
            statuses.append("avoidable")
        else:
            blocked += 1
            statuses.append("blocked")
    return {
        "one_good_evaluated": evaluated,
        "one_good_blocked": blocked,
        "one_good_blocked_fraction": blocked / evaluated if evaluated else None,
        "one_good_statuses": statuses,
    }


def support_count(a, support_tol=0.0):
    return int(np.sum(a > support_tol))


def ubiquity(a, support_tol=0.0):
    return float(np.mean(a > support_tol))


def concentration(a):
    total = float(np.sum(a))
    if total <= 0:
        return None
    shares = a / total
    return float(np.sum(shares * shares))


def network_position(A, a, support_tol=0.0):
    """Distinct main products reached directly or through supplier paths.

    Process column j has main product j mod n.  A directed edge u -> v means
    that a process whose main product is u consumes good v.  The reported
    position is the size of the upstream closure of the direct main products
    of processes where the resource is positive.  The convention is frozen in
    DESIGN.md.
    """
    n, m = A.shape
    mp = np.arange(m) % n
    support = a > support_tol
    direct = set(int(mp[j]) for j in np.where(support)[0])
    graph = {i: set() for i in range(n)}
    for j in range(m):
        u = int(mp[j])
        for v in np.where(A[:, j] > 0)[0]:
            graph[u].add(int(v))
    seen = set(direct)
    stack = list(direct)
    while stack:
        u = stack.pop()
        for v in graph[u]:
            if v not in seen:
                seen.add(v)
                stack.append(v)
    return len(seen)
