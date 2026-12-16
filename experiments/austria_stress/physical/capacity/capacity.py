#!/usr/bin/env python3
"""Offline capacity scenarios for the Austrian paper and printing inventory.

Every result is a scenario calculation on the stored physical inventory. The
LP solves

    max lambda  subject to  M x + u >= lambda f,  R x <= b,  x >= 0, lambda >= 0

with HiGHS through scipy.optimize.linprog. Scenario numbers are conditional on
the labelled inventory ranges and cuts and are not claims about Austria.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Iterable

import numpy as np
from scipy.optimize import linprog

HERE = Path(__file__).resolve().parent
INVENTORY_DIR = HERE.parent / "inventory"
if str(INVENTORY_DIR) not in sys.path:
    sys.path.insert(0, str(INVENTORY_DIR))

import inventory as inv_mod  # noqa: E402

PAPER_GRADES = ("PP_GR", "PP_HS", "PP_PK", "PP_O")
CUT_FRACTIONS = (0.05, 0.10, 0.20)
RESOURCE_LOSS_FRACTION = 0.05
SCOPE_NOTE = (
    "Scenario calculations on the stored physical inventory; ranges and cuts "
    "are labelled scenarios and are not empirical claims about Austria."
)
REPORT_FILENAME = "capacity_report.json"
FULFILMENT_FILENAME = "fulfilment_curves.csv"
SHADOW_FILENAME = "shadow_prices.csv"

FULFILMENT_TOL = 1e-9
KINK_REL_TOL = 1e-4
ZERO_TOL = 1e-12
INVENTORY_REL_PATH = (
    "experiments/austria_stress/physical/inventory/data/inventory.json"
)

__all__ = [
    "PAPER_GRADES",
    "CUT_FRACTIONS",
    "RESOURCE_LOSS_FRACTION",
    "SCOPE_NOTE",
    "REPORT_FILENAME",
    "FULFILMENT_FILENAME",
    "SHADOW_FILENAME",
    "SolverError",
    "solve_lp",
    "solve_fulfilment",
    "shadow_prices",
    "smallest_relaxation",
    "build_scenarios",
    "robust_choke_points",
    "run_report",
    "write_outputs",
    "main",
]


class SolverError(Exception):
    """Raised when the LP solver does not return an optimal solution."""


def _clean(value: float) -> float:
    value = float(value)
    if value == 0.0:
        return 0.0
    return float(f"{value:.12g}")


def _shape(name: str, array: Any, ndim: int) -> np.ndarray:
    result = np.asarray(array, dtype=np.float64)
    if result.ndim != ndim:
        raise ValueError(f"{name} must be {ndim}-dimensional")
    if not np.all(np.isfinite(result)):
        raise ValueError(f"{name} contains non-finite values")
    return result


def _validate_system(M: Any, u: Any, R: Any, b: Any, f: Any):
    M = _shape("M", M, 2)
    u = _shape("u", u, 1)
    R = _shape("R", R, 2)
    b = _shape("b", b, 1)
    f = _shape("f", f, 1)
    n_products, n_activities = M.shape
    if u.shape != (n_products,) or f.shape != (n_products,):
        raise ValueError("u and f must match the number of product rows")
    if R.shape[1] != n_activities:
        raise ValueError("R columns must match the number of activities")
    if b.shape != (R.shape[0],):
        raise ValueError("b must match the number of resource rows")
    return M, u, R, b, f


def solve_lp(
    M: Any,
    u: Any,
    R: Any,
    b: Any,
    f: Any,
    resource_names: Iterable[str] | None = None,
    product_names: Iterable[str] | None = None,
    activity_names: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Solve max lambda subject to M x + u >= lambda f, R x <= b, x >= 0."""
    M, u, R, b, f = _validate_system(M, u, R, b, f)
    n_products, n_activities = M.shape
    n_resources = R.shape[0]
    n_variables = n_activities + 1

    c = np.zeros(n_variables, dtype=np.float64)
    c[-1] = -1.0
    A_ub = np.zeros((n_products + n_resources, n_variables), dtype=np.float64)
    A_ub[:n_products, :n_activities] = -M
    A_ub[:n_products, -1] = f
    A_ub[n_products:, :n_activities] = R
    b_ub = np.concatenate([u, b])
    bounds = [(0.0, None)] * n_variables

    result = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
    if not result.success or result.status != 0 or result.x is None:
        raise SolverError(
            f"HiGHS did not return an optimal solution: status={result.status} "
            f"message={result.message!r}"
        )
    x = np.asarray(result.x[:n_activities], dtype=np.float64)
    lam = float(result.x[-1])
    marginals = np.asarray(result.ineqlin.marginals, dtype=np.float64)
    if marginals.shape != (n_products + n_resources,):
        raise SolverError("unexpected inequality marginal shape from HiGHS")
    product_duals = -marginals[:n_products]
    resource_duals = -marginals[n_products:]

    rn = list(resource_names) if resource_names is not None else None
    pn = list(product_names) if product_names is not None else None
    an = list(activity_names) if activity_names is not None else None
    if rn is not None and len(rn) != n_resources:
        raise ValueError("resource_names length does not match R rows")
    if pn is not None and len(pn) != n_products:
        raise ValueError("product_names length does not match product rows")
    if an is not None and len(an) != n_activities:
        raise ValueError("activity_names length does not match activities")

    return {
        "status": int(result.status),
        "success": bool(result.success),
        "lambda": lam,
        "objective": lam,
        "x_vector": [float(value) for value in x],
        "x": (
            {name: float(value) for name, value in zip(an, x)}
            if an is not None
            else [float(value) for value in x]
        ),
        "resource_duals": (
            {name: float(value) for name, value in zip(rn, resource_duals)}
            if rn is not None
            else [float(value) for value in resource_duals]
        ),
        "supply_duals": (
            {name: float(value) for name, value in zip(pn, product_duals)}
            if pn is not None
            else [float(value) for value in product_duals]
        ),
    }


