"""K2 cost-division arithmetic and K6 permutation expectation checks.

The test reads the stored extracts through the public table loader, runs the
diagnostic command with --output-dir into a temporary directory, and compares
the generated scorecard with independent arithmetic on the same stored tables.
Synthetic constant-series and four-observation exact rational fixtures are
constructed in memory.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import itertools
import json
import math
import os
import subprocess
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
KLIMAN = ROOT / "experiments" / "kliman"
DATA = KLIMAN / "data"
if str(DATA) not in sys.path:
    sys.path.insert(0, str(DATA))

import tables as kl_tables  # noqa: E402

SAMPLES = ("primary_21", "all_eligible_74")
COSTS = ("C0", "C_tax", "C_imp")
TOL = 1e-12


def close(lhs: float, rhs: float, tol: float = TOL) -> bool:
    return abs(lhs - rhs) <= tol * max(1.0, abs(lhs), abs(rhs))


def center(values: np.ndarray) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    return arr - float(np.mean(arr))


def series_summary(values: np.ndarray) -> dict[str, object]:
    z = np.asarray(values, dtype=float)
    centered = center(z)
    sumsq = float(np.sum(z * z))
    s = float(np.sum(centered * centered))
    minimum = float(np.min(z))
    maximum = float(np.max(z))
    constant = bool(minimum == maximum)
    near = bool(
        (not constant) and s <= 1e-20 * max(1.0, sumsq)
    )
    return {
        "n": int(z.size),
        "min": minimum,
        "max": maximum,
        "mean": float(np.mean(z)),
        "sum_squares": sumsq,
        "centered_sum_of_squares": s,
        "constant": constant,
        "numerically_near_degenerate": near,
    }


def correlation_report(
    a: np.ndarray,
    b: np.ndarray,
    sa: dict[str, object],
    sb: dict[str, object],
) -> dict[str, object]:
    ca = center(a)
    cb = center(b)
    sum_a = float(np.sum(ca * ca))
    sum_b = float(np.sum(cb * cb))
    cross = float(np.sum(ca * cb))
    constant_operand = bool(sa["constant"] or sb["constant"])
    near = bool(
        sa["numerically_near_degenerate"]
        or sb["numerically_near_degenerate"]
        or sum_a * sum_b
        <= 1e-40 * max(1.0, float(sa["sum_squares"]) * float(sb["sum_squares"]))
    )
    if sum_a * sum_b > 0.0 and not constant_operand:
        value: float | None = cross / math.sqrt(sum_a * sum_b)
        defined = True
        reason = None
    else:
        value = None
        defined = False
        if constant_operand:
            reason = "constant series"
        elif sum_a * sum_b == 0.0:
            reason = "zero centred sum of squares"
        else:
            reason = "correlation undefined"
    return {
        "value": value,
        "defined": defined,
        "reason": reason,
        "near_degenerate": near,
        "constant_operand": constant_operand,
        "B_ab": cross,
        "S_a": sum_a,
        "S_b": sum_b,
    }


def independent_e2(
    p_all: np.ndarray,
    v_all: np.ndarray,
    c_all: np.ndarray,
    idx: np.ndarray,
) -> dict[str, object]:
    p = p_all[idx]
    v = v_all[idx]
    c = c_all[idx]
    n = int(idx.size)
    log_p = np.log(p)
    log_v = np.log(v)
    log_c = np.log(c)
    x = np.log(v / c)
    y = np.log(p / c)
    e = y - x
    arrays = {
        "P": p,
        "V": v,
        "log_P": log_p,
        "log_V": log_v,
        "P_over_C": p / c,
        "V_over_C": v / c,
        "x": x,
        "y": y,
        "e": e,
    }
    series = {name: series_summary(values) for name, values in arrays.items()}
    correlations = {
        "raw_level": correlation_report(p, v, series["P"], series["V"]),
        "raw_log": correlation_report(
            log_p, log_v, series["log_P"], series["log_V"]
        ),
        "adjusted_level": correlation_report(
            p / c, v / c, series["P_over_C"], series["V_over_C"]
        ),
        "adjusted_log": correlation_report(x, y, series["x"], series["y"]),
    }
    cx = center(x)
    cy = center(y)
    ce = center(e)
    s_x = float(np.sum(cx * cx))
    s_y = float(np.sum(cy * cy))
    s_e = float(np.sum(ce * ce))
    b_xy = float(np.sum(cx * cy))
    b_ye = float(np.sum(cy * ce))
    d_squared = float(s_e / float(n))
    d_value = math.sqrt(d_squared)
    max_rel_dev = float(np.max(np.abs(p / v - 1.0)))
    applicable = bool(s_e < s_x and s_y > 0.0)
    if applicable:
        rhs: float | None = math.sqrt(1.0 - s_e / s_x)
        positive_rhs: bool | None = bool(rhs > 0.0)
        rho_xy = correlations["adjusted_log"]["value"]
        holds: bool | None = bool(
            rho_xy is not None and float(rho_xy) >= rhs
        )
        equality: bool | None = bool(
            abs(b_ye) <= TOL * max(1.0, abs(b_ye))
        )
        reason = None
    else:
        rhs = None
        positive_rhs = None
        holds = None
        equality = None
        reason = "S(e) >= S(x)" if not (s_e < s_x) else "S(y) <= 0"
    first_lhs = 2.0 * b_xy
    first_rhs = s_x + s_y - s_e
    second_lhs = b_xy * b_xy - s_y * (s_x - s_e)
    second_rhs = (s_y - b_xy) * (s_y - b_xy)
    both_vary = bool(s_x > 0.0 and s_y > 0.0)
    zero_residual = s_e - (s_x + s_y)
    zero_requires = (
        bool(abs(zero_residual) <= TOL * max(1.0, abs(s_e), abs(s_x + s_y)))
        if both_vary
        else None
    )
    constant_series = sorted(
        name for name, summary in series.items() if summary["constant"]
    )
    near_series = sorted(
        name
        for name, summary in series.items()
        if summary["numerically_near_degenerate"]
    )
    near_corr = sorted(
        name for name, report in correlations.items() if report["near_degenerate"]
    )
    undefined_corr = sorted(
        name for name, report in correlations.items() if not report["defined"]
    )
    k2 = {
        "defined": True,
        "applicable": applicable,
        "applicable_condition": "S(e) < S(x) and S(y) > 0",
        "condition_terms": {"S_e_lt_S_x": bool(s_e < s_x), "S_y_gt_0": bool(s_y > 0.0)},
        "not_applicable_reason": reason,
        "S_x": s_x,
        "S_y": s_y,
        "S_e": s_e,
        "rho_xy": correlations["adjusted_log"]["value"],
        "rhs": rhs,
        "positive_rhs": positive_rhs,
        "holds": holds,
        "equality": equality,
        "B_ye": b_ye,
        "equality_residual": b_ye,
        "first_lhs": first_lhs,
        "first_rhs": first_rhs,
        "first_residual": first_lhs - first_rhs,
        "second_lhs": second_lhs,
        "second_rhs": second_rhs,
        "second_residual": second_lhs - second_rhs,
        "zero_condition": {
            "S_e": s_e,
            "S_x_plus_S_y": s_x + s_y,
            "residual": zero_residual,
            "both_series_vary": both_vary,
            "zero_requires": zero_requires,
        },
    }
    return {
        "series": series,
        "correlations": correlations,
        "sums": {
            "S_x": s_x,
            "S_y": s_y,
            "S_e": s_e,
            "B_xy": b_xy,
            "B_ye": b_ye,
        },
        "dispersion": {
            "D": d_value,
            "D_squared": d_squared,
            "max_relative_deviation": max_rel_dev,
        },
        "k2": k2,
        "flags": {
            "constant_series": constant_series,
            "near_degenerate_series": near_series,
            "near_degenerate_correlations": near_corr,
            "undefined_correlations": undefined_corr,
        },
        "x": x,
        "y": y,
        "log_p": log_p,
        "log_v": log_v,
        "log_c": log_c,
    }


def independent_ols(
    design: np.ndarray,
    response: np.ndarray,
    column_names: list[str],
) -> dict[str, object]:
    x = np.asarray(design, dtype=float)
    y = np.asarray(response, dtype=float)
    n, k = x.shape
    u, singular_values, vt = np.linalg.svd(x, full_matrices=False)
    sigma_max = float(singular_values[0]) if singular_values.size else 0.0
    tolerance = (
        float(max(x.shape) * np.finfo(float).eps * sigma_max)
        if singular_values.size
        else 0.0
    )
    rank = int(np.sum(singular_values > tolerance))
    rank_deficient = bool(rank < k)
    collinear: set[str] = set()
    for index in range(singular_values.size):
        if singular_values[index] <= tolerance:
            vector = vt[index]
            max_abs = float(np.max(np.abs(vector))) if vector.size else 0.0
            for j, name in enumerate(column_names):
                if abs(float(vector[j])) > 1e-8 * max(max_abs, 1e-300):
                    collinear.add(name)
    if rank == k:
        beta, *_ = np.linalg.lstsq(x, y, rcond=None)
        coefficients: dict[str, float] | None = {
            name: float(beta[j]) for j, name in enumerate(column_names)
        }
    else:
        coefficients = None
    if rank > 0:
        fitted = u[:, :rank] @ (u[:, :rank].T @ y)
    else:
        fitted = np.zeros_like(y)
    residuals = y - fitted
    rss = float(np.sum(residuals * residuals))
    tss = float(np.sum((y - float(np.mean(y))) ** 2))
    r_squared = float(1.0 - rss / tss) if tss > 0.0 else None
    condition_number = (
        float(singular_values[0] / singular_values[-1])
        if singular_values.size and singular_values[-1] > 0.0
        else None
    )
    return {
        "n": n,
        "rank": rank,
        "rank_tolerance": tolerance,
        "rank_deficient": rank_deficient,
        "singular_values": singular_values,
        "condition_number": condition_number,
        "collinear_columns": sorted(collinear),
        "coefficients": coefficients,
        "residual_sum_of_squares": rss,
        "total_sum_of_squares": tss,
        "explained_sum_of_squares": tss - rss,
        "r_squared": r_squared,
    }


class K2K6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tables = kl_tables.load_tables()
        cls.validation = kl_tables.load_validation_report()
        cls.codes = tuple(str(code) for code in cls.tables.codes)
        cls.p_all = np.asarray(cls.tables.P_euros, dtype=float)
        cls.h_all = np.asarray(cls.tables.h_hours, dtype=float)
        cls.a_matrix = np.asarray(cls.tables.A, dtype=float)
        cls.g_matrix = np.asarray(cls.tables.G, dtype=float)
        cls.h_embodied = np.asarray(cls.tables.H, dtype=float)
        cls.v_embodied = np.asarray(cls.tables.v, dtype=float)
        primary_codes = list(cls.validation["samples"]["primary_21"])
        cls.sample_indices = {
            "primary_21": np.asarray(
                [cls.codes.index(code) for code in primary_codes], dtype=int
            ),
            "all_eligible_74": np.arange(len(cls.codes), dtype=int),
        }
        primary_idx = cls.sample_indices["primary_21"]
        cls.alpha = float(np.sum(cls.p_all[primary_idx])) / float(
            np.sum(cls.h_embodied[primary_idx])
        )
        cls.v_all = cls.alpha * cls.h_embodied
        cls.costs = {
            "C0": np.asarray(cls.tables.C0, dtype=float),
            "C_tax": np.asarray(cls.tables.C_tax, dtype=float),
            "C_imp": np.asarray(cls.tables.C_imp, dtype=float),
        }
        cls._tmp = tempfile.TemporaryDirectory()
        cls.output_dir = Path(cls._tmp.name) / "output"
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        cls.process = subprocess.run(
            [
                sys.executable,
                str(KLIMAN / "driver.py"),
                "--output-dir",
                str(cls.output_dir),
            ],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
        )
        if cls.process.returncode == 0:
            cls.scorecard = json.loads(
                (cls.output_dir / "scorecard.json").read_text(encoding="utf-8")
            )
            cls.report = (cls.output_dir / "report.md").read_text(encoding="utf-8")
        else:
            cls.scorecard = None
            cls.report = None

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def assert_close_value(self, lhs: float, rhs: float, message: str) -> None:
        self.assertTrue(close(lhs, rhs), f"{message}: {lhs!r} != {rhs!r}")

    def assert_output_ready(self) -> None:
        self.assertEqual(
            self.process.returncode,
            0,
            f"driver exited {self.process.returncode}: {self.process.stderr}",
        )
        self.assertIsNotNone(self.scorecard)

    def test_e2_and_k2_match_independent_arithmetic(self) -> None:
        self.assert_output_ready()
        assert self.scorecard is not None
        self.assert_close_value(
            float(self.scorecard["alpha"]["value"]),
            self.alpha,
            "alpha value",
        )
        self.assertEqual(
            self.scorecard["alpha"]["formula"],
            "sum_{i in primary_21} P_i / sum_{i in primary_21} H_i",
        )
        for sample_name in SAMPLES:
            idx = self.sample_indices[sample_name]
            sample_codes = [self.codes[int(i)] for i in idx]
            for cost_name in COSTS:
                independent = independent_e2(
                    self.p_all,
                    self.v_all,
                    self.costs[cost_name],
                    idx,
                )
                block = self.scorecard["e2"][sample_name][cost_name]
                label = f"{sample_name}/{cost_name}"
                self.assertEqual(block["sample"], sample_name, label)
                self.assertEqual(block["cost_convention"], cost_name, label)
                self.assertEqual(block["sample_size"], int(idx.size), label)
                self.assertEqual(block["membership_codes"], sample_codes, label)
                self.assertTrue(block["availability"]["all_scored_denominators_positive"], label)
                self.assertEqual(block["availability"]["unavailable_codes"], [], label)
                self.assertTrue(block["availability"]["no_epsilon_or_log_substitution"], label)
                for key in ("S_x", "S_y", "S_e", "B_xy", "B_ye"):
                    self.assert_close_value(
                        float(block["sums"][key]),
                        float(independent["sums"][key]),
                        f"{label} sums {key}",
                    )
                self.assertTrue(
                    close(
                        float(block["sums"]["S_e"]),
                        float(block["sums"]["S_x"])
                        + float(block["sums"]["S_y"])
                        - 2.0 * float(block["sums"]["B_xy"]),
                    ),
                    f"{label} K2 S(e) = S(x)+S(y)-2B(x,y)",
                )
                self.assert_close_value(
                    float(block["k2"]["S_e"]),
                    float(independent["sums"]["S_e"]),
                    f"{label} k2 S_e",
                )
                for series_name, expected_series in independent["series"].items():
                    stored_series = block["series"][series_name]
                    self.assertEqual(
                        stored_series["n"],
                        expected_series["n"],
                        f"{label} series {series_name} n",
                    )
                    for field in (
                        "min",
                        "max",
                        "mean",
                        "sum_squares",
                        "centered_sum_of_squares",
                    ):
                        self.assert_close_value(
                            float(stored_series[field]),
                            float(expected_series[field]),
                            f"{label} series {series_name} {field}",
                        )
                    self.assertEqual(
                        stored_series["constant"],
                        expected_series["constant"],
                        f"{label} series {series_name} constant",
                    )
                    self.assertEqual(
                        stored_series["numerically_near_degenerate"],
                        expected_series["numerically_near_degenerate"],
                        f"{label} series {series_name} near-degenerate",
                    )
                for corr_name, expected_corr in independent["correlations"].items():
                    stored_corr = block["correlations"][corr_name]
                    self.assertEqual(
                        stored_corr["defined"],
                        expected_corr["defined"],
                        f"{label} corr {corr_name} defined",
                    )
                    self.assertEqual(
                        stored_corr["reason"],
                        expected_corr["reason"],
                        f"{label} corr {corr_name} reason",
                    )
                    self.assertEqual(
                        stored_corr["near_degenerate"],
                        expected_corr["near_degenerate"],
                        f"{label} corr {corr_name} near_degenerate",
                    )
                    self.assertEqual(
                        stored_corr["constant_operand"],
                        expected_corr["constant_operand"],
                        f"{label} corr {corr_name} constant_operand",
                    )
                    self.assert_close_value(
                        float(stored_corr["B_ab"]),
                        float(expected_corr["B_ab"]),
                        f"{label} corr {corr_name} B_ab",
                    )
                    self.assert_close_value(
                        float(stored_corr["S_a"]),
                        float(expected_corr["S_a"]),
                        f"{label} corr {corr_name} S_a",
                    )
                    self.assert_close_value(
                        float(stored_corr["S_b"]),
                        float(expected_corr["S_b"]),
                        f"{label} corr {corr_name} S_b",
                    )
                    if expected_corr["defined"]:
                        self.assert_close_value(
                            float(stored_corr["value"]),
                            float(expected_corr["value"]),
                            f"{label} corr {corr_name} value",
                        )
                    else:
                        self.assertIsNone(stored_corr["value"], label)
                for key in ("S_x", "S_y", "S_e", "B_xy", "B_ye"):
                    self.assert_close_value(
                        float(block["sums"][key]),
                        float(independent["sums"][key]),
                        f"{label} sums {key}",
                    )
                disp = block["dispersion"]
                self.assert_close_value(
                    float(disp["D"]),
                    float(independent["dispersion"]["D"]),
                    f"{label} D",
                )
                self.assert_close_value(
                    float(disp["D_squared"]),
                    float(independent["dispersion"]["D_squared"]),
                    f"{label} D_squared",
                )
                self.assert_close_value(
                    float(disp["max_relative_deviation"]),
                    float(independent["dispersion"]["max_relative_deviation"]),
                    f"{label} max relative deviation",
                )
                self.assertTrue(disp["max_relative_deviation_defined"], label)
                k2 = block["k2"]
                expected_k2 = independent["k2"]
                self.assertEqual(k2["applicable"], expected_k2["applicable"], label)
                self.assertEqual(
                    k2["not_applicable_reason"],
                    expected_k2["not_applicable_reason"],
                    label,
                )
                for field in ("S_x", "S_y", "S_e", "B_ye", "equality_residual"):
                    self.assert_close_value(
                        float(k2[field]),
                        float(expected_k2[field]),
                        f"{label} k2 {field}",
                    )
                self.assertEqual(k2["applicable_condition"], expected_k2["applicable_condition"], label)
                self.assertEqual(k2["condition_terms"], expected_k2["condition_terms"], label)
                self.assertEqual(k2["equality"], expected_k2["equality"], label)
                if expected_k2["rhs"] is not None:
                    self.assert_close_value(
                        float(k2["rhs"]),
                        float(expected_k2["rhs"]),
                        f"{label} k2 rhs",
                    )
                    self.assertEqual(k2["positive_rhs"], expected_k2["positive_rhs"], label)
                    self.assertEqual(k2["holds"], expected_k2["holds"], label)
                    rho_xy = block["correlations"]["adjusted_log"]["value"]
                    self.assert_close_value(
                        float(k2["rho_xy"]),
                        float(rho_xy),
                        f"{label} k2 rho_xy binding",
                    )
                    self.assertEqual(
                        k2["holds"],
                        bool(rho_xy >= k2["rhs"]),
                        f"{label} k2 holds relation",
                    )
                    self.assertTrue(
                        bool(rho_xy >= k2["rhs"]),
                        f"{label} K2 bound should hold on stored vectors",
                    )
                    self.assertEqual(
                        k2["equality"],
                        bool(abs(k2["B_ye"]) <= TOL * max(1.0, abs(k2["B_ye"]))),
                        f"{label} k2 equality iff B(y,e)=0",
                    )
                else:
                    self.assertIsNone(k2["rhs"], label)
                    self.assertIsNone(k2["positive_rhs"], label)
                    self.assertIsNone(k2["holds"], label)
                    self.assertIsNone(k2["equality"], label)
                first = k2["polynomial_residuals"]["first"]
                self.assert_close_value(
                    float(first["lhs"]),
                    float(expected_k2["first_lhs"]),
                    f"{label} first lhs",
                )
                self.assert_close_value(
                    float(first["rhs"]),
                    float(expected_k2["first_rhs"]),
                    f"{label} first rhs",
                )
                self.assert_close_value(
                    float(first["residual"]),
                    float(expected_k2["first_residual"]),
                    f"{label} first residual",
                )
                self.assertTrue(first["within_tolerance"], label)
                self.assertTrue(
                    close(float(first["lhs"]), float(first["rhs"])),
                    f"{label} first polynomial identity",
                )
                self.assert_close_value(
                    float(first["lhs"]),
                    2.0 * float(block["sums"]["B_xy"]),
                    f"{label} first lhs from B_xy",
                )
                self.assert_close_value(
                    float(first["rhs"]),
                    float(block["sums"]["S_x"])
                    + float(block["sums"]["S_y"])
                    - float(block["sums"]["S_e"]),
                    f"{label} first rhs from S sums",
                )
                second = k2["polynomial_residuals"]["second"]
                self.assert_close_value(
                    float(second["lhs"]),
                    float(expected_k2["second_lhs"]),
                    f"{label} second lhs",
                )
                self.assert_close_value(
                    float(second["rhs"]),
                    float(expected_k2["second_rhs"]),
                    f"{label} second rhs",
                )
                self.assert_close_value(
                    float(second["residual"]),
                    float(expected_k2["second_residual"]),
                    f"{label} second residual",
                )
                self.assertTrue(second["within_tolerance"], label)
                self.assertTrue(
                    close(float(second["lhs"]), float(second["rhs"])),
                    f"{label} second polynomial identity",
                )
                self.assert_close_value(
                    float(second["lhs"]),
                    float(block["sums"]["B_xy"]) ** 2
                    - float(block["sums"]["S_y"])
                    * (float(block["sums"]["S_x"]) - float(block["sums"]["S_e"])),
                    f"{label} second lhs from sums",
                )
                self.assert_close_value(
                    float(second["rhs"]),
                    (float(block["sums"]["S_y"]) - float(block["sums"]["B_xy"])) ** 2,
                    f"{label} second rhs from sums",
                )
                zero = k2["zero_correlation_condition"]
                self.assert_close_value(
                    float(zero["S_e"]),
                    float(expected_k2["zero_condition"]["S_e"]),
                    f"{label} zero S_e",
                )
                self.assert_close_value(
                    float(zero["S_x_plus_S_y"]),
                    float(expected_k2["zero_condition"]["S_x_plus_S_y"]),
                    f"{label} zero S_x+S_y",
                )
                self.assert_close_value(
                    float(zero["residual"]),
                    float(expected_k2["zero_condition"]["residual"]),
                    f"{label} zero residual",
                )
                self.assertEqual(
                    zero["both_series_vary"],
                    expected_k2["zero_condition"]["both_series_vary"],
                    label,
                )
                self.assertEqual(
                    zero["zero_requires"],
                    expected_k2["zero_condition"]["zero_requires"],
                    label,
                )
                self.assertEqual(
                    zero["zero_requires"],
                    bool(close(zero["S_e"], zero["S_x_plus_S_y"]))
                    if zero["both_series_vary"]
                    else None,
                    f"{label} zero correlation condition binding",
                )
                self.assertEqual(
                    block["flags"]["constant_series"],
                    independent["flags"]["constant_series"],
                    label,
                )
                self.assertEqual(
                    block["flags"]["near_degenerate_series"],
                    independent["flags"]["near_degenerate_series"],
                    label,
                )
                self.assertEqual(
                    block["flags"]["near_degenerate_correlations"],
                    independent["flags"]["near_degenerate_correlations"],
                    label,
                )
                self.assertEqual(
                    block["flags"]["undefined_correlations"],
                    independent["flags"]["undefined_correlations"],
                    label,
                )
                self._check_regressions(block, independent, label)

    def _check_regressions(
        self, block: dict[str, object], independent: dict[str, object], label: str
    ) -> None:
        n = int(block["sample_size"])
        design_main = np.column_stack(
            [
                np.ones(n, dtype=float),
                independent["log_v"],
                independent["log_c"],
            ]
        )
        expected_main = independent_ols(
            design_main,
            independent["log_p"],
            ["intercept", "log_V", "log_C"],
        )
        design_adjusted = np.column_stack(
            [np.ones(n, dtype=float), independent["x"]]
        )
        expected_adjusted = independent_ols(
            design_adjusted,
            independent["y"],
            ["intercept", "log_V_over_C"],
        )
        checks = (
            (
                "main_log_price_on_log_value_log_cost",
                expected_main,
                "log_P",
            ),
            (
                "adjusted_margin_log_ratio",
                expected_adjusted,
                "log_P_over_C",
            ),
        )
        for key, expected, response_name in checks:
            stored = block["regressions"][key]
            self.assertEqual(stored["response"], response_name, f"{label} {key} response")
            self.assertEqual(stored["n"], n, f"{label} {key} n")
            self.assertEqual(
                stored["rank"],
                expected["rank"],
                f"{label} {key} rank",
            )
            self.assertEqual(
                stored["rank_deficient"],
                expected["rank_deficient"],
                f"{label} {key} rank_deficient",
            )
            self.assertEqual(
                stored["collinear_columns"],
                expected["collinear_columns"],
                f"{label} {key} collinear_columns",
            )
            self.assert_close_value(
                float(stored["rank_tolerance"]),
                float(expected["rank_tolerance"]),
                f"{label} {key} rank_tolerance",
            )
            self.assertEqual(
                len(stored["singular_values"]),
                len(expected["singular_values"]),
                f"{label} {key} singular_values length",
            )
            for stored_sv, expected_sv in zip(
                stored["singular_values"], expected["singular_values"]
            ):
                self.assert_close_value(
                    float(stored_sv), float(expected_sv), f"{label} {key} sv"
                )
            if expected["rank_deficient"]:
                self.assertIsNone(stored["coefficients"], f"{label} {key} coefficients")
                self.assertIsNotNone(
                    stored["coefficients_reason"], f"{label} {key} reason"
                )
                self.assertTrue(
                    len(stored["collinear_columns"]) > 0,
                    f"{label} {key} rank deficient names collinear columns",
                )
            else:
                self.assertIsNotNone(stored["coefficients"], f"{label} {key} coefficients")
                self.assertIsNone(stored["coefficients_reason"], f"{label} {key} reason")
                self.assertEqual(
                    sorted(stored["coefficients"]),
                    sorted(expected["coefficients"]),
                    f"{label} {key} coefficient names",
                )
                for name, expected_value in expected["coefficients"].items():
                    self.assert_close_value(
                        float(stored["coefficients"][name]),
                        float(expected_value),
                        f"{label} {key} coefficient {name}",
                    )
            self.assert_close_value(
                float(stored["residual_sum_of_squares"]),
                float(expected["residual_sum_of_squares"]),
                f"{label} {key} rss",
            )
            self.assert_close_value(
                float(stored["total_sum_of_squares"]),
                float(expected["total_sum_of_squares"]),
                f"{label} {key} tss",
            )
            self.assert_close_value(
                float(stored["explained_sum_of_squares"]),
                float(expected["explained_sum_of_squares"]),
                f"{label} {key} ess",
            )
            if expected["r_squared"] is not None:
                self.assert_close_value(
                    float(stored["r_squared"]),
                    float(expected["r_squared"]),
                    f"{label} {key} r_squared",
                )
            if expected["condition_number"] is not None:
                self.assert_close_value(
                    float(stored["condition_number"]),
                    float(expected["condition_number"]),
                    f"{label} {key} condition_number",
                )
        self.assertIn("column_names", block["regressions"]["main_log_price_on_log_value_log_cost"])
        self.assertEqual(
            block["regressions"]["main_log_price_on_log_value_log_cost"]["column_names"],
            ["intercept", "log_V", "log_C"],
            f"{label} main regression columns",
        )
        self.assertEqual(
            block["regressions"]["adjusted_margin_log_ratio"]["column_names"],
            ["intercept", "log_V_over_C"],
            f"{label} adjusted regression columns",
        )

    def test_constant_series_correlation_is_undefined_not_zero(self) -> None:
        constant = np.full(6, 0.42, dtype=float)
        varying = np.array([0.1, 0.3, -0.2, 0.7, 0.0, -0.4], dtype=float)
        summary_constant = series_summary(constant)
        summary_varying = series_summary(varying)
        self.assertTrue(summary_constant["constant"])
        self.assertEqual(summary_constant["centered_sum_of_squares"], 0.0)
        report = correlation_report(
            constant, varying, summary_constant, summary_varying
        )
        self.assertIsNone(report["value"])
        self.assertFalse(report["defined"])
        self.assertEqual(report["reason"], "constant series")
        self.assertTrue(report["constant_operand"])
        self.assertEqual(report["B_ab"], 0.0)
        reverse = correlation_report(
            varying, constant, summary_varying, summary_constant
        )
        self.assertIsNone(reverse["value"])
        self.assertFalse(reverse["defined"])
        self.assertEqual(reverse["reason"], "constant series")
        if self.process.returncode == 0 and self.scorecard is not None:
            for sample_name in SAMPLES:
                for cost_name in COSTS:
                    block = self.scorecard["e2"][sample_name][cost_name]
                    for corr_name, corr in block["correlations"].items():
                        self.assertIn("defined", corr)
                        self.assertIn("reason", corr)
                        if not corr["defined"]:
                            self.assertEqual(corr["reason"], "constant series")
                            self.assertIsNone(corr["value"])

    def test_k6_exact_four_observation_rational_permutation(self) -> None:
        n = 4
        x = tuple(Fraction(value) for value in (1, 2, 4, 7))
        y = tuple(Fraction(value) for value in (3, 1, 4, 2))

        def mean(values: tuple[Fraction, ...]) -> Fraction:
            return sum(values, Fraction(0)) / n

        def centered(values: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
            m = mean(values)
            return tuple(value - m for value in values)

        def variance(values: tuple[Fraction, ...]) -> Fraction:
            c = centered(values)
            return sum((value * value for value in c), Fraction(0)) / n

        def covariance(
            a: tuple[Fraction, ...], b: tuple[Fraction, ...]
        ) -> Fraction:
            ca = centered(a)
            cb = centered(b)
            return sum((av * bv for av, bv in zip(ca, cb)), Fraction(0)) / n

        var_x = variance(x)
        var_y = variance(y)
        cov_xy = covariance(x, y)
        e_obs = tuple(y[i] - x[i] for i in range(n))
        d_squared_obs = variance(e_obs)
        self.assertEqual(d_squared_obs, var_x + var_y - 2 * cov_xy)
        squared_errors: list[Fraction] = []
        covariances: list[Fraction] = []
        for perm in itertools.permutations(range(n)):
            x_perm = tuple(x[perm[i]] for i in range(n))
            e_perm = tuple(y[i] - x_perm[i] for i in range(n))
            d_squared = variance(e_perm)
            cov_perm = covariance(x_perm, y)
            self.assertEqual(d_squared, var_x + var_y - 2 * cov_perm)
            squared_errors.append(d_squared)
            covariances.append(cov_perm)
        self.assertEqual(len(squared_errors), 24)
        expected_mean = sum(squared_errors, Fraction(0)) / len(squared_errors)
        self.assertEqual(expected_mean, var_x + var_y)
        self.assertEqual(expected_mean - d_squared_obs, 2 * cov_xy)
        self.assertEqual(
            expected_mean - d_squared_obs,
            2 * covariance(x, y),
        )
        for i in range(len(squared_errors)):
            for j in range(len(squared_errors)):
                if squared_errors[i] < squared_errors[j]:
                    self.assertGreater(covariances[i], covariances[j])
                if squared_errors[i] == squared_errors[j]:
                    self.assertEqual(covariances[i], covariances[j])

    def test_k6_real_vector_expectation_identity_matches(self) -> None:
        self.assert_output_ready()
        assert self.scorecard is not None
        for sample_name in SAMPLES:
            idx = self.sample_indices[sample_name]
            n = int(idx.size)
            for cost_name in COSTS:
                independent = independent_e2(
                    self.p_all,
                    self.v_all,
                    self.costs[cost_name],
                    idx,
                )
                sums = independent["sums"]
                var_x = float(sums["S_x"]) / n
                var_y = float(sums["S_y"]) / n
                cov_xy = float(sums["B_xy"]) / n
                d_squared = float(independent["dispersion"]["D_squared"])
                label = f"{sample_name}/{cost_name}"
                k6 = self.scorecard["control_a"][sample_name][cost_name][
                    "k6_expectation_identity"
                ]
                self.assertEqual(k6["n"], n, label)
                self.assertEqual(k6["draw_count"], 9999, label)
                self.assert_close_value(float(k6["variance_x"]), var_x, f"{label} variance_x")
                self.assert_close_value(float(k6["variance_y"]), var_y, f"{label} variance_y")
                self.assert_close_value(float(k6["covariance_xy"]), cov_xy, f"{label} covariance_xy")
                self.assert_close_value(
                    float(k6["D_squared_observed"]), d_squared, f"{label} D_squared_observed"
                )
                theoretical = var_x + var_y
                two_cov = 2.0 * cov_xy
                decomposition = d_squared + two_cov
                self.assert_close_value(
                    float(k6["theoretical_E_D_squared"]),
                    theoretical,
                    f"{label} theoretical E[D*^2]",
                )
                self.assert_close_value(
                    float(k6["theoretical_E_D_squared_minus_D_squared"]),
                    two_cov,
                    f"{label} theoretical difference 2*cov_xy",
                )
                self.assert_close_value(
                    float(k6["two_covariance_xy"]),
                    two_cov,
                    f"{label} two_covariance_xy",
                )
                self.assert_close_value(
                    float(k6["observed_D_squared_plus_2_cov_xy"]),
                    decomposition,
                    f"{label} observed D^2 + 2*cov_xy",
                )
                self.assert_close_value(
                    float(k6["identity_residual"]),
                    theoretical - decomposition,
                    f"{label} identity_residual",
                )
                self.assertTrue(
                    abs(float(k6["identity_residual"]))
                    <= TOL * max(1.0, abs(theoretical), abs(decomposition)),
                    f"{label} K6 identity residual within frozen tolerance",
                )
                self.assertTrue(k6["identity_residual_within_tolerance"], label)
                var_y_minus_x = var_x + var_y - 2.0 * cov_xy
                self.assert_close_value(
                    float(k6["var_y_minus_x"]),
                    var_y_minus_x,
                    f"{label} var(y-x)",
                )
                self.assert_close_value(
                    float(k6["variance_identity_residual"]),
                    d_squared - var_y_minus_x,
                    f"{label} variance_identity_residual",
                )
                self.assertTrue(k6["variance_identity_within_tolerance"], label)
                empirical = float(k6["empirical_mean_D_squared"])
                self.assert_close_value(
                    float(k6["empirical_mean_minus_theory"]),
                    empirical - theoretical,
                    f"{label} empirical mean minus theory",
                )
                self.assert_close_value(
                    float(k6["empirical_mean_minus_observed_plus_2cov"]),
                    empirical - decomposition,
                    f"{label} empirical mean minus decomposition",
                )
                rank = self.scorecard["control_a"][sample_name][cost_name][
                    "k6_rank_equivalence"
                ]
                self.assertEqual(rank["algebraic_defect_violation_count"], 0, label)
                self.assertEqual(rank["ordering_violation_count"], 0, label)
                self.assertEqual(rank["rank_equivalence_violation_count"], 0, label)
                if rank["fixed_variances_positive"]:
                    self.assertGreater(rank["checked_draw_count"], 0, label)
                    self.assertTrue(
                        float(rank["max_abs_algebraic_residual"]) <= 1e-9,
                        f"{label} algebraic residual",
                    )


if __name__ == "__main__":
    unittest.main()
