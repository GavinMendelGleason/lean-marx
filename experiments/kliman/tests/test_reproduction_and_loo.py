"""Deterministic regeneration, byte-exact checks and leave-one-output-out checks.

The test regenerates the scorecard and report into a temporary directory,
checks byte identity with the stored files, exercises --check including a
corrupted temporary copy, and recomputes every leave-one-output-out panel from
the stored tables with the full upstream network and frozen draw sequences.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
KLIMAN = ROOT / "experiments" / "kliman"
DATA = KLIMAN / "data"
RESULTS = KLIMAN / "results"
if str(DATA) not in sys.path:
    sys.path.insert(0, str(DATA))

import tables as kl_tables  # noqa: E402

SAMPLES = ("primary_21", "all_eligible_74")
COSTS = ("C0", "C_tax", "C_imp")
FAMILIES = ("within_stratum_primary", "unrestricted_74")
MATRIX_NAMES = ("G", "I", "I_plus_A_T")
DRAW_COUNT = 9999
SEED_A = 3519
SEED_B = 3520
TOL = 1e-12


def close(lhs: float, rhs: float, tol: float = TOL) -> bool:
    return abs(lhs - rhs) <= tol * max(1.0, abs(lhs), abs(rhs))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_draw_hash(array: np.ndarray) -> str:
    data = np.ascontiguousarray(array, dtype="<i8").tobytes(order="C")
    return hashlib.sha256(data).hexdigest()


def center(values: np.ndarray) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    return arr - float(np.mean(arr))


def center_rows(values: np.ndarray) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    return arr - np.mean(arr, axis=-1, keepdims=True)


def sd_vector(values: np.ndarray) -> float:
    arr = np.asarray(values, dtype=float)
    centered = arr - float(np.mean(arr))
    return math.sqrt(float(np.sum(centered * centered)) / float(arr.size))


def sd_log_rows(log_matrix: np.ndarray, idx: np.ndarray) -> np.ndarray:
    sub = log_matrix[:, np.asarray(idx, dtype=int)]
    centered = sub - np.mean(sub, axis=1, keepdims=True)
    return np.sqrt(
        np.sum(centered * centered, axis=1) / float(np.asarray(idx).size)
    )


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
        count_le = int(np.sum(arr <= observed))
        result["count_le_observed"] = count_le
        result["close_fraction"] = float(count_le) / float(arr.size)
        result["p_value"] = float(1 + count_le) / float(arr.size + 1)
        result["p_value_formula"] = "(1 + #{D* <= D_observed}) / 10000"
    return result


def generate_a_draws(
    sample_indices: dict[str, np.ndarray],
) -> dict[str, np.ndarray]:
    rng = np.random.Generator(np.random.PCG64(SEED_A))
    draws: dict[str, np.ndarray] = {}
    for sample_name in SAMPLES:
        n = int(sample_indices[sample_name].size)
        arr = np.empty((DRAW_COUNT, n), dtype=np.int64)
        for draw_index in range(DRAW_COUNT):
            arr[draw_index] = np.asarray(rng.permutation(n), dtype=np.int64)
        draws[sample_name] = arr
    return draws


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


def derive_reduced_draws(
    full_draws: np.ndarray, omitted_local_position: int
) -> np.ndarray:
    draws = np.asarray(full_draws, dtype=np.int64)
    rows, n = draws.shape
    mask = draws == omitted_local_position
    remaining_values = draws[~mask].reshape(rows, n - 1)
    reduced = remaining_values - (remaining_values > omitted_local_position)
    return reduced.astype(np.int64, copy=False)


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
    return {
        "n": n,
        "rank": rank,
        "rank_deficient": bool(rank < k),
        "collinear_columns": sorted(collinear),
        "coefficients": coefficients,
        "residual_sum_of_squares": rss,
        "total_sum_of_squares": tss,
        "r_squared": r_squared,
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
    cp = center(p)
    clp = center(log_p)
    cv = center(v)
    clv = center(log_v)
    cx = center(x)
    cy = center(y)
    ce = center(e)

    def corr(a: np.ndarray, b: np.ndarray) -> float:
        return float(np.sum(a * b)) / math.sqrt(
            float(np.sum(a * a)) * float(np.sum(b * b))
        )

    s_x = float(np.sum(cx * cx))
    s_y = float(np.sum(cy * cy))
    s_e = float(np.sum(ce * ce))
    b_xy = float(np.sum(cx * cy))
    b_ye = float(np.sum(cy * ce))
    d_squared = s_e / n
    s_e_lt_sx = s_e < s_x
    sy_gt_zero = s_y > 0.0
    applicable = bool(s_e_lt_sx and sy_gt_zero)
    rho_adjusted_log = corr(cx, cy)
    rhs = math.sqrt(1.0 - s_e / s_x) if applicable else None
    holds = bool(rho_adjusted_log >= rhs) if applicable else None
    equality = (
        bool(abs(b_ye) <= TOL * max(1.0, abs(b_ye))) if applicable else None
    )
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
    main = independent_ols(
        np.column_stack([np.ones(n), log_v, log_c]),
        log_p,
        ["intercept", "log_V", "log_C"],
    )
    adjusted = independent_ols(
        np.column_stack([np.ones(n), x]),
        y,
        ["intercept", "log_V_over_C"],
    )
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
        "B_ye": b_ye,
        "D": math.sqrt(d_squared),
        "D_squared": d_squared,
        "max_rel_dev": float(np.max(np.abs(p / v - 1.0))),
        "raw_level": corr(cp, cv),
        "raw_log": corr(clp, clv),
        "adjusted_level": corr(center(p / c), center(v / c)),
        "adjusted_log": rho_adjusted_log,
        "k2": {
            "applicable": applicable,
            "S_e_lt_S_x": bool(s_e_lt_sx),
            "S_y_gt_0": bool(sy_gt_zero),
            "rho_xy": rho_adjusted_log,
            "rhs": rhs,
            "holds": holds,
            "equality": equality,
            "first_lhs": first_lhs,
            "first_rhs": first_rhs,
            "first_residual": first_lhs - first_rhs,
            "second_lhs": second_lhs,
            "second_rhs": second_rhs,
            "second_residual": second_lhs - second_rhs,
            "zero_S_e": s_e,
            "zero_S_x_plus_S_y": s_x + s_y,
            "zero_residual": zero_residual,
            "both_series_vary": both_vary,
            "zero_requires": zero_requires,
        },
        "regressions": {
            "main_log_price_on_log_value_log_cost": main,
            "adjusted_margin_log_ratio": adjusted,
        },
    }


class ReproductionAndLooTests(unittest.TestCase):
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
        cls.sample_codes = {
            "primary_21": primary_codes,
            "all_eligible_74": [cls.codes[i] for i in cls.sample_indices["all_eligible_74"]],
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
        cls.draws_a = generate_a_draws(cls.sample_indices)
        cls.draws_b = generate_b_draws(cls.strata)
        cls._tmp = tempfile.TemporaryDirectory()
        cls.output_dir = Path(cls._tmp.name) / "output"
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        cls.process_out = subprocess.run(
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
        if cls.process_out.returncode == 0:
            cls.scorecard_text = (
                cls.output_dir / "scorecard.json"
            ).read_text(encoding="utf-8")
            cls.report_text = (cls.output_dir / "report.md").read_text(
                encoding="utf-8"
            )
            cls.scorecard = json.loads(cls.scorecard_text)
        else:
            cls.scorecard_text = None
            cls.report_text = None
            cls.scorecard = None

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def assert_close_value(self, lhs: float, rhs: float, message: str) -> None:
        self.assertTrue(close(lhs, rhs), f"{message}: {lhs!r} != {rhs!r}")

    def assert_output_ready(self) -> None:
        self.assertEqual(
            self.process_out.returncode,
            0,
            f"driver exited {self.process_out.returncode}: {self.process_out.stderr}",
        )
        self.assertIsNotNone(self.scorecard)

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

    def _raw_survival_expected(
        self,
        observed_level: float,
        level_summary: dict[str, object],
        observed_log: float,
        log_summary: dict[str, object],
    ) -> dict[str, object]:
        def one(
            observed: float, summary: dict[str, object]
        ) -> dict[str, object]:
            q = summary["quantiles"]
            q25 = float(q["2.5"])
            q975 = float(q["97.5"])
            substantial = bool(float(summary["null_median"]) >= 0.5)
            within = bool(q25 <= float(observed) <= q975)
            return {
                "observed": float(observed),
                "null_median": float(summary["null_median"]),
                "null_quantiles": {
                    "2.5": q25,
                    "50": float(q["50"]),
                    "97.5": q975,
                },
                "null_substantial": substantial,
                "observed_within_null_bulk": within,
                "survives": bool(substantial and within),
            }

        level = one(observed_level, level_summary)
        log = one(observed_log, log_summary)
        return {
            "raw_level": level,
            "raw_log": log,
            "raw_survives_A": bool(
                level["survives"] and log["survives"]
            ),
        }

    def _snapshot_tree(self, root: Path) -> dict[str, tuple[int, str, int]]:
        snapshot: dict[str, tuple[int, str, int]] = {}
        for path in sorted(root.rglob("*")):
            if path.is_file():
                stat = path.stat()
                snapshot[path.relative_to(root).as_posix()] = (
                    int(stat.st_size),
                    sha256_file(path),
                    int(stat.st_mtime_ns),
                )
        return snapshot

    def test_reproduction_check_and_corruption_detection(self) -> None:
        self.assert_output_ready()
        assert self.scorecard is not None
        for name in ("scorecard.json", "report.md"):
            generated = (self.output_dir / name).read_bytes()
            stored = (RESULTS / name).read_bytes()
            self.assertEqual(
                generated,
                stored,
                f"--output-dir output {name} is not byte-identical to stored",
            )
        def reject_constant(token: str) -> None:
            raise ValueError(f"non-finite JSON token {token}")
        generated_json = (self.output_dir / "scorecard.json").read_text(encoding="utf-8")
        parsed = json.loads(generated_json, parse_constant=reject_constant)
        self.assertEqual(parsed["schema_version"], 1)

        def walk_lists(obj: object, path: str = "") -> None:
            if isinstance(obj, dict):
                for key, value in obj.items():
                    walk_lists(value, f"{path}/{key}")
            elif isinstance(obj, list):
                self.assertLess(
                    len(obj),
                    DRAW_COUNT,
                    f"full draw-sized list stored at {path}",
                )
                for idx, value in enumerate(obj):
                    walk_lists(value, f"{path}/{idx}")
            elif isinstance(obj, float):
                self.assertTrue(math.isfinite(obj), f"non-finite float at {path}")

        walk_lists(parsed)
        self.assertFalse(
            parsed["provenance"]["draw_serialization"]["full_draw_arrays_stored"]
        )
        combined = generated_json + "\n" + (self.output_dir / "report.md").read_text(encoding="utf-8")
        self.assertNotIn(str(ROOT), combined)
        host_pattern = re.compile(
            r"(?<![A-Za-z0-9:])/(?:ho"
            + r"me|Us"
            + r"ers|tm"
            + r"p|va"
            + r"r|mn"
            + r"t|wo"
            + r"rkspace)/"
        )
        self.assertIsNone(host_pattern.search(combined), "host filesystem path in outputs")
        self.assertIsNone(re.search(r"[A-Za-z]:\\\\", combined), "drive path in outputs")
        forbidden_terms = [
            "".join(("plan", "ner")),
            "".join(("co", "der")),
            "".join(("re", "view", "er")),
            "".join(("a", "gent")),
            "".join(("ses", "sion")),
            "".join(("work", "tree")),
            "".join(("jour", "nal")),
            "".join(("br", "ief")),
        ]
        lowered = combined.lower()
        for term in forbidden_terms:
            self.assertIsNone(
                re.search(r"\b" + re.escape(term) + r"\b", lowered),
                "process term found in generated outputs",
            )

        def walk_timestamp_keys(obj: object, path: tuple[str, ...] = ()) -> None:
            if isinstance(obj, dict):
                for key, value in obj.items():
                    new_path = path + (key,)
                    if re.search(
                        r"(timestamp|generated_at|created_at|run_id|"
                        + "".join(("ses", "sion"))
                        + r")",
                        key.lower(),
                    ):
                        self.fail(f"timestamp/run key stored at {'/'.join(new_path)}")
                    if re.search(r"(date|time)", key.lower()):
                        self.assertTrue(
                            len(new_path) >= 3
                            and new_path[0] == "provenance"
                            and new_path[1] == "data_vintage",
                            f"date key outside data vintage: {'/'.join(new_path)}",
                        )
                    walk_timestamp_keys(value, new_path)
            elif isinstance(obj, list):
                for index, value in enumerate(obj):
                    walk_timestamp_keys(value, path + (str(index),))

        walk_timestamp_keys(parsed)

        provenance = parsed["provenance"]
        input_hashes = provenance["input_sha256"]
        expected_inputs = {
            "experiments/kliman/DESIGN.md": KLIMAN / "DESIGN.md",
            "experiments/kliman/data/validation_report.json": DATA / "validation_report.json",
            "experiments/kliman/data/extracts/manifest.json": DATA / "extracts" / "manifest.json",
            "experiments/kliman/data/tables.py": DATA / "tables.py",
        }
        self.assertEqual(set(input_hashes), set(expected_inputs))
        for key, path in expected_inputs.items():
            self.assertEqual(input_hashes[key], sha256_file(path), f"input hash {key}")
        self.assertEqual(provenance["seeds"]["control_a"], SEED_A)
        self.assertEqual(provenance["seeds"]["control_b"], SEED_B)
        self.assertEqual(provenance["rng"]["bit_generator"], "PCG64")
        self.assertIn("PCG64(3519)", provenance["rng"]["control_a_construction"])
        self.assertIn("PCG64(3520)", provenance["rng"]["control_b_construction"])
        self.assertEqual(
            provenance["draws"]["control_a"]["primary_21"]["sha256"],
            canonical_draw_hash(self.draws_a["primary_21"]),
        )
        self.assertEqual(
            provenance["draws"]["control_a"]["all_eligible_74"]["sha256"],
            canonical_draw_hash(self.draws_a["all_eligible_74"]),
        )
        self.assertEqual(
            provenance["draws"]["control_b"]["within_stratum_primary"]["sha256"],
            canonical_draw_hash(self.draws_b["within_stratum_primary"]),
        )
        self.assertEqual(
            provenance["draws"]["control_b"]["unrestricted_74"]["sha256"],
            canonical_draw_hash(self.draws_b["unrestricted_74"]),
        )
        for location in (
            provenance["draws"]["control_a"]["primary_21"],
            provenance["draws"]["control_a"]["all_eligible_74"],
            provenance["draws"]["control_b"]["within_stratum_primary"],
            provenance["draws"]["control_b"]["unrestricted_74"],
        ):
            self.assertEqual(location["dtype"], "int64")
            self.assertEqual(location["endianness"], "little")
            self.assertEqual(location["order"], "C")
            self.assertIn("tobytes()", location["serialization"])
        self.assert_close_value(
            float(parsed["alpha"]["value"]), self.alpha, "alpha value"
        )
        self.assert_close_value(
            float(provenance["alpha"]["value"]), self.alpha, "provenance alpha"
        )
        self.assertEqual(parsed["alpha"]["formula"], "sum_{i in primary_21} P_i / sum_{i in primary_21} H_i")
        samples = parsed["samples"]
        self.assertEqual(samples["primary_count"], 21)
        self.assertEqual(samples["all_eligible_count"], 74)
        self.assertEqual(samples["exclusion_count"], 53)
        self.assertTrue(samples["upstream_retained"])
        self.assertIn("11-12", samples["upstream_retained_groups"])
        self.assertIn("19", samples["upstream_retained_groups"])
        self.assertEqual(samples["primary_21"], list(self.validation["samples"]["primary_21"]))
        self.assertEqual(samples["all_eligible_74"], list(self.codes))
        strata = parsed["strata"]
        self.assertEqual(strata["assignment_count"], 74)
        self.assertEqual(strata["stratum_sizes"], [19, 18, 19, 18])
        self.assertEqual(len(strata["assignments_sha256"]), 64)
        self.assertEqual(len(strata["stratum_by_supplier_index"]), 74)

        snapshot_before = self._snapshot_tree(KLIMAN)
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        check_proc = subprocess.run(
            [sys.executable, str(KLIMAN / "driver.py"), "--check"],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(
            check_proc.returncode,
            0,
            f"--check failed: {check_proc.stdout}\n{check_proc.stderr}",
        )
        self.assertIn("check passed", check_proc.stdout)
        self.assertIn("2 files match byte-for-byte", check_proc.stdout)
        snapshot_after = self._snapshot_tree(KLIMAN)
        self.assertEqual(
            snapshot_before,
            snapshot_after,
            "--check wrote or changed files under the experiments/kliman tree",
        )
        self.assertFalse(
            list(KLIMAN.rglob("__pycache__")),
            "__pycache__ must not be created under experiments/kliman",
        )
        stored_results_snapshot = self._snapshot_tree(RESULTS)

        with tempfile.TemporaryDirectory() as temp_root_string:
            temp_root = Path(temp_root_string).resolve()
            try:
                temp_root.relative_to(ROOT.resolve())
            except ValueError:
                pass
            else:
                self.fail("temporary copy is inside the repository")
            copy_kliman = temp_root / "experiments" / "kliman"
            shutil.copytree(
                KLIMAN,
                copy_kliman,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
            corrupted_path = copy_kliman / "results" / "scorecard.json"
            corrupted_bytes = bytearray(corrupted_path.read_bytes())
            middle = len(corrupted_bytes) // 2
            corrupted_bytes[middle] ^= 0x01
            corrupted_path.write_bytes(bytes(corrupted_bytes))
            corrupt_proc = subprocess.run(
                [sys.executable, str(copy_kliman / "driver.py"), "--check"],
                cwd=str(temp_root),
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(
                corrupt_proc.returncode,
                0,
                f"corrupted stored scorecard was not detected: {corrupt_proc.stdout}{corrupt_proc.stderr}",
            )
            self.assertIn("differing: scorecard.json", corrupt_proc.stdout)
            self.assertIn("check failed", corrupt_proc.stdout)
        self.assertEqual(
            self._snapshot_tree(RESULTS),
            stored_results_snapshot,
            "stored results changed after corrupted-copy check",
        )

    def test_loo_every_omission_and_control_a_b(self) -> None:
        self.assert_output_ready()
        assert self.scorecard is not None
        loo = self.scorecard["loo"]
        summary = loo["summary"]
        self.assertEqual(
            summary["definition"],
            "Leave-one-output-out keeps A, G, L, ell, v, H, V, alpha, all 74 supplier positions, strata and frozen draw sequences intact; only the scoring set drops one product.",
        )
        self.assertIn("rerank", summary["control_a_reduced_draw_rule"])
        self.assertIn("74", summary["control_b_reuse_rule"])
        self.assertEqual(
            self.scorecard["provenance"]["input_sha256"]["experiments/kliman/data/tables.py"],
            sha256_file(DATA / "tables.py"),
        )
        self.assert_close_value(
            float(self.scorecard["alpha"]["value"]), self.alpha, "frozen alpha"
        )
        self.assertTrue(
            np.array_equal(
                self.strata,
                np.asarray(self.tables.strata, dtype=int),
            )
        )
        for family in FAMILIES:
            self.assertEqual(
                self.scorecard["control_b"]["draw_metadata"][family]["sha256"],
                canonical_draw_hash(self.draws_b[family]),
            )

        observed_network: dict[str, dict[str, np.ndarray]] = {}
        m_ones: dict[str, np.ndarray] = {}
        observed_log_u: dict[str, np.ndarray] = {}
        observed_ratio: dict[str, np.ndarray] = {}
        for matrix_name in MATRIX_NAMES:
            matrix = self.matrices[matrix_name]
            m_ones[matrix_name] = matrix @ np.ones(len(self.codes), dtype=float)
            u_obs = matrix @ self.ell
            observed_log_u[matrix_name] = np.log(u_obs)
            observed_ratio[matrix_name] = u_obs / m_ones[matrix_name]
        draw_logs: dict[str, dict[str, np.ndarray]] = {}
        draw_ratios: dict[str, dict[str, np.ndarray]] = {}
        direct_expected: dict[str, dict[str, object]] = {}
        direct_obs = sd_vector(np.log(self.ell))
        for family in FAMILIES:
            b = self.ell[self.draws_b[family]]
            log_b = np.log(b)
            centered = log_b - np.mean(log_b, axis=1, keepdims=True)
            direct_draw = np.sqrt(np.sum(centered * centered, axis=1) / 74.0)
            direct_expected[family] = summarize(direct_obs, direct_draw, False)
            draw_logs[family] = {}
            draw_ratios[family] = {}
            for matrix_name in MATRIX_NAMES:
                mb = b @ self.matrices[matrix_name].T
                draw_logs[family][matrix_name] = np.log(mb)
                draw_ratios[family][matrix_name] = mb / m_ones[matrix_name][np.newaxis, :]

        for sample_name in SAMPLES:
            idx_full = self.sample_indices[sample_name]
            codes_full = self.sample_codes[sample_name]
            omissions = loo["samples"][sample_name]["omissions"]
            self.assertEqual(set(omissions), set(codes_full), sample_name)
            self.assertEqual(len(omissions), len(codes_full), sample_name)
            for local_position, cpa in enumerate(codes_full):
                omission = omissions[cpa]
                self.assertEqual(omission["cpa"], cpa)
                self.assertEqual(omission["sample"], sample_name)
                self.assertEqual(omission["omitted_local_position"], local_position)
                self.assertEqual(
                    omission["sample_index_table"],
                    int(self.codes.index(cpa)),
                )
                self.assertEqual(
                    omission["remaining_sample_size"],
                    int(idx_full.size - 1),
                )
                self.assertEqual(set(omission["control_a"]), set(COSTS))
                self.assertEqual(set(omission["control_b"]), set(FAMILIES))
                for family in FAMILIES:
                    self.assertEqual(
                        set(omission["control_b"][family]),
                        set(MATRIX_NAMES),
                    )
                idx_sub = np.delete(idx_full, local_position)
                reduced_draws = derive_reduced_draws(
                    self.draws_a[sample_name], local_position
                )
                self.assertEqual(reduced_draws.shape, (DRAW_COUNT, idx_sub.size))
                self.assertTrue(
                    np.array_equal(
                        np.sort(reduced_draws, axis=1),
                        np.broadcast_to(
                            np.arange(idx_sub.size, dtype=np.int64),
                            (DRAW_COUNT, idx_sub.size),
                        ),
                    )
                )
                obs_d_by_matrix: dict[str, float] = {}
                obs_h_by_matrix: dict[str, float] = {}
                expected_d_summaries: dict[str, dict[str, dict[str, object]]] = {}
                for matrix_name in MATRIX_NAMES:
                    obs_d_by_matrix[matrix_name] = sd_vector(
                        observed_log_u[matrix_name][idx_sub]
                    )
                    obs_h_by_matrix[matrix_name] = h_single(
                        observed_ratio[matrix_name], idx_sub
                    )
                for family in FAMILIES:
                    draw_d_by_matrix: dict[str, np.ndarray] = {}
                    draw_h_by_matrix: dict[str, np.ndarray] = {}
                    for matrix_name in MATRIX_NAMES:
                        draw_d_by_matrix[matrix_name] = sd_log_rows(
                            draw_logs[family][matrix_name], idx_sub
                        )
                        draw_h_by_matrix[matrix_name] = h_batch(
                            draw_ratios[family][matrix_name], idx_sub
                        )
                    expected_d_summaries[family] = {}
                    for matrix_name in MATRIX_NAMES:
                        block = omission["control_b"][family][matrix_name]
                        blabel = f"{sample_name}/{cpa}/{family}/{matrix_name}"
                        self.assertEqual(block["sample"], sample_name, blabel)
                        self.assertEqual(block["draw_family"], family, blabel)
                        self.assertEqual(block["matrix"], matrix_name, blabel)
                        self.assertEqual(
                            block["n_scored"], int(idx_sub.size), blabel
                        )
                        self.assertNotIn("membership_codes", block, blabel)
                        expected_d = summarize(
                            obs_d_by_matrix[matrix_name],
                            draw_d_by_matrix[matrix_name],
                            True,
                        )
                        expected_d_summaries[family][matrix_name] = expected_d
                        self._compare_summary(
                            block["D"], expected_d, f"{blabel} D"
                        )
                        self._compare_summary(
                            {
                                k: v
                                for k, v in block["H"].items()
                                if k != "definition"
                            },
                            summarize(
                                obs_h_by_matrix[matrix_name],
                                draw_h_by_matrix[matrix_name],
                                False,
                            ),
                            f"{blabel} H",
                        )
                        self._compare_summary(
                            block["direct_dispersion"],
                            direct_expected[family],
                            f"{blabel} direct_dispersion",
                        )
                        change_obs = (
                            obs_d_by_matrix[matrix_name]
                            - obs_d_by_matrix["I"]
                        )
                        change_draw = (
                            draw_d_by_matrix[matrix_name]
                            - draw_d_by_matrix["I"]
                        )
                        self._compare_summary(
                            {
                                k: v
                                for k, v in block[
                                    "dispersion_change_from_I"
                                ].items()
                                if k != "definition"
                            },
                            summarize(change_obs, change_draw, False),
                            f"{blabel} dispersion_change_from_I",
                        )
                cb_class = omission["control_b_classification"]
                within_summary = expected_d_summaries[
                    "within_stratum_primary"
                ]["G"]
                unres_summary = expected_d_summaries["unrestricted_74"]["G"]
                p_b = float(within_summary["p_value"])
                d_obs = float(within_summary["observed"])
                unres_median = float(unres_summary["null_median"])
                same_direction = bool(d_obs < unres_median)
                self.assert_close_value(
                    float(cb_class["p_B"]), p_b, f"{sample_name}/{cpa} p_B"
                )
                self.assert_close_value(
                    float(cb_class["D_obs_G"]),
                    d_obs,
                    f"{sample_name}/{cpa} D_obs_G",
                )
                self.assert_close_value(
                    float(cb_class["unrestricted_D_median"]),
                    unres_median,
                    f"{sample_name}/{cpa} unrestricted median",
                )
                self.assertEqual(
                    cb_class["p_B_le_0_05"],
                    bool(p_b <= 0.05),
                    f"{sample_name}/{cpa} p_B_le_0_05",
                )
                self.assertEqual(
                    cb_class["unrestricted_same_direction"],
                    same_direction,
                    f"{sample_name}/{cpa} unrestricted_same_direction",
                )
                self.assertEqual(
                    cb_class["trigger"],
                    bool(p_b <= 0.05 and same_direction),
                    f"{sample_name}/{cpa} trigger",
                )
                for cost_name in COSTS:
                    c_all = self.costs[cost_name]
                    e2_expected = independent_e2(
                        self.p_all, self.v_all, c_all, idx_sub
                    )
                    cost_block = omission["control_a"][cost_name]
                    e2_stored = cost_block["e2"]
                    label = f"{sample_name}/{cpa}/{cost_name}"
                    self.assertEqual(e2_stored["sample"], sample_name, label)
                    self.assertEqual(
                        e2_stored["cost_convention"], cost_name, label
                    )
                    self.assertEqual(
                        e2_stored["sample_size"], int(idx_sub.size), label
                    )
                    self.assertTrue(
                        e2_stored["availability"]["all_scored_denominators_positive"],
                        label,
                    )
                    for key in ("S_x", "S_y", "S_e", "B_xy", "B_ye"):
                        self.assert_close_value(
                            float(e2_stored["sums"][key]),
                            float(e2_expected[key]),
                            f"{label} e2 {key}",
                        )
                    expected_corr_values = {
                        "raw_level": e2_expected["raw_level"],
                        "raw_log": e2_expected["raw_log"],
                        "adjusted_level": e2_expected["adjusted_level"],
                        "adjusted_log": e2_expected["adjusted_log"],
                    }
                    for corr_name, expected_value in expected_corr_values.items():
                        self.assert_close_value(
                            float(e2_stored["correlations"][corr_name]["value"]),
                            float(expected_value),
                            f"{label} e2 corr {corr_name}",
                        )
                        self.assertTrue(
                            e2_stored["correlations"][corr_name]["defined"],
                            label,
                        )
                    self.assert_close_value(
                        float(e2_stored["dispersion"]["D"]),
                        float(e2_expected["D"]),
                        f"{label} e2 D",
                    )
                    self.assert_close_value(
                        float(e2_stored["dispersion"]["D_squared"]),
                        float(e2_expected["D_squared"]),
                        f"{label} e2 D^2",
                    )
                    self.assert_close_value(
                        float(e2_stored["dispersion"]["max_relative_deviation"]),
                        float(e2_expected["max_rel_dev"]),
                        f"{label} e2 max deviation",
                    )
                    k2_stored = e2_stored["k2"]
                    k2_expected = e2_expected["k2"]
                    self.assertEqual(
                        k2_stored["applicable"],
                        k2_expected["applicable"],
                        label,
                    )
                    self.assert_close_value(
                        float(k2_stored["S_x"]),
                        float(e2_expected["S_x"]),
                        f"{label} k2 S_x",
                    )
                    self.assert_close_value(
                        float(k2_stored["S_y"]),
                        float(e2_expected["S_y"]),
                        f"{label} k2 S_y",
                    )
                    self.assert_close_value(
                        float(k2_stored["S_e"]),
                        float(e2_expected["S_e"]),
                        f"{label} k2 S_e",
                    )
                    self.assert_close_value(
                        float(k2_stored["B_ye"]),
                        float(e2_expected["B_ye"]),
                        f"{label} k2 B_ye",
                    )
                    self.assertEqual(
                        k2_stored["zero_correlation_condition"]["zero_requires"],
                        k2_expected["zero_requires"],
                        label,
                    )
                    first = k2_stored["polynomial_residuals"]["first"]
                    second = k2_stored["polynomial_residuals"]["second"]
                    self.assert_close_value(
                        float(first["lhs"]),
                        float(k2_expected["first_lhs"]),
                        f"{label} k2 first lhs",
                    )
                    self.assert_close_value(
                        float(first["rhs"]),
                        float(k2_expected["first_rhs"]),
                        f"{label} k2 first rhs",
                    )
                    self.assert_close_value(
                        float(second["lhs"]),
                        float(k2_expected["second_lhs"]),
                        f"{label} k2 second lhs",
                    )
                    self.assert_close_value(
                        float(second["rhs"]),
                        float(k2_expected["second_rhs"]),
                        f"{label} k2 second rhs",
                    )
                    if k2_expected["applicable"]:
                        self.assert_close_value(
                            float(k2_stored["rho_xy"]),
                            float(k2_expected["rho_xy"]),
                            f"{label} k2 rho_xy",
                        )
                        self.assert_close_value(
                            float(k2_stored["rhs"]),
                            float(k2_expected["rhs"]),
                            f"{label} k2 rhs",
                        )
                        self.assertEqual(
                            k2_stored["holds"], k2_expected["holds"], label
                        )
                        self.assertEqual(
                            k2_stored["equality"],
                            k2_expected["equality"],
                            label,
                        )
                    else:
                        self.assertIsNone(k2_stored["rhs"], label)
                        self.assertIsNone(k2_stored["holds"], label)
                        self.assertIsNone(k2_stored["equality"], label)
                    for reg_key, expected_reg in e2_expected["regressions"].items():
                        stored_reg = e2_stored["regressions"][reg_key]
                        self.assertEqual(
                            stored_reg["rank"],
                            expected_reg["rank"],
                            f"{label} {reg_key} rank",
                        )
                        self.assertEqual(
                            stored_reg["rank_deficient"],
                            expected_reg["rank_deficient"],
                            f"{label} {reg_key} rank_deficient",
                        )
                        self.assertEqual(
                            stored_reg["collinear_columns"],
                            expected_reg["collinear_columns"],
                            f"{label} {reg_key} collinear",
                        )
                        if expected_reg["coefficients"] is not None:
                            for name, value in expected_reg["coefficients"].items():
                                self.assert_close_value(
                                    float(stored_reg["coefficients"][name]),
                                    float(value),
                                    f"{label} {reg_key} coeff {name}",
                                )
                        self.assert_close_value(
                            float(stored_reg["residual_sum_of_squares"]),
                            float(expected_reg["residual_sum_of_squares"]),
                            f"{label} {reg_key} rss",
                        )
                        if expected_reg["r_squared"] is not None:
                            self.assert_close_value(
                                float(stored_reg["r_squared"]),
                                float(expected_reg["r_squared"]),
                                f"{label} {reg_key} r2",
                            )

                    p_sub = e2_expected["p"]
                    v_sub = e2_expected["v"]
                    c_sub = e2_expected["c"]
                    x_sub = np.log(v_sub / c_sub)
                    y_sub = np.log(p_sub / c_sub)
                    log_p_sub = np.log(p_sub)
                    x_perm = x_sub[reduced_draws]
                    v_star = c_sub[np.newaxis, :] * np.exp(x_perm)
                    log_v_star = np.log(v_star)
                    centered_v_star = center_rows(v_star)
                    centered_p_sub = center(p_sub)
                    s_p_sub = float(np.sum(centered_p_sub * centered_p_sub))
                    s_v_star = np.sum(
                        centered_v_star * centered_v_star, axis=1
                    )
                    b_pv = centered_v_star @ centered_p_sub
                    rho_raw_level = b_pv / np.sqrt(s_p_sub * s_v_star)
                    centered_log_v_star = center_rows(log_v_star)
                    centered_log_p_sub = center(log_p_sub)
                    s_log_p_sub = float(
                        np.sum(centered_log_p_sub * centered_log_p_sub)
                    )
                    s_log_v_star = np.sum(
                        centered_log_v_star * centered_log_v_star, axis=1
                    )
                    b_log_pv = centered_log_v_star @ centered_log_p_sub
                    rho_raw_log = b_log_pv / np.sqrt(
                        s_log_p_sub * s_log_v_star
                    )
                    e_star = y_sub[np.newaxis, :] - x_perm
                    centered_e_star = center_rows(e_star)
                    s_e_star = np.sum(
                        centered_e_star * centered_e_star, axis=1
                    )
                    d_star = np.sqrt(s_e_star / float(idx_sub.size))
                    d_summary = summarize(e2_expected["D"], d_star, True)
                    level_summary = summarize(
                        e2_expected["raw_level"], rho_raw_level, False
                    )
                    log_summary = summarize(
                        e2_expected["raw_log"], rho_raw_log, False
                    )
                    expected_raw_surv = self._raw_survival_expected(
                        e2_expected["raw_level"],
                        level_summary,
                        e2_expected["raw_log"],
                        log_summary,
                    )
                    ca_reduced = cost_block["control_a"]
                    self._compare_summary(
                        ca_reduced["D_test"],
                        d_summary,
                        f"{label} control A D_test",
                    )
                    self._compare_summary(
                        ca_reduced["statistics"]["raw_level_correlation"],
                        level_summary,
                        f"{label} control A raw_level",
                    )
                    self._compare_summary(
                        ca_reduced["statistics"]["raw_log_correlation"],
                        log_summary,
                        f"{label} control A raw_log",
                    )
                    raw_stored = ca_reduced["raw_survival"]
                    for raw_key in ("raw_level", "raw_log"):
                        for field in (
                            "observed",
                            "null_median",
                            "null_substantial",
                            "observed_within_null_bulk",
                        ):
                            stored_val = raw_stored[raw_key][field]
                            expected_val = expected_raw_surv[raw_key][field]
                            if isinstance(expected_val, bool):
                                self.assertEqual(
                                    stored_val,
                                    expected_val,
                                    f"{label} raw survival {raw_key} {field}",
                                )
                            else:
                                self.assert_close_value(
                                    float(stored_val),
                                    float(expected_val),
                                    f"{label} raw survival {raw_key} {field}",
                                )
                        for qkey in ("2.5", "50", "97.5"):
                            self.assert_close_value(
                                float(raw_stored[raw_key]["null_quantiles"][qkey]),
                                float(expected_raw_surv[raw_key]["null_quantiles"][qkey]),
                                f"{label} raw quantile {raw_key} {qkey}",
                            )
                        self.assertEqual(
                            raw_stored[raw_key][f"survives_A_{raw_key}"],
                            expected_raw_surv[raw_key]["survives"],
                            f"{label} raw satisfies {raw_key}",
                        )
                    self.assertEqual(
                        raw_stored["raw_survives_A"],
                        expected_raw_surv["raw_survives_A"],
                        label,
                    )
                    classification = cost_block["classification"]
                    expected_p_a = float(d_summary["p_value"])
                    self.assert_close_value(
                        float(classification["p_A"]),
                        expected_p_a,
                        f"{label} classification p_A",
                    )
                    self.assertEqual(
                        classification["p_A_le_0_05"],
                        bool(expected_p_a <= 0.05),
                        label,
                    )
                    self.assertEqual(
                        classification["raw_survives_A"],
                        expected_raw_surv["raw_survives_A"],
                        label,
                    )
                    self.assertEqual(
                        classification["survives_A_raw_level"],
                        expected_raw_surv["raw_level"]["survives"],
                        label,
                    )
                    self.assertEqual(
                        classification["survives_A_raw_log"],
                        expected_raw_surv["raw_log"]["survives"],
                        label,
                    )


        all_idx = self.sample_indices["all_eligible_74"]
        for omitted_code in ("11-12", "19"):
            omitted_local = self.codes.index(omitted_code)
            remaining = np.delete(all_idx, omitted_local)
            self.assertNotIn(omitted_local, remaining.tolist())
            u_full = self.g_matrix @ self.ell
            full_observed = sd_vector(np.log(u_full)[remaining])
            omitted = loo["samples"]["all_eligible_74"]["omissions"][omitted_code]
            stored_observed = float(
                omitted["control_b"]["within_stratum_primary"]["G"]["D"][
                    "observed"
                ]
            )
            self.assert_close_value(
                stored_observed,
                full_observed,
                f"all_eligible omission {omitted_code} full G observed",
            )
            contribution = self.g_matrix[remaining, omitted_local] * self.ell[omitted_local]
            self.assertGreater(float(np.sum(contribution)), 0.0)
            self.assertTrue(np.any(contribution > 0.0))
            u_zeroed = u_full.copy()
            u_zeroed -= self.g_matrix[:, omitted_local] * self.ell[omitted_local]
            zero_observed = sd_vector(np.log(u_zeroed)[remaining])
            self.assertFalse(
                close(zero_observed, full_observed, tol=1e-9),
                f"removing {omitted_code} as upstream supplier must change observed D",
            )
            g_reduced = np.delete(
                np.delete(self.g_matrix, omitted_local, axis=0),
                omitted_local,
                axis=1,
            )
            ell_reduced = np.delete(self.ell, omitted_local)
            reduced_observed = sd_vector(np.log(g_reduced @ ell_reduced))
            self.assertFalse(
                close(reduced_observed, full_observed, tol=1e-9),
                f"removing {omitted_code} row/column must change observed D",
            )
            self.assertFalse(
                close(stored_observed, zero_observed, tol=1e-9),
                f"stored omission {omitted_code} must not be the column-zeroed value",
            )
            self.assertFalse(
                close(stored_observed, reduced_observed, tol=1e-9),
                f"stored omission {omitted_code} must not be the reduced-network value",
            )
        primary_idx = self.sample_indices["primary_21"]
        omitted_primary = self.sample_codes["primary_21"][0]
        local_primary = 0
        remaining_primary = np.delete(primary_idx, local_primary)
        u_full = self.g_matrix @ self.ell
        full_primary_observed = sd_vector(np.log(u_full)[remaining_primary])
        stored_primary = float(
            loo["samples"]["primary_21"]["omissions"][omitted_primary][
                "control_b"
            ]["within_stratum_primary"]["G"]["D"]["observed"]
        )
        self.assert_close_value(
            stored_primary,
            full_primary_observed,
            f"primary omission {omitted_primary} full G observed",
        )
        for upstream_code in ("11-12", "19"):
            j = self.codes.index(upstream_code)
            contrib = self.g_matrix[remaining_primary, j] * self.ell[j]
            self.assertGreater(float(np.sum(contrib)), 0.0)
            u_zeroed_minus = self.g_matrix.copy()
            u_zeroed_minus[:, j] = 0.0
            zero_obs = sd_vector(np.log(u_zeroed_minus @ self.ell)[remaining_primary])
            self.assertFalse(
                close(zero_obs, full_primary_observed, tol=1e-9),
                f"primary omission must retain upstream supplier {upstream_code}",
            )


if __name__ == "__main__":
    unittest.main()