def solve_fulfilment(system: Any) -> dict[str, Any]:
    """Solve the fulfilment LP for a PhysicalSystem-like object."""
    return solve_lp(
        system.M,
        system.u,
        system.R,
        system.b,
        system.f,
        resource_names=system.resources,
        product_names=system.products,
        activity_names=system.activities,
    )


def shadow_prices(
    M: Any,
    u: Any,
    R: Any,
    b: Any,
    f: Any,
    resource_names: Iterable[str] | None = None,
) -> list[dict[str, Any]]:
    """LP resource duals and one-sided finite differences for every resource row."""
    M, u, R, b, f = _validate_system(M, u, R, b, f)
    names = (
        list(resource_names)
        if resource_names is not None
        else [f"resource_{index}" for index in range(R.shape[0])]
    )
    if len(names) != R.shape[0]:
        raise ValueError("resource_names length does not match R rows")
    base = solve_lp(M, u, R, b, f)
    base_lambda = base["lambda"]
    duals = base["resource_duals"]
    rows: list[dict[str, Any]] = []
    for index, name in enumerate(names):
        step = 1e-5 * max(1.0, abs(float(b[index])))
        b_plus = b.copy()
        b_plus[index] += step
        b_minus = b.copy()
        b_minus[index] -= step
        lam_plus = solve_lp(M, u, R, b_plus, f)["lambda"]
        lam_minus = solve_lp(M, u, R, b_minus, f)["lambda"]
        fd_plus = (lam_plus - base_lambda) / step
        fd_minus = (base_lambda - lam_minus) / step
        scale = max(1.0, abs(fd_plus), abs(fd_minus))
        kink = abs(fd_plus - fd_minus) > KINK_REL_TOL * scale
        bracket = (min(fd_minus, fd_plus) - KINK_REL_TOL * scale,
                   max(fd_minus, fd_plus) + KINK_REL_TOL * scale)
        dual = float(duals[index])
        rows.append(
            {
                "resource": name,
                "lambda": base_lambda,
                "dual": dual,
                "fd_plus": fd_plus,
                "fd_minus": fd_minus,
                "kink": bool(kink),
                "matches_bracket": bool(bracket[0] <= dual <= bracket[1]),
            }
        )
    return rows


