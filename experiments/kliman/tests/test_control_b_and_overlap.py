"""Control B stratified/unrestricted propagation and overlap diagnostics.

The test independently regenerates the PCG64(3520) supplier permutations,
checks their canonical hashes and stratum invariants, propagates the full
74x74 matrices on the same draw arrays, and recomputes the row-stochastic
network overlap diagnostics for every published row set.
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
FAMILIES = ("within_stratum_primary", "unrestricted_74")
MATRIX_NAMES = ("G", "I", "I_plus_A_T")
ROW_SETS = ("all_74", "primary_21", "all_eligible_74")
DRAW_COUNT = 9999
SEED_B = 3520
TOL = 1e-12


def close(lhs: float, rhs: float, tol: float = TOL) -> bool:
    return abs(lhs - rhs) <= tol * max(1.0, abs(lhs), abs(rhs))


def sd_vector(values: np.ndarray) -> float:
    arr = np.asarray(values, dtype=float)
    centered = arr - float(np.mean(arr))
    return math.sqrt(float(np.sum(centered * centered)) / float(arr.size))


def sd_log_rows(log_matrix: np.ndarray, idx: np.ndarray) -> np.ndarray:
    sub = log_matrix[:, np.asarray(idx, dtype=int)]
    centered = sub - np.mean(sub, axis=1, keepdims=True)
    return np.sqrt(np.sum(centered * centered, axis=1) / float(np.asarray(idx).size))


def h_single(ratio_vector: np.ndarray, idx: np.ndarray) -> float:
    sub = ratio_vector[np.asarray(idx, dtype=int)]
    return float(math.log(float(np.max(sub)) / float(np.min(sub))))


def h_batch(ratio_matrix: np.ndarray, idx: np.ndarray) -> np.ndarray:
    sub = ratio_matrix[:, np.asarray(idx, dtype=int)]
    return np.log(np.max(sub, axis=1) / np.min(sub, axis=1))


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


def generate_b_draws(strata: np.ndarray) -> dict[str, np.ndarray]:
    rng = np.random.Generator(np.random.PCG64(SEED_B))
    n_suppliers = int(strata.size)
    groups = [
        np.asarray(np.flatnonzero(strata == stratum_id), dtype=np.int64)
        for stratum_id in sorted(int(value) for value in np.unique(strata))
    ]
    within = np.empty((DRAW_COUNT, n_suppliers), dtype=np.int64)
    for draw_index in range(DRAW_COUNT):
        sigma = np.arange(n_suppliers, dtype=np.int64)
        for group in groups:
            perm = np.asarray(rng.permutation(group.size), dtype=np.int64)
            sigma[group] = group[perm]
        within[draw_index] = sigma
    unrestricted = np.empty((DRAW_COUNT, n_suppliers), dtype=np.int64)
    for draw_index in range(DRAW_COUNT):
        unrestricted[draw_index] = np.asarray(
            rng.permutation(n_suppliers), dtype=np.int64
        )
    return {
        "within_stratum_primary": within,
        "unrestricted_74": unrestricted,
    }


def overlap_for_rows(w: np.ndarray, rows: np.ndarray) -> tuple[np.ndarray, list[tuple[int, int]]]:
    values: list[float] = []
    pairs: list[tuple[int, int]] = []
    rows = np.asarray(rows, dtype=int)
    for a_pos in range(rows.size):
        i = int(rows[a_pos])
        for b_pos in range(a_pos + 1, rows.size):
            k = int(rows[b_pos])
            values.append(float(np.sum(np.minimum(w[i], w[k]))))
            pairs.append((i, k))
    return np.asarray(values, dtype=float), pairs


class ControlBOverlapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tables = kl_tables.load_tables()
        cls.validation = kl_tables.load_validation_report()
        cls.codes = tuple(str(code) for code in cls.tables.codes)
        cls.p_all = np.asarray(cls.tables.P_euros, dtype=float)
        cls.h_all = np.asarray(cls.tables.h_hours, dtype=float)
        cls.ell = cls.h_all / cls.p_all
        cls.a_matrix = np.asarray(cls.tables.A, dtype=float)
        cls.g_matrix = np.asarray(cls.tables.G, dtype=float)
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
        cls.strata = np.asarray(
            [
                next(
                    item["stratum"]
                    for item in cls.validation["strata"]["assignments"]
                    if item["cpa"] == code
                )
                for code in cls.codes
            ],
            dtype=int,
        )
        n = len(cls.codes)
        identity = np.eye(n, dtype=float)
        cls.matrices = {
            "G": cls.g_matrix,
            "I": identity,
            "I_plus_A_T": identity + cls.a_matrix.T,
        }
        cls.draws = generate_b_draws(cls.strata)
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

    def _assert_float_digest(
        self,
        stored: dict[str, object],
        expected: dict[str, object],
        label: str,
    ) -> None:
        self.assertEqual(set(stored), set(expected), f"{label} digest keys")
        for field in (
            "shape",
            "dtype",
            "endianness",
            "order",
            "serialization",
        ):
            self.assertEqual(
                stored[field], expected[field], f"{label} {field}"
            )
        self.assertEqual(
            stored["sha256"], expected["sha256"], f"{label} sha256"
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
                self.assertEqual(
                    int(stored[field]), int(expected[field]), f"{label} {field}"
                )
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
        else:
            self.assertNotIn("p_value", stored, label)

    def test_control_b_draws_strata_and_propagation(self) -> None:
        self.assert_output_ready()
        assert self.scorecard is not None
        self.assertEqual(self.scorecard["provenance"]["seeds"]["control_b"], SEED_B)
        rng_block = self.scorecard["provenance"]["rng"]
        self.assertEqual(rng_block["bit_generator"], "PCG64")
        self.assertIn("PCG64(3520)", rng_block["control_b_construction"])
        control_b = self.scorecard["control_b"]
        self.assertEqual(control_b["seed"], SEED_B)
        self.assertEqual(control_b["generator"], "PCG64")
        self.assertEqual(control_b["draw_count"], DRAW_COUNT)
        self.assertEqual(control_b["draw_families"], list(FAMILIES))
        self.assertEqual(
            set(control_b["matrices"]),
            set(MATRIX_NAMES),
        )
        self.assertEqual(set(control_b["draw_metadata"]), set(FAMILIES))
        self.assertEqual(
            set(self.scorecard["provenance"]["draws"]["control_b"]),
            set(FAMILIES),
        )
        for family in FAMILIES:
            arr = self.draws[family]
            self.assertEqual(arr.shape, (DRAW_COUNT, 74))
            expected_sha = canonical_hash(arr)
            expected_label = f"control_b_supplier_permutation_indices_{family}"
            for meta in (
                control_b["draw_metadata"][family],
                self.scorecard["provenance"]["draws"]["control_b"][family],
            ):
                self.assertEqual(meta["shape"], [DRAW_COUNT, 74])
                self.assertEqual(meta["dtype"], "int64")
                self.assertEqual(meta["endianness"], "little")
                self.assertEqual(meta["order"], "C")
                self.assertEqual(meta["draw_count"], DRAW_COUNT)
                self.assertEqual(meta["label"], expected_label)
                self.assertEqual(
                    meta["serialization"],
                    "little-endian C-order int64 tobytes()",
                )
                self.assertEqual(
                    meta["sha256"],
                    expected_sha,
                    f"canonical SHA-256 mismatch for {family}",
                )
        within = self.draws["within_stratum_primary"]
        unrestricted = self.draws["unrestricted_74"]
        strata = self.strata
        self.assertTrue(
            np.array_equal(
                np.sort(within, axis=1),
                np.broadcast_to(np.arange(74, dtype=np.int64), (DRAW_COUNT, 74)),
            ),
            "within-stratum draws must be permutations of supplier indices",
        )
        self.assertTrue(
            np.all(strata[within] == np.broadcast_to(strata, (DRAW_COUNT, 74))),
            "within-stratum draws must have zero cross-stratum moves",
        )
        groups = [
            np.flatnonzero(strata == stratum_id)
            for stratum_id in sorted(int(v) for v in np.unique(strata))
        ]
        for group in groups:
            group_sorted = np.sort(group)
            self.assertTrue(
                np.array_equal(
                    np.sort(within[:, group], axis=1),
                    np.broadcast_to(group_sorted, (DRAW_COUNT, group.size)),
                ),
                "within-stratum group must preserve supplier indices",
            )
            ell_values = self.ell[within[:, group]]
            observed_group_values = self.ell[group]
            self.assertTrue(
                np.array_equal(
                    np.sort(ell_values, axis=1),
                    np.broadcast_to(
                        np.sort(observed_group_values),
                        (DRAW_COUNT, group.size),
                    ),
                ),
                "within-stratum draw must preserve each stratum multiset of ell",
            )
        self.assertTrue(
            np.array_equal(
                np.sort(unrestricted, axis=1),
                np.broadcast_to(np.arange(74, dtype=np.int64), (DRAW_COUNT, 74)),
            ),
            "unrestricted draws must be permutations of supplier indices",
        )
        sorted_ell = np.sort(self.ell)
        self.assertTrue(
            np.array_equal(
                np.sort(self.ell[unrestricted], axis=1),
                np.broadcast_to(sorted_ell, (DRAW_COUNT, 74)),
            ),
            "unrestricted draws must preserve the global multiset of ell",
        )
        cross = strata[unrestricted] != strata[np.newaxis, :]
        self.assertGreater(int(np.sum(cross)), 0, "unrestricted draws must exercise cross-stratum moves")
        self.assertTrue(
            np.any(cross),
            "unrestricted draws must allow cross-stratum moves",
        )
        for family in FAMILIES:
            draw_array = self.draws[family]
            b = self.ell[draw_array]
            for draw_index in (0, 1, 47, DRAW_COUNT - 1):
                expected_row = np.asarray(
                    [self.ell[int(draw_array[draw_index, j])] for j in range(74)]
                )
                self.assertTrue(np.array_equal(b[draw_index], expected_row))
        direct_obs = sd_vector(np.log(self.ell))
        observed_direct = control_b["direct_dispersion_observed"]
        self.assertEqual(
            observed_direct["definition"],
            "sd(log ell) over all 74 supplier positions",
        )
        self.assert_close_value(
            float(observed_direct["value"]),
            direct_obs,
            "direct dispersion observed",
        )
        log_ell = np.log(self.ell)
        centered_log_ell = log_ell - float(np.mean(log_ell))
        self.assert_close_value(
            float(observed_direct["series"]["centered_sum_of_squares"]),
            float(np.sum(centered_log_ell * centered_log_ell)),
            "direct dispersion series centered sum",
        )
        m_ones = {
            name: matrix @ np.ones(74, dtype=float)
            for name, matrix in self.matrices.items()
        }
        observed_u = {
            name: matrix @ self.ell for name, matrix in self.matrices.items()
        }
        observed_ratio = {
            name: observed_u[name] / m_ones[name] for name in MATRIX_NAMES
        }
        observed_log_u = {
            name: np.log(observed_u[name]) for name in MATRIX_NAMES
        }
        for family in FAMILIES:
            draw_array = self.draws[family]
            b = self.ell[draw_array]
            log_b = np.log(b)
            log_b_centered = log_b - np.mean(log_b, axis=1, keepdims=True)
            direct_draw = np.sqrt(
                np.sum(log_b_centered * log_b_centered, axis=1) / 74.0
            )
            self.assertTrue(np.all(np.isfinite(direct_draw)))
            self.assertEqual(int(direct_draw.size), DRAW_COUNT)
            direct_summary = summarize(direct_obs, direct_draw, False)
            expected_direct_digest = expected_float_digest(direct_draw)
            log_mb: dict[str, np.ndarray] = {}
            ratio_mb: dict[str, np.ndarray] = {}
            for matrix_name in MATRIX_NAMES:
                matrix = self.matrices[matrix_name]
                mb = b @ matrix.T
                self.assertTrue(np.all(np.isfinite(mb)))
                self.assertTrue(np.all(mb > 0.0))
                log_mb[matrix_name] = np.log(mb)
                ratio_mb[matrix_name] = mb / m_ones[matrix_name][np.newaxis, :]
            for sample_name in SAMPLES:
                idx = self.sample_indices[sample_name]
                n_scored = int(idx.size)
                family_block = control_b["samples"][sample_name][family]
                self.assertIn(
                    "direct_dispersion",
                    family_block,
                    f"{sample_name}/{family} compact family direct_dispersion missing",
                )
                self.assertIn(
                    "null_digest",
                    family_block["direct_dispersion"],
                    f"{sample_name}/{family} compact family direct dispersion null_digest missing",
                )
                self._assert_float_digest(
                    family_block["direct_dispersion"]["null_digest"],
                    expected_direct_digest,
                    f"{sample_name}/{family} family direct_dispersion null_digest",
                )
                obs_d: dict[str, float] = {}
                draw_d: dict[str, np.ndarray] = {}
                obs_h: dict[str, float] = {}
                draw_h: dict[str, np.ndarray] = {}
                for matrix_name in MATRIX_NAMES:
                    obs_d[matrix_name] = sd_vector(observed_log_u[matrix_name][idx])
                    draw_d[matrix_name] = sd_log_rows(log_mb[matrix_name], idx)
                    self.assertTrue(np.all(np.isfinite(draw_d[matrix_name])))
                    obs_h[matrix_name] = h_single(observed_ratio[matrix_name], idx)
                    draw_h[matrix_name] = h_batch(ratio_mb[matrix_name], idx)
                    self.assertTrue(np.all(np.isfinite(draw_h[matrix_name])))
                for matrix_name in MATRIX_NAMES:
                    block = control_b["samples"][sample_name][family][matrix_name]
                    label = f"{sample_name}/{family}/{matrix_name}"
                    self.assertEqual(block["sample"], sample_name, label)
                    self.assertEqual(block["draw_family"], family, label)
                    self.assertEqual(block["matrix"], matrix_name, label)
                    self.assertEqual(block["n_scored"], n_scored, label)
                    if sample_name == "primary_21":
                        self.assertEqual(
                            block["membership_codes"],
                            [self.codes[int(i)] for i in idx],
                            label,
                        )
                    if sample_name == "all_eligible_74" and matrix_name == "I":
                        identity_d = block["D"]
                        self.assertEqual(
                            identity_d["count_le_observed"],
                            9999,
                            f"{label} identity count_le_observed",
                        )
                        self.assert_close_value(
                            float(identity_d["p_value"]),
                            1.0,
                            f"{label} identity p_value",
                        )
                        self.assert_close_value(
                            float(identity_d["close_fraction"]),
                            1.0,
                            f"{label} identity close_fraction",
                        )
                        self.assert_close_value(
                            float(identity_d["observed"]),
                            direct_obs,
                            f"{label} identity observed equals direct dispersion",
                        )
                        self.assert_close_value(
                            float(identity_d["median_gap"]),
                            0.0,
                            f"{label} identity median_gap",
                        )
                    expected_d = summarize(obs_d[matrix_name], draw_d[matrix_name], True)
                    self._compare_summary(block["D"], expected_d, f"{label} D")
                    self.assertNotIn("p_value", block["H"], f"{label} H")
                    expected_h = summarize(obs_h[matrix_name], draw_h[matrix_name], False)
                    self._compare_summary(
                        {k: v for k, v in block["H"].items() if k != "definition"},
                        expected_h,
                        f"{label} H",
                    )
                    self.assertIn("definition", block["H"], label)
                    expected_direct_check = summarize(direct_obs, direct_draw, False)
                    self._compare_summary(
                        block["direct_dispersion"],
                        expected_direct_check,
                        f"{label} direct_dispersion",
                    )
                    self.assertNotIn("p_value", block["direct_dispersion"], label)
                    self.assertIn(
                        "null_digests",
                        block,
                        f"{label} compact null_digests missing",
                    )
                    stored_null_digests = block["null_digests"]
                    self.assertEqual(
                        set(stored_null_digests),
                        {"D", "H", "dispersion_change_from_I"},
                        f"{label} null_digests keys",
                    )
                    change_obs = obs_d[matrix_name] - obs_d["I"]
                    change_draw = draw_d[matrix_name] - draw_d["I"]
                    self._assert_float_digest(
                        stored_null_digests["D"],
                        expected_float_digest(draw_d[matrix_name]),
                        f"{label} null_digests D",
                    )
                    self._assert_float_digest(
                        stored_null_digests["H"],
                        expected_float_digest(draw_h[matrix_name]),
                        f"{label} null_digests H",
                    )
                    self._assert_float_digest(
                        stored_null_digests["dispersion_change_from_I"],
                        expected_float_digest(change_draw),
                        f"{label} null_digests dispersion_change_from_I",
                    )
                    expected_change = summarize(change_obs, change_draw, False)
                    self._compare_summary(
                        {k: v for k, v in block["dispersion_change_from_I"].items() if k != "definition"},
                        expected_change,
                        f"{label} dispersion_change_from_I",
                    )
                    self.assertIn("definition", block["dispersion_change_from_I"], label)
                    self.assertNotIn("p_value", block["dispersion_change_from_I"], label)
                    self.assertEqual(
                        int(block["D"]["draw_count"]), DRAW_COUNT, label
                    )
                    self.assertEqual(
                        int(block["H"]["draw_count"]), DRAW_COUNT, label
                    )
                    self.assertEqual(
                        int(block["direct_dispersion"]["draw_count"]),
                        DRAW_COUNT,
                        label,
                    )
                    self.assertEqual(
                        int(block["dispersion_change_from_I"]["draw_count"]),
                        DRAW_COUNT,
                        label,
                    )
        for sample_name in SAMPLES:
            self.assertIn("classification", control_b["samples"][sample_name])
            classification = control_b["samples"][sample_name]["classification"]
            primary_g = control_b["samples"][sample_name][
                "within_stratum_primary"
            ]["G"]["D"]
            unrestricted_g = control_b["samples"][sample_name][
                "unrestricted_74"
            ]["G"]["D"]
            self.assert_close_value(
                float(classification["p_B"]),
                float(primary_g["p_value"]),
                f"{sample_name} p_B binding",
            )
            self.assert_close_value(
                float(classification["D_obs_G"]),
                float(primary_g["observed"]),
                f"{sample_name} D_obs_G binding",
            )
            self.assert_close_value(
                float(classification["unrestricted_D_median"]),
                float(unrestricted_g["null_median"]),
                f"{sample_name} unrestricted median binding",
            )
            self.assertEqual(
                classification["unrestricted_same_direction"],
                bool(
                    float(primary_g["observed"]) < float(unrestricted_g["null_median"])
                ),
                f"{sample_name} direction binding",
            )
            self.assertEqual(
                classification["trigger"],
                bool(
                    float(primary_g["p_value"]) <= 0.05
                    and classification["unrestricted_same_direction"]
                ),
                f"{sample_name} trigger binding",
            )

    def test_network_overlap_diagnostics_and_tau(self) -> None:
        self.assert_output_ready()
        assert self.scorecard is not None
        overlap = self.scorecard["network_overlap"]
        self.assertEqual(overlap["supplier_column_count"], 74)
        self.assertEqual(set(overlap["matrices"]), set(MATRIX_NAMES))
        n = len(self.codes)
        row_sets = {
            "all_74": np.arange(n, dtype=int),
            "primary_21": self.sample_indices["primary_21"],
            "all_eligible_74": np.arange(n, dtype=int),
        }
        edges = np.linspace(0.0, 1.0, 11)
        for matrix_name in MATRIX_NAMES:
            matrix = self.matrices[matrix_name]
            row_sums = matrix @ np.ones(n, dtype=float)
            self.assertTrue(np.all(row_sums > 0.0))
            w = matrix / row_sums[:, np.newaxis]
            self.assertTrue(
                np.allclose(np.sum(w, axis=1), 1.0, rtol=0.0, atol=1e-14)
            )
            stored_matrix = overlap["matrices"][matrix_name]
            self.assertEqual(stored_matrix["shape"], [n, n])
            self.assert_close_value(
                float(stored_matrix["row_stochastic_max_abs_row_sum_error"]),
                float(np.max(np.abs(np.sum(w, axis=1) - 1.0))),
                f"{matrix_name} row-stochastic error",
            )
            self.assertLessEqual(
                float(stored_matrix["row_stochastic_max_abs_row_sum_error"]),
                1e-12,
                f"{matrix_name} row-stochastic rows",
            )
            for row_set_name in ROW_SETS:
                rows = np.asarray(row_sets[row_set_name], dtype=int)
                values, pairs = overlap_for_rows(w, rows)
                sorted_values = np.sort(values)
                min_value = float(np.min(values))
                best_pair = min(
                    (
                        pair
                        for pair, value in zip(pairs, values)
                        if value == min_value
                    ),
                    key=lambda pair: (pair[0], pair[1]),
                )
                best_overlap = float(values[pairs.index(best_pair)])
                counts, _ = np.histogram(values, bins=edges)
                qs = np.quantile(
                    values, np.asarray([0.025, 0.5, 0.975]), method="linear"
                )
                stored = stored_matrix["row_sets"][row_set_name]
                label = f"{matrix_name}/{row_set_name}"
                self.assertEqual(stored["row_set"], row_set_name, label)
                self.assertEqual(stored["row_count"], int(rows.size), label)
                self.assertEqual(
                    stored["row_indices"], [int(i) for i in rows], label
                )
                self.assertEqual(
                    stored["row_codes"],
                    [self.codes[int(i)] for i in rows],
                    label,
                )
                self.assertEqual(stored["supplier_column_count"], 74, label)
                self.assertTrue(stored["supplier_columns_retained"], label)
                self.assertEqual(stored["pair_count"], int(values.size), label)
                self.assertEqual(stored["count"], int(values.size), label)
                self.assert_close_value(
                    float(stored["min"]), min_value, f"{label} min"
                )
                self.assert_close_value(
                    float(stored["max"]),
                    float(np.max(values)),
                    f"{label} max",
                )
                self.assert_close_value(
                    float(stored["mean"]), float(np.mean(values)), f"{label} mean"
                )
                self.assert_close_value(
                    float(stored["tau"]),
                    1.0 - min_value,
                    f"{label} tau",
                )
                self.assert_close_value(
                    float(stored["tau"]),
                    1.0 - float(stored["min"]),
                    f"{label} tau from stored min",
                )
                self.assertNotIn(
                    "overlap_distribution_sorted",
                    stored,
                    f"{label} compact overlap schema must drop full sorted array",
                )
                self.assertIn(
                    "overlap_distribution_digest",
                    stored,
                    f"{label} compact overlap_distribution_digest missing",
                )
                self._assert_float_digest(
                    stored["overlap_distribution_digest"],
                    expected_float_digest(sorted_values),
                    f"{label} overlap_distribution_digest",
                )
                for qkey, qval in zip(("2.5", "50", "97.5"), qs):
                    self.assert_close_value(
                        float(stored["quantiles"][qkey]),
                        float(qval),
                        f"{label} q {qkey}",
                    )
                self.assertEqual(stored["histogram"]["bins"], 10, label)
                self.assertEqual(stored["histogram"]["range"], [0.0, 1.0], label)
                np.testing.assert_allclose(
                    np.asarray(stored["histogram"]["bin_edges"], dtype=float),
                    edges,
                    rtol=0.0,
                    atol=1e-15,
                    err_msg=f"{label} bin edges",
                )
                self.assertEqual(
                    stored["histogram"]["counts"],
                    [int(c) for c in counts],
                    label,
                )
                pair = stored["least_overlapping_pair"]
                self.assertEqual(pair["index_a"], best_pair[0], label)
                self.assertEqual(pair["index_b"], best_pair[1], label)
                self.assertEqual(pair["cpa_a"], self.codes[best_pair[0]], label)
                self.assertEqual(pair["cpa_b"], self.codes[best_pair[1]], label)
                self.assert_close_value(
                    float(pair["overlap"]),
                    best_overlap,
                    f"{label} least pair overlap",
                )
                if matrix_name == "I":
                    self.assert_close_value(float(stored["tau"]), 1.0, f"{label} trivial tau")
                    self.assert_close_value(float(stored["min"]), 0.0, f"{label} trivial min")
                    self.assert_close_value(float(stored["max"]), 0.0, f"{label} trivial max")
                    self.assertEqual(
                        stored["histogram"]["counts"][0],
                        int(values.size),
                        f"{label} trivial histogram",
                    )
                    self.assertEqual(
                        (pair["index_a"], pair["index_b"]),
                        (int(rows[0]), int(rows[1])),
                        f"{label} trivial least pair",
                    )
            if matrix_name == "G":
                rows = self.sample_indices["primary_21"]
                full_values, _ = overlap_for_rows(w, rows)
                restricted_values, _ = overlap_for_rows(w[:, rows], rows)
                self.assertGreater(
                    float(np.max(np.abs(full_values - restricted_values))),
                    0.0,
                    "full supplier columns must change overlap versus scored-only columns",
                )
        self._check_synthetic_k5_tau()

    def _tau_of_weight_matrix(self, m: np.ndarray) -> float:
        row_sums = m @ np.ones(m.shape[1], dtype=float)
        self.assertTrue(np.all(row_sums > 0.0))
        w = m / row_sums[:, np.newaxis]
        self.assertTrue(
            np.allclose(np.sum(w, axis=1), 1.0, rtol=0.0, atol=1e-14)
        )
        rows = np.arange(m.shape[0], dtype=int)
        values, _ = overlap_for_rows(w, rows)
        return float(1.0 - np.min(values))

    def _check_synthetic_k5_tau(self) -> None:
        identity = np.eye(4, dtype=float)
        self.assert_close_value(self._tau_of_weight_matrix(identity), 1.0, "identity tau")
        identical = np.asarray(
            [
                [1.0, 2.0, 1.0, 0.0],
                [1.0, 2.0, 1.0, 0.0],
                [1.0, 2.0, 1.0, 0.0],
            ],
            dtype=float,
        )
        self.assert_close_value(self._tau_of_weight_matrix(identical), 0.0, "identical rows tau")
        disjoint = np.asarray(
            [
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
                [0.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ],
            dtype=float,
        )
        self.assert_close_value(self._tau_of_weight_matrix(disjoint), 1.0, "disjoint rows tau")
        partial = np.asarray(
            [
                [1.0, 1.0, 0.0, 0.0],
                [1.0, 0.0, 1.0, 0.0],
            ],
            dtype=float,
        )
        self.assert_close_value(self._tau_of_weight_matrix(partial), 0.5, "half overlap tau")
        block = np.asarray(
            [
                [1.0, 1.0, 0.0, 0.0],
                [1.0, 1.0, 0.0, 0.0],
                [0.0, 0.0, 1.0, 1.0],
                [0.0, 0.0, 1.0, 1.0],
            ],
            dtype=float,
        )
        self.assert_close_value(self._tau_of_weight_matrix(block), 1.0, "block disjoint tau")


if __name__ == "__main__":
    unittest.main()
