"""Control A draw regeneration, permutation invariants and null summaries.

The test regenerates the PCG64(3519) permutation array independently, checks
the canonical draw hash and shape metadata stored in the generated scorecard,
and recomputes the control A statistic summaries, p-values, median gaps,
linear quantiles, raw survival flags and K6 identity values.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib
import json
import math
import os
import subprocess
import tempfile
import unittest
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
DRAW_COUNT = 9999
SEED_A = 3519
TOL = 1e-12


def close(lhs: float, rhs: float, tol: float = TOL) -> bool:
    return abs(lhs - rhs) <= tol * max(1.0, abs(lhs), abs(rhs))


def center_rows(values: np.ndarray) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    return arr - np.mean(arr, axis=-1, keepdims=True)


def series_centered(values: np.ndarray) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    return arr - float(np.mean(arr))


def summarize(
    observed: float, draws: np.ndarray, include_p: bool
) -> dict[str, object]:
    arr = np.asarray(draws, dtype=float)
    qs = np.quantile(arr, np.asarray([0.025, 0.5, 0.975]), method="linear")
    result: dict[str, object] = {
        "observed": float(observed),
        "draw_count": int(arr.size),
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "mean": float(np.mean(arr)),
        "null_median": float(qs[1]),
        "median_gap": float(np.median(arr - observed)),
        "quantiles": {
            "2.5": float(qs[0]),
            "50": float(qs[1]),
            "97.5": float(qs[2]),
        },
        "gap_quantiles": {
            "2.5": float(qs[0] - observed),
            "50": float(qs[1] - observed),
            "97.5": float(qs[2] - observed),
        },
    }
    if include_p:
        obs = float(observed)
        count_le = int(
            np.sum(
                (arr < obs)
                | (
                    np.abs(arr - obs)
                    <= 1e-12 * np.maximum(1.0, np.maximum(np.abs(arr), abs(obs)))
                )
            )
        )
        result["count_le_observed"] = count_le
        result["close_fraction"] = float(count_le) / float(arr.size)
        result["p_value"] = float(1 + count_le) / float(arr.size + 1)
        result["p_value_formula"] = "(1 + #{D* <= D_observed}) / 10000"
    return result


def independent_e2(
    p_all: np.ndarray,
    v_all: np.ndarray,
    c_all: np.ndarray,
    idx: np.ndarray,
) -> dict[str, object]:
    p = p_all[idx]
    v = v_all[idx]
    c = c_all[idx]
    log_p = np.log(p)
    log_v = np.log(v)
    x = np.log(v / c)
    y = np.log(p / c)
    e = y - x
    cp = series_centered(p)
    clp = series_centered(log_p)
    cv = series_centered(v)
    clv = series_centered(log_v)
    cx = series_centered(x)
    cy = series_centered(y)
    ce = series_centered(e)

    def corr(a: np.ndarray, b: np.ndarray) -> float:
        sa = float(np.sum(a * a))
        sb = float(np.sum(b * b))
        return float(np.sum(a * b)) / math.sqrt(sa * sb)

    n = int(idx.size)
    s_x = float(np.sum(cx * cx))
    s_y = float(np.sum(cy * cy))
    s_e = float(np.sum(ce * ce))
    b_xy = float(np.sum(cx * cy))
    return {
        "p": p,
        "v": v,
        "c": c,
        "log_p": log_p,
        "log_v": log_v,
        "x": x,
        "y": y,
        "e": e,
        "n": n,
        "S_x": s_x,
        "S_y": s_y,
        "S_e": s_e,
        "B_xy": b_xy,
        "D": math.sqrt(s_e / n),
        "D_squared": s_e / n,
        "max_rel_dev": float(np.max(np.abs(p / v - 1.0))),
        "raw_level": corr(cp, cv),
        "raw_log": corr(clp, clv),
        "adjusted_level": corr(
            series_centered(p / c), series_centered(v / c)
        ),
        "adjusted_log": corr(cx, cy),
    }


def canonical_hash(array: np.ndarray) -> str:
    data = np.ascontiguousarray(array, dtype="<i8").tobytes(order="C")
    return hashlib.sha256(data).hexdigest()


def expected_float_digest(values: np.ndarray) -> dict[str, object]:
    arr = np.asarray(values, dtype=float)
    data = np.ascontiguousarray(arr, dtype="<f8").tobytes(order="C")
    return {
        "shape": [int(arr.size)],
        "dtype": "float64",
        "endianness": "little",
        "order": "C",
        "serialization": "little-endian C-order float64 tobytes()",
        "sha256": hashlib.sha256(data).hexdigest(),
    }


class ControlATests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tables = kl_tables.load_tables()
        cls.validation = kl_tables.load_validation_report()
        cls.codes = tuple(str(code) for code in cls.tables.codes)
        cls.p_all = np.asarray(cls.tables.P_euros, dtype=float)
        cls.h_all = np.asarray(cls.tables.h_hours, dtype=float)
        cls.h_embodied = np.asarray(cls.tables.H, dtype=float)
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
        cls.draws: dict[str, np.ndarray] = {}
        rng = np.random.Generator(np.random.PCG64(SEED_A))
        for sample_name in SAMPLES:
            n = int(cls.sample_indices[sample_name].size)
            arr = np.empty((DRAW_COUNT, n), dtype=np.int64)
            for draw_index in range(DRAW_COUNT):
                arr[draw_index] = np.asarray(
                    rng.permutation(n), dtype=np.int64
                )
            cls.draws[sample_name] = arr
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
        else:
            cls.scorecard = None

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

    def _check_metadata(self) -> None:
        assert self.scorecard is not None
        seeds = self.scorecard["provenance"]["seeds"]
        self.assertEqual(seeds["control_a"], SEED_A)
        rng_block = self.scorecard["provenance"]["rng"]
        self.assertEqual(rng_block["bit_generator"], "PCG64")
        self.assertIn("PCG64(3519)", rng_block["control_a_construction"])
        for sample_name in SAMPLES:
            arr = self.draws[sample_name]
            n = int(self.sample_indices[sample_name].size)
            self.assertEqual(arr.shape, (DRAW_COUNT, n))
            self.assertTrue(
                np.array_equal(
                    np.sort(arr, axis=1),
                    np.broadcast_to(np.arange(n, dtype=np.int64), (DRAW_COUNT, n)),
                ),
                f"independent draws are permutations for {sample_name}",
            )
            expected_sha = canonical_hash(arr)
            expected_label = f"control_a_permutation_indices_{sample_name}"
            meta_sources = [
                self.scorecard["provenance"]["draws"]["control_a"][sample_name],
            ]
            for cost_name in COSTS:
                meta_sources.append(
                    self.scorecard["control_a"][sample_name][cost_name][
                        "draw_metadata"
                    ]
                )
            for meta in meta_sources:
                self.assertEqual(meta["shape"], [DRAW_COUNT, n])
                self.assertEqual(meta["dtype"], "int64")
                self.assertEqual(meta["endianness"], "little")
                self.assertEqual(meta["order"], "C")
                self.assertEqual(meta["label"], expected_label)
                self.assertEqual(meta["draw_count"], DRAW_COUNT)
                self.assertEqual(
                    meta["serialization"],
                    "little-endian C-order int64 tobytes()",
                )
                self.assertEqual(
                    meta["sha256"],
                    expected_sha,
                    f"canonical draw SHA-256 mismatch for {sample_name}",
                )
            panel_meta = [
                self.scorecard["control_a"][sample_name][cost_name][
                    "draw_metadata"
                ]
                for cost_name in COSTS
            ]
            for cost_name in COSTS[1:]:
                self.assertEqual(panel_meta[0], panel_meta[1], sample_name)
                self.assertEqual(panel_meta[0], panel_meta[2], sample_name)
            for cost_name in COSTS:
                panel = self.scorecard["control_a"][sample_name][cost_name]
                self.assertEqual(panel["sample"], sample_name)
                self.assertEqual(panel["cost_convention"], cost_name)
                self.assertEqual(panel["seed"], SEED_A)
                self.assertEqual(panel["generator"], "PCG64")
                self.assertEqual(panel["draw_count"], DRAW_COUNT)

    def test_draw_metadata_and_permutation_invariants(self) -> None:
        self.assert_output_ready()
        self._check_metadata()
        assert self.scorecard is not None
        for sample_name in SAMPLES:
            idx = self.sample_indices[sample_name]
            draws = self.draws[sample_name]
            n = int(idx.size)
            self.assertTrue(np.array_equal(np.sort(draws, axis=1), np.broadcast_to(np.arange(n), (DRAW_COUNT, n))))
            for cost_name in COSTS:
                c = self.costs[cost_name][idx]
                v = self.v_all[idx]
                x = np.log(v / c)
                x_perm = x[draws]
                sorted_x = np.sort(x)
                self.assertTrue(
                    np.array_equal(
                        np.sort(x_perm, axis=1),
                        np.broadcast_to(sorted_x, (DRAW_COUNT, n)),
                    ),
                    f"draw multiset of x not preserved for {sample_name}/{cost_name}",
                )
                v_star = c[np.newaxis, :] * np.exp(x_perm)
                v_star_over_c = v_star / c[np.newaxis, :]
                observed_over_c = v / c
                self.assertTrue(
                    np.allclose(
                        np.sort(v_star_over_c, axis=1),
                        np.broadcast_to(np.sort(observed_over_c), (DRAW_COUNT, n)),
                        rtol=1e-12,
                        atol=1e-12,
                    ),
                    f"V*/C multiset not preserved for {sample_name}/{cost_name}",
                )
                self.assertTrue(
                    np.allclose(
                        v_star_over_c,
                        np.exp(x_perm),
                        rtol=1e-12,
                        atol=1e-12,
                    ),
                    f"V* cost scale relation fails for {sample_name}/{cost_name}",
                )

    def test_null_summaries_and_identity_match(self) -> None:
        self.assert_output_ready()
        self._check_metadata()
        assert self.scorecard is not None
        for sample_name in SAMPLES:
            idx = self.sample_indices[sample_name]
            draws = self.draws[sample_name]
            n = int(idx.size)
            for cost_name in COSTS:
                independent = independent_e2(
                    self.p_all,
                    self.v_all,
                    self.costs[cost_name],
                    idx,
                )
                p = independent["p"]
                c = independent["c"]
                x = independent["x"]
                y = independent["y"]
                log_p = independent["log_p"]
                x_perm = x[draws]
                y_centered = series_centered(y)
                log_p_centered = series_centered(log_p)
                p_centered = series_centered(p)
                p_over_c_centered = series_centered(p / c)
                v_star = c[np.newaxis, :] * np.exp(x_perm)
                log_v_star = np.log(v_star)
                x_centered = center_rows(x_perm)
                s_x_star = np.sum(x_centered * x_centered, axis=1)
                s_y = float(np.sum(y_centered * y_centered))
                b_xy_star = x_centered @ y_centered
                rho_adjusted_log = b_xy_star / np.sqrt(s_x_star * s_y)
                v_star_centered = center_rows(v_star)
                s_v_star = np.sum(v_star_centered * v_star_centered, axis=1)
                s_p = float(np.sum(p_centered * p_centered))
                b_pv = v_star_centered @ p_centered
                rho_raw_level = b_pv / np.sqrt(s_p * s_v_star)
                log_v_star_centered = center_rows(log_v_star)
                s_log_v_star = np.sum(
                    log_v_star_centered * log_v_star_centered, axis=1
                )
                s_log_p = float(np.sum(log_p_centered * log_p_centered))
                b_log_pv = log_v_star_centered @ log_p_centered
                rho_raw_log = b_log_pv / np.sqrt(s_log_p * s_log_v_star)
                vstar_over_c_centered = center_rows(v_star / c[np.newaxis, :])
                s_vstar_over_c = np.sum(
                    vstar_over_c_centered * vstar_over_c_centered, axis=1
                )
                s_p_over_c = float(
                    np.sum(p_over_c_centered * p_over_c_centered)
                )
                b_adjusted_level = vstar_over_c_centered @ p_over_c_centered
                rho_adjusted_level = b_adjusted_level / np.sqrt(
                    s_p_over_c * s_vstar_over_c
                )
                e_star = y[np.newaxis, :] - x_perm
                e_centered = center_rows(e_star)
                s_e_star = np.sum(e_centered * e_centered, axis=1)
                d_squared_star = s_e_star / float(n)
                d_star = np.sqrt(d_squared_star)
                max_rel_dev_star = np.max(
                    np.abs(p[np.newaxis, :] / v_star - 1.0), axis=1
                )
                b_ye_star = e_centered @ y_centered
                expected_stats = {
                    "raw_level_correlation": (
                        independent["raw_level"],
                        rho_raw_level,
                        False,
                    ),
                    "raw_log_correlation": (
                        independent["raw_log"],
                        rho_raw_log,
                        False,
                    ),
                    "adjusted_level_correlation": (
                        independent["adjusted_level"],
                        rho_adjusted_level,
                        False,
                    ),
                    "adjusted_log_correlation": (
                        independent["adjusted_log"],
                        rho_adjusted_log,
                        False,
                    ),
                    "D": (independent["D"], d_star, True),
                    "D_squared": (
                        independent["D_squared"],
                        d_squared_star,
                        False,
                    ),
                    "max_relative_deviation": (
                        independent["max_rel_dev"],
                        max_rel_dev_star,
                        False,
                    ),
                    "S_x_star": (
                        independent["S_x"],
                        s_x_star,
                        False,
                    ),
                    "S_y": (
                        independent["S_y"],
                        np.full(DRAW_COUNT, independent["S_y"]),
                        False,
                    ),
                    "S_e_star": (
                        independent["S_e"],
                        s_e_star,
                        False,
                    ),
                    "B_xy_star": (
                        independent["B_xy"],
                        b_xy_star,
                        False,
                    ),
                    "B_ye_star": (
                        float(
                            np.sum(
                                series_centered(independent["e"])
                                * series_centered(independent["y"])
                            )
                        ),
                        b_ye_star,
                        False,
                    ),
                }
                panel = self.scorecard["control_a"][sample_name][cost_name]
                self.assertEqual(set(panel["statistics"]), set(expected_stats))
                label = f"{sample_name}/{cost_name}"
                self.assertIn(
                    "null_score_digests",
                    panel,
                    f"{label} compact null_score_digests missing",
                )
                expected_digests = {
                    "D_star": d_star,
                    "raw_level_correlation": rho_raw_level,
                    "raw_log_correlation": rho_raw_log,
                    "adjusted_level_correlation": rho_adjusted_level,
                    "adjusted_log_correlation": rho_adjusted_log,
                }
                stored_digests = panel["null_score_digests"]
                self.assertEqual(
                    set(stored_digests), set(expected_digests), label
                )
                for digest_key, digest_array in expected_digests.items():
                    expected_digest = expected_float_digest(digest_array)
                    stored_digest = stored_digests[digest_key]
                    self.assertEqual(
                        set(stored_digest),
                        set(expected_digest),
                        f"{label} null_score_digests {digest_key} keys",
                    )
                    for field in (
                        "shape",
                        "dtype",
                        "endianness",
                        "order",
                        "serialization",
                    ):
                        self.assertEqual(
                            stored_digest[field],
                            expected_digest[field],
                            f"{label} null_score_digests {digest_key} {field}",
                        )
                    self.assertEqual(
                        stored_digest["sha256"],
                        expected_digest["sha256"],
                        f"{label} null_score_digests {digest_key} sha256",
                    )
                for name, (observed, values, include_p) in expected_stats.items():
                    stored = panel["statistics"][name]
                    expected = summarize(observed, values, include_p)
                    self._compare_summary(stored, expected, f"{label} {name}")
                    if not include_p:
                        self.assertNotIn("p_value", stored, f"{label} {name}")
                        self.assertNotIn(
                            "count_le_observed", stored, f"{label} {name}"
                        )
                self._compare_summary(
                    panel["primary_D_test"],
                    summarize(independent["D"], d_star, True),
                    f"{label} primary_D_test",
                )
                self.assertEqual(
                    panel["primary_D_test"]["p_value"],
                    panel["statistics"]["D"]["p_value"],
                    f"{label} single D test p-value",
                )
                self.assertNotIn(
                    "p_value",
                    panel["statistics"]["adjusted_log_correlation"],
                    f"{label} adjusted log correlation is not double-counted",
                )
                for item in panel["statistics"].values():
                    self.assertIsInstance(item, dict, label)
                raw = panel["raw_survival"]
                self.assertEqual(raw["threshold_M_raw"], 0.5, label)
                for key, observed, draws_values, stored_key in (
                    (
                        "raw_level",
                        independent["raw_level"],
                        rho_raw_level,
                        "survives_A_raw_level",
                    ),
                    (
                        "raw_log",
                        independent["raw_log"],
                        rho_raw_log,
                        "survives_A_raw_log",
                    ),
                ):
                    summary = summarize(observed, draws_values, False)
                    q25 = summary["quantiles"]["2.5"]
                    q975 = summary["quantiles"]["97.5"]
                    null_substantial = summary["null_median"] >= 0.5
                    within = q25 <= observed <= q975
                    survives = bool(null_substantial and within)
                    block = raw[key]
                    self.assert_close_value(
                        float(block["observed"]), observed, f"{label} {key} observed"
                    )
                    self.assert_close_value(
                        float(block["null_median"]),
                        float(summary["null_median"]),
                        f"{label} {key} null_median",
                    )
                    for qkey in ("2.5", "50", "97.5"):
                        self.assert_close_value(
                            float(block["null_quantiles"][qkey]),
                            float(summary["quantiles"][qkey]),
                            f"{label} {key} null q {qkey}",
                        )
                    self.assertEqual(block["magnitude_threshold_M_raw"], 0.5, label)
                    self.assertEqual(block["null_substantial"], null_substantial, label)
                    self.assertEqual(block["observed_within_null_bulk"], within, label)
                    self.assertEqual(block[stored_key], survives, label)
                expected_raw_survives = bool(
                    raw["raw_level"]["survives_A_raw_level"]
                    and raw["raw_log"]["survives_A_raw_log"]
                )
                self.assertEqual(raw["raw_survives_A"], expected_raw_survives, label)
                self.assertTrue(
                    raw["raw_survives_A"]
                    == (
                        raw["raw_level"]["null_substantial"]
                        and raw["raw_level"]["observed_within_null_bulk"]
                        and raw["raw_log"]["null_substantial"]
                        and raw["raw_log"]["observed_within_null_bulk"]
                    ),
                    label,
                )
                k6 = panel["k6_expectation_identity"]
                var_x = independent["S_x"] / n
                var_y = independent["S_y"] / n
                cov_xy = independent["B_xy"] / n
                self.assert_close_value(float(k6["variance_x"]), var_x, f"{label} k6 var_x")
                self.assert_close_value(float(k6["variance_y"]), var_y, f"{label} k6 var_y")
                self.assert_close_value(float(k6["covariance_xy"]), cov_xy, f"{label} k6 cov")
                self.assert_close_value(
                    float(k6["theoretical_E_D_squared"]),
                    var_x + var_y,
                    f"{label} K6 expectation",
                )
                self.assert_close_value(
                    float(k6["two_covariance_xy"]),
                    2.0 * cov_xy,
                    f"{label} K6 two covariance",
                )
                self.assert_close_value(
                    float(k6["theoretical_E_D_squared_minus_D_squared"]),
                    2.0 * cov_xy,
                    f"{label} K6 expectation minus D^2",
                )
                self.assert_close_value(
                    float(k6["empirical_mean_D_squared"]),
                    float(np.mean(d_squared_star)),
                    f"{label} empirical mean D^2",
                )
                self.assertTrue(k6["identity_residual_within_tolerance"], label)
                self.assertTrue(k6["variance_identity_within_tolerance"], label)
                applicable = (s_e_star < s_x_star) & (s_y > 0.0)
                rhs = np.full(DRAW_COUNT, np.nan, dtype=float)
                rhs[applicable] = np.sqrt(
                    1.0 - s_e_star[applicable] / s_x_star[applicable]
                )
                positive_rhs = applicable & (np.nan_to_num(rhs, nan=-1.0) > 0.0)
                holds = np.zeros(DRAW_COUNT, dtype=bool)
                holds[applicable] = rho_adjusted_log[applicable] >= rhs[applicable]
                b_ye_zero = np.abs(b_ye_star) <= TOL * np.maximum(
                    1.0, np.abs(b_ye_star)
                )
                equality_draws = applicable & b_ye_zero
                equality_close = np.zeros(DRAW_COUNT, dtype=bool)
                equality_close[applicable] = np.abs(
                    rho_adjusted_log[applicable] - rhs[applicable]
                ) <= TOL * np.maximum(
                    1.0,
                    np.maximum(
                        np.abs(rho_adjusted_log[applicable]),
                        np.abs(rhs[applicable]),
                    ),
                )
                both_vary = (s_x_star > 0.0) & (s_y > 0.0)
                zero_requires_vec = both_vary & (
                    np.abs(s_e_star - (s_x_star + s_y))
                    <= TOL
                    * np.maximum(1.0, np.maximum(np.abs(s_e_star), np.abs(s_x_star + s_y)))
                )
                first_lhs = 2.0 * b_xy_star
                first_rhs = s_x_star + s_y - s_e_star
                first_residual = first_lhs - first_rhs
                first_within = np.abs(first_residual) <= TOL * np.maximum(
                    1.0, np.maximum(np.abs(first_lhs), np.abs(first_rhs))
                )
                second_lhs = b_xy_star * b_xy_star - s_y * (s_x_star - s_e_star)
                second_rhs = (s_y - b_xy_star) ** 2
                second_residual = second_lhs - second_rhs
                second_within = np.abs(second_residual) <= TOL * np.maximum(
                    1.0, np.maximum(np.abs(second_lhs), np.abs(second_rhs))
                )
                k2_summary = panel["k2_draw_summary"]
                expected_counts = {
                    "draw_count": DRAW_COUNT,
                    "applicable_count": int(np.sum(applicable)),
                    "not_applicable_count": int(DRAW_COUNT - np.sum(applicable)),
                    "condition_S_e_lt_S_x_count": int(np.sum(s_e_star < s_x_star)),
                    "condition_S_y_gt_0_count": DRAW_COUNT if s_y > 0 else 0,
                    "positive_rhs_count": int(np.sum(positive_rhs)),
                    "holds_count": int(np.sum(holds)),
                    "holds_violation_count": int(np.sum(applicable & ~holds)),
                    "equality_B_ye_zero_count": int(np.sum(equality_draws)),
                    "equality_bound_consistency_violation_count": int(
                        np.sum(equality_draws & ~equality_close)
                    ),
                    "zero_condition_checked_count": int(np.sum(both_vary)),
                    "zero_requires_count": int(np.sum(zero_requires_vec)),
                    "polynomial_identity_1_within_tolerance_count": int(
                        np.sum(first_within)
                    ),
                    "polynomial_identity_1_violation_count": int(
                        np.sum(~first_within)
                    ),
                    "polynomial_identity_2_within_tolerance_count": int(
                        np.sum(second_within)
                    ),
                    "polynomial_identity_2_violation_count": int(
                        np.sum(~second_within)
                    ),
                }
                for key, value in expected_counts.items():
                    self.assertEqual(
                        int(k2_summary[key]), value, f"{label} k2 {key}"
                    )
                self.assert_close_value(
                    float(k2_summary["max_abs_polynomial_residual_1"]),
                    float(np.max(np.abs(first_residual))),
                    f"{label} k2 max residual 1",
                )
                self.assert_close_value(
                    float(k2_summary["max_abs_polynomial_residual_2"]),
                    float(np.max(np.abs(second_residual))),
                    f"{label} k2 max residual 2",
                )
                rank = panel["k6_rank_equivalence"]
                if var_x > 0.0 and var_y > 0.0:
                    checked = (s_x_star * s_y > 0.0) & (var_x > 0.0) & (var_y > 0.0)
                    expected_rho = (
                        var_x + var_y - d_squared_star[checked]
                    ) / (2.0 * math.sqrt(var_x * var_y))
                    residual = rho_adjusted_log[checked] - expected_rho
                    algebraic_tol = TOL * np.maximum(
                        1.0,
                        np.maximum(np.abs(rho_adjusted_log[checked]), np.abs(expected_rho)),
                    )
                    algebraic_violations = int(
                        np.sum(np.abs(residual) > algebraic_tol)
                    )
                    order = np.argsort(d_squared_star[checked], kind="stable")
                    d2_sorted = d_squared_star[checked][order]
                    rho_sorted = rho_adjusted_log[checked][order]
                    ordering_violations = 0
                    if d2_sorted.size > 1:
                        tol_pairs = TOL * np.maximum(
                            1.0,
                            np.maximum(np.abs(rho_sorted[:-1]), np.abs(rho_sorted[1:])),
                        )
                        equal_d2 = d2_sorted[:-1] == d2_sorted[1:]
                        strict = ~equal_d2
                        ordering_violations = int(
                            np.sum(
                                (strict & (rho_sorted[:-1] < rho_sorted[1:] - tol_pairs))
                                | (
                                    equal_d2
                                    & (
                                        np.abs(rho_sorted[:-1] - rho_sorted[1:])
                                        > tol_pairs
                                    )
                                )
                            )
                        )
                    self.assertTrue(rank["fixed_variances_positive"], label)
                    self.assertEqual(
                        rank["checked_draw_count"], int(np.sum(checked)), label
                    )
                    self.assertEqual(
                        rank["excluded_draw_count"],
                        int(DRAW_COUNT - np.sum(checked)),
                        label,
                    )
                    self.assertEqual(
                        rank["algebraic_defect_violation_count"],
                        algebraic_violations,
                        label,
                    )
                    self.assertEqual(
                        rank["ordering_violation_count"],
                        ordering_violations,
                        label,
                    )
                    self.assertEqual(
                        rank["rank_equivalence_violation_count"],
                        algebraic_violations + ordering_violations,
                        label,
                    )
                    self.assert_close_value(
                        float(rank["max_abs_algebraic_residual"]),
                        float(np.max(np.abs(residual))),
                        f"{label} max algebraic residual",
                    )

    def _compare_summary(
        self,
        stored: dict[str, object],
        expected: dict[str, object],
        label: str,
    ) -> None:
        for field in (
            "observed",
            "draw_count",
            "min",
            "max",
            "mean",
            "null_median",
            "median_gap",
        ):
            if field == "draw_count":
                self.assertEqual(int(stored[field]), int(expected[field]), f"{label} {field}")
            else:
                self.assert_close_value(
                    float(stored[field]), float(expected[field]), f"{label} {field}"
                )
        for group in ("quantiles", "gap_quantiles"):
            for qkey in ("2.5", "50", "97.5"):
                self.assert_close_value(
                    float(stored[group][qkey]),
                    float(expected[group][qkey]),
                    f"{label} {group} {qkey}",
                )
        if "p_value" in expected:
            self.assertEqual(
                int(stored["count_le_observed"]),
                int(expected["count_le_observed"]),
                f"{label} count_le_observed",
            )
            self.assert_close_value(
                float(stored["close_fraction"]),
                float(expected["close_fraction"]),
                f"{label} close_fraction",
            )
            self.assert_close_value(
                float(stored["p_value"]),
                float(expected["p_value"]),
                f"{label} p_value",
            )
            self.assertEqual(
                stored["p_value_formula"],
                "(1 + #{D* <= D_observed}) / 10000",
                f"{label} p_value_formula",
            )


if __name__ == "__main__":
    unittest.main()