def _relaxation_rows(system: Any) -> list[dict[str, Any]]:
    """Minimum additive relaxation restoring lambda = 1 for each row alone."""
    M, u, R, b, f = _validate_system(
        system.M, system.u, system.R, system.b, system.f
    )
    n_products, n_activities = M.shape
    n_resources = R.shape[0]
    rows: list[dict[str, Any]] = []

    def solve_resource(index: int) -> float | None:
        # variables: [x_0..x_{n-1}, delta]
        c = np.zeros(n_activities + 1, dtype=np.float64)
        c[-1] = 1.0
        A_ub = np.zeros((n_products + n_resources, n_activities + 1))
        A_ub[:n_products, :n_activities] = -M
        A_ub[n_products:, :n_activities] = R
        A_ub[n_products + index, -1] = -1.0
        b_ub = np.concatenate([u - f, b])
        res = linprog(
            c,
            A_ub=A_ub,
            b_ub=b_ub,
            bounds=[(0.0, None)] * (n_activities + 1),
            method="highs",
        )
        if not res.success or res.status != 0 or res.x is None:
            return None
        return max(0.0, float(res.x[-1]))

    def solve_product(index: int) -> float | None:
        c = np.zeros(n_activities + 1, dtype=np.float64)
        c[-1] = 1.0
        A_ub = np.zeros((n_products + n_resources, n_activities + 1))
        A_ub[:n_products, :n_activities] = -M
        # M x + u + delta e_g >= f  <=>  -M x - delta e_g <= u - f
        A_ub[index, -1] = -1.0
        A_ub[n_products:, :n_activities] = R
        b_ub = np.concatenate([u - f, b])
        res = linprog(
            c,
            A_ub=A_ub,
            b_ub=b_ub,
            bounds=[(0.0, None)] * (n_activities + 1),
            method="highs",
        )
        if not res.success or res.status != 0 or res.x is None:
            return None
        return max(0.0, float(res.x[-1]))

    def add_row(kind: str, name: str, base_value: float, delta: float | None):
        if delta is None:
            rows.append(
                {
                    "name": name,
                    "kind": kind,
                    "base": float(base_value),
                    "delta": None,
                    "relative_increase": None,
                    "feasible": False,
                }
            )
            return
        base_value = float(base_value)
        if abs(base_value) <= ZERO_TOL:
            relative: float | None = 0.0 if delta <= ZERO_TOL else None
        else:
            relative = delta / abs(base_value)
        rows.append(
            {
                "name": name,
                "kind": kind,
                "base": base_value,
                "delta": float(delta),
                "relative_increase": relative,
                "feasible": True,
            }
        )

    for index, name in enumerate(system.resources):
        add_row("resource", name, float(b[index]), solve_resource(index))
    for index, name in enumerate(system.products):
        add_row("product", name, float(u[index]), solve_product(index))
    return rows


def smallest_relaxation(system: Any) -> dict[str, Any]:
    """Smallest additive relaxation restoring lambda = 1 for one system."""
    solution = solve_fulfilment(system)
    lam = solution["lambda"]
    if lam >= 1.0 - FULFILMENT_TOL:
        return {
            "already_full": True,
            "lambda": lam,
            "smallest": None,
            "relaxation_rows": [],
        }
    rows = _relaxation_rows(system)
    candidates = [
        row
        for row in rows
        if row["feasible"]
        and row["relative_increase"] is not None
    ]
    smallest = None
    if candidates:
        chosen = min(
            candidates,
            key=lambda row: (
                row["relative_increase"],
                row["delta"],
                row["name"],
            ),
        )
        smallest = {
            "name": chosen["name"],
            "kind": chosen["kind"],
            "base": chosen["base"],
            "delta": chosen["delta"],
            "relative_increase": chosen["relative_increase"],
        }
    return {
        "already_full": False,
        "lambda": lam,
        "smallest": smallest,
        "relaxation_rows": rows,
    }


def _copy_system(system: Any, scenario: str) -> Any:
    return SimpleNamespace(
        scenario=scenario,
        period=system.period,
        products=tuple(system.products),
        activities=tuple(system.activities),
        resources=tuple(system.resources),
        M=np.array(system.M, dtype=np.float64, copy=True),
        u=np.array(system.u, dtype=np.float64, copy=True),
        R=np.array(system.R, dtype=np.float64, copy=True),
        b=np.array(system.b, dtype=np.float64, copy=True),
        f=np.array(system.f, dtype=np.float64, copy=True),
    )


def build_scenarios(
    inventory: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build every registered A5 scenario plus paper-supply cut scenarios."""
    if inventory is None:
        inventory = inv_mod.load_inventory()
    systems: dict[str, Any] = {}
    for name in inv_mod.scenario_names(inventory):
        system = inv_mod.build_system(inventory, name)
        systems[name] = _copy_system(system, name)

    baseline = systems["baseline"]
    selected = inv_mod.select_scenario(inventory, "baseline")
    product_index = {name: index for index, name in enumerate(baseline.products)}
    gross: dict[str, float] = {}
    for grade in PAPER_GRADES:
        if grade not in product_index:
            raise ValueError(f"paper grade {grade!r} missing from products")
        gross[grade] = float(
            selected[f"monthly.{grade}.imports_arriving"]["value"]
            + selected[f"monthly.{grade}.inventory_drawdown"]["value"]
        )
    for cut in CUT_FRACTIONS:
        name = f"paper_cut_{int(round(cut * 100))}"
        cut_system = _copy_system(baseline, name)
        for grade in PAPER_GRADES:
            index = product_index[grade]
            cut_system.u[index] = float(
                baseline.u[index] - cut * gross[grade]
            )
        systems[name] = cut_system
    return systems


def robust_choke_points(
    systems: dict[str, Any] | None = None,
    inventory: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Classify resources whose 5% loss strictly lowers lambda in every variant."""
    if systems is None:
        systems = build_scenarios(inventory)
    base_lambdas = {
        name: solve_fulfilment(system)["lambda"]
        for name, system in systems.items()
    }
    resources = tuple(next(iter(systems.values())).resources)
    table: dict[str, Any] = {}
    for index, resource in enumerate(resources):
        variants: dict[str, Any] = {}
        robust = True
        for name, system in systems.items():
            if tuple(system.resources) != resources:
                raise ValueError("scenario variants have inconsistent resources")
            b_loss = np.array(system.b, dtype=np.float64, copy=True)
            b_loss[index] *= 1.0 - RESOURCE_LOSS_FRACTION
            loss_system = _copy_system(system, system.scenario)
            loss_system.b = b_loss
            loss_lambda = solve_fulfilment(loss_system)["lambda"]
            reduction = base_lambdas[name] - loss_lambda
            reduces = bool(reduction > FULFILMENT_TOL)
            robust = robust and reduces
            variants[name] = {
                "base_lambda": base_lambdas[name],
                "loss_lambda": loss_lambda,
                "reduction": reduction,
                "reduces": reduces,
            }
        table[resource] = {"robust": bool(robust), "variants": variants}
    return table


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_report(inventory: dict[str, Any] | None = None) -> dict[str, Any]:
    """Compute every report section for the stored inventory."""
    if inventory is None:
        inventory = inv_mod.load_inventory()
    systems = build_scenarios(inventory)
    scenario_names = list(systems)

    scenario_results: dict[str, Any] = {}
    shadow_rows: list[dict[str, Any]] = []
    relaxations: dict[str, Any] = {}
    for name, system in systems.items():
        solution = solve_fulfilment(system)
        scenario_results[name] = {
            "lambda": solution["lambda"],
            "x": solution["x"],
            "objective": solution["objective"],
            "status": solution["status"],
            "success": solution["success"],
            "resource_duals": solution["resource_duals"],
            "supply_duals": solution["supply_duals"],
        }
        for row in shadow_prices(
            system.M,
            system.u,
            system.R,
            system.b,
            system.f,
            system.resources,
        ):
            shadow_rows.append({"scenario": name, **row})
        relaxations[name] = smallest_relaxation(system)

    cut_rows: list[dict[str, Any]] = []
    energy_names = set()
    paper_names = set()
    for cut in CUT_FRACTIONS:
        piece = int(round(cut * 100))
        energy_name = f"energy_cut_{piece}"
        paper_name = f"paper_cut_{piece}"
        energy_names.add(energy_name)
        paper_names.add(paper_name)
        cut_rows.append(
            {
                "family": "energy",
                "cut_fraction": float(cut),
                "scenario": energy_name,
                "lambda": scenario_results[energy_name]["lambda"],
            }
        )
        cut_rows.append(
            {
                "family": "paper",
                "cut_fraction": float(cut),
                "scenario": paper_name,
                "lambda": scenario_results[paper_name]["lambda"],
            }
        )
    for name in scenario_names:
        if name in energy_names or name in paper_names:
            continue
        cut_rows.append(
            {
                "family": "variant",
                "cut_fraction": None,
                "scenario": name,
                "lambda": scenario_results[name]["lambda"],
            }
        )

    robust_table = robust_choke_points(systems)

    report = {
        "metadata": {
            "scope": "scenario-only",
            "scope_note": SCOPE_NOTE,
            "period": inventory["period"],
            "reference_year": int(inventory["reference_year"]),
            "geography": inventory["geography"],
            "inventory": {
                "path": INVENTORY_REL_PATH,
                "sha256": _sha256_file(inv_mod.INVENTORY_PATH),
                "scenarios": inv_mod.scenario_names(inventory),
            },
            "solver": {"method": "highs"},
            "cut_fractions": [float(value) for value in CUT_FRACTIONS],
            "paper_grades": list(PAPER_GRADES),
            "resource_loss_fraction": float(RESOURCE_LOSS_FRACTION),
        },
        "scenarios": scenario_results,
        "cut_curves": cut_rows,
        "relaxations": relaxations,
        "shadow_prices": shadow_rows,
        "robust_choke_points": robust_table,
    }
    return _clean_report(report)


def _clean_report(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _clean_report(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean_report(item) for item in value]
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        return _clean(float(value))
    return value


def _fmt(value: float | None) -> str:
    if value is None:
        return ""
    return f"{_clean(float(value)):.12g}"


def _bool_text(value: bool) -> str:
    return "true" if value else "false"


def write_outputs(report: dict[str, Any], output_dir: Path) -> None:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / REPORT_FILENAME
    report_path.write_text(
        json.dumps(report, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )

    with (output_dir / FULFILMENT_FILENAME).open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.writer(handle)
        writer.writerow(["family", "cut_fraction", "scenario", "lambda"])
        for row in report["cut_curves"]:
            writer.writerow(
                [
                    row["family"],
                    _fmt(row["cut_fraction"]),
                    row["scenario"],
                    _fmt(row["lambda"]),
                ]
            )

    with (output_dir / SHADOW_FILENAME).open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "scenario",
                "resource",
                "lambda",
                "dual",
                "fd_plus",
                "fd_minus",
                "kink",
                "matches_bracket",
            ]
        )
        for row in report["shadow_prices"]:
            writer.writerow(
                [
                    row["scenario"],
                    row["resource"],
                    _fmt(row["lambda"]),
                    _fmt(row["dual"]),
                    _fmt(row["fd_plus"]),
                    _fmt(row["fd_minus"]),
                    _bool_text(row["kink"]),
                    _bool_text(row["matches_bracket"]),
                ]
            )


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run capacity scenarios on the stored physical inventory."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=HERE / "results",
        help="directory for report and tables",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)
    inventory = inv_mod.load_inventory()
    report = run_report(inventory)
    write_outputs(report, args.output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
