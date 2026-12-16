"""Unavailable denominator reporting on an isolated copy of the diagnostic tree.

A temporary copy of experiments/kliman has one primary product's C0 value set
to zero in the copied table module. The copied command must still exit zero,
write finite JSON and a report, record the unavailable observation with its
denominator, product, sample, cost convention, value and reason, mark every
dependent statistic undefined with a reason, and leave unaffected cost
conventions and control B computed.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import json
import math
import os
import shutil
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
FAMILIES = ("within_stratum_primary", "unrestricted_74")
TOL = 1e-9
UNDEFINED_SERIES_KEYS = (
    "P",
    "V",
    "log_P",
    "log_V",
    "P_over_C",
    "V_over_C",
    "x",
    "y",
    "e",
)


def close(lhs: float, rhs: float, tol: float = TOL) -> bool:
    return abs(lhs - rhs) <= tol * max(1.0, abs(lhs), abs(rhs))


class UnavailableDenominatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tables = kl_tables.load_tables()
        cls.validation = kl_tables.load_validation_report()
        cls.codes = tuple(str(code) for code in cls.tables.codes)
        cls.p_all = np.asarray(cls.tables.P_euros, dtype=float)
        cls.h_embodied = np.asarray(cls.tables.H, dtype=float)
        cls.primary_codes = list(cls.validation["samples"]["primary_21"])
        cls.target_code = cls.primary_codes[0]
        cls.target_index = cls.codes.index(cls.target_code)
        cls.primary_index = cls.primary_codes.index(cls.target_code)
        cls.baseline = json.loads(
            (KLIMAN / "results" / "scorecard.json").read_text(encoding="utf-8")
        )
        cls._tmp = tempfile.TemporaryDirectory()
        cls.temp_root = Path(cls._tmp.name).resolve()
        try:
            cls.temp_root.relative_to(ROOT.resolve())
        except ValueError:
            pass
        else:
            raise AssertionError("temporary tree is inside the repository")
        cls.copy_root = cls.temp_root / "experiments" / "kliman"
        shutil.copytree(
            KLIMAN,
            cls.copy_root,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "README.md"),
        )
        copied_tables = cls.copy_root / "data" / "tables.py"
        source = copied_tables.read_text(encoding="utf-8")
        wrapper = (
            "\n\n# Test fixture: make one copied C0 denominator nonpositive.\n"
            "import dataclasses as _fixture_dataclasses\n"
            "_fixture_original_load_tables = load_tables\n\n"
            "def load_tables(data_dir=None):\n"
            "    _base = _fixture_original_load_tables(data_dir)\n"
            "    _c0 = np.array(_base.C0, dtype=float, copy=True)\n"
            "    _idx = list(_base.codes).index("
            + repr(cls.target_code)
            + ")\n"
            "    _c0[_idx] = 0.0\n"
            "    return _fixture_dataclasses.replace(_base, C0=_c0)\n"
        )
        copied_tables.write_text(source + wrapper, encoding="utf-8")
        cls.output_dir = cls.temp_root / "output"
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        cls.process = subprocess.run(
            [
                sys.executable,
                str(cls.copy_root / "driver.py"),
                "--output-dir",
                str(cls.output_dir),
            ],
            cwd=str(cls.temp_root),
            env=env,
            capture_output=True,
            text=True,
        )
        if cls.process.returncode == 0:
            cls.scorecard_text = (
                cls.output_dir / "scorecard.json"
            ).read_text(encoding="utf-8")

            def reject(token: str) -> None:
                raise ValueError(f"non-finite JSON token {token}")

            cls.scorecard = json.loads(
                cls.scorecard_text, parse_constant=reject
            )
            cls.report = (cls.output_dir / "report.md").read_text(
                encoding="utf-8"
            )
        else:
            cls.scorecard_text = None
            cls.scorecard = None
            cls.report = None

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def assert_output_ready(self) -> None:
        self.assertEqual(
            self.process.returncode,
            0,
            f"copied driver exited {self.process.returncode}: {self.process.stderr}\n{self.process.stdout}",
        )
        self.assertIsNotNone(self.scorecard)
        self.assertIsNotNone(self.report)

    def assert_close_value(self, lhs: float, rhs: float, message: str) -> None:
        self.assertTrue(close(lhs, rhs), f"{message}: {lhs!r} != {rhs!r}")

    def _assert_undefined_e2(
        self, block: dict[str, object], sample_name: str
    ) -> str:
        n = len(self.primary_codes) if sample_name == "primary_21" else len(self.codes)
        self.assertEqual(block["sample"], sample_name)
        self.assertEqual(block["cost_convention"], "C0")
        self.assertEqual(block["sample_size"], n)
        self.assertIn(self.target_code, block["membership_codes"])
        self.assertEqual(len(block["membership_codes"]), n)
        availability = block["availability"]
        self.assertFalse(availability["all_scored_denominators_positive"])
        self.assertEqual(availability["unavailable_codes"], [self.target_code])
        self.assertTrue(availability["no_epsilon_or_log_substitution"])
        self.assertFalse(availability["defined"])
        reason = str(availability["reason"])
        self.assertTrue(reason)
        self.assertIn("unavailable denominator", reason)
        self.assertIn(self.target_code, reason)
        observations = block["unavailable_observations"]
        self.assertEqual(len(observations), 1)
        obs = observations[0]
        self.assertEqual(obs["denominator"], "C")
        self.assertEqual(obs["product"], self.target_code)
        self.assertEqual(obs["cpa"], self.target_code)
        self.assertEqual(obs["product_index"], self.target_index)
        self.assertEqual(obs["sample"], sample_name)
        self.assertEqual(
            obs["sample_index"],
            self.primary_index if sample_name == "primary_21" else self.target_index,
        )
        self.assertEqual(obs["cost_convention"], "C0")
        self.assertEqual(obs["value"], 0.0)
        self.assertEqual(obs["reason"], "nonpositive")
        series = block["series"]
        self.assertEqual(set(series), set(UNDEFINED_SERIES_KEYS))
        for name, summary in series.items():
            for field in (
                "min",
                "max",
                "mean",
                "sum_squares",
                "centered_sum_of_squares",
                "constant",
                "numerically_near_degenerate",
            ):
                self.assertIsNone(
                    summary[field], f"{sample_name} series {name} {field}"
                )
            self.assertFalse(summary["defined"])
            self.assertEqual(summary["reason"], reason)
        for name, corr in block["correlations"].items():
            self.assertIsNone(corr["value"], f"{sample_name} corr {name} value")
            self.assertFalse(corr["defined"])
            self.assertEqual(corr["reason"], reason)
            self.assertIsNone(corr["near_degenerate"])
            self.assertIsNone(corr["constant_operand"])
            self.assertIsNone(corr["B_ab"])
            self.assertIsNone(corr["S_a"])
            self.assertIsNone(corr["S_b"])
        dispersion = block["dispersion"]
        for field in ("D", "D_squared", "max_relative_deviation"):
            self.assertIsNone(dispersion[field], f"{sample_name} dispersion {field}")
        self.assertFalse(dispersion["defined"])
        self.assertFalse(dispersion["max_relative_deviation_defined"])
        self.assertEqual(dispersion["reason"], reason)
        sums = block["sums"]
        for field in ("S_x", "S_y", "S_e", "B_xy", "B_ye"):
            self.assertIsNone(sums[field], f"{sample_name} sums {field}")
        self.assertFalse(sums["defined"])
        self.assertEqual(sums["reason"], reason)
        k2 = block["k2"]
        self.assertFalse(k2["defined"])
        self.assertEqual(k2["reason"], reason)
        for field in (
            "applicable",
            "S_x",
            "S_y",
            "S_e",
            "rho_xy",
            "rhs",
            "positive_rhs",
            "holds",
            "equality",
            "B_ye",
            "equality_residual",
        ):
            self.assertIsNone(k2[field], f"{sample_name} k2 {field}")
        self.assertEqual(
            k2["condition_terms"], {"S_e_lt_S_x": None, "S_y_gt_0": None}
        )
        for pol in k2["polynomial_residuals"].values():
            for field in ("lhs", "rhs", "residual", "within_tolerance"):
                self.assertIsNone(pol[field])
        zero = k2["zero_correlation_condition"]
        for field in (
            "S_e",
            "S_x_plus_S_y",
            "residual",
            "both_series_vary",
            "zero_requires",
        ):
            self.assertIsNone(zero[field])
        self.assertEqual(zero["zero_requires_reason"], reason)
        flags = block["flags"]
        for field in ("constant_series", "near_degenerate_series", "near_degenerate_correlations", "undefined_correlations"):
            self.assertIsNone(flags[field])
        for field in (
            "any_constant_series",
            "any_near_degenerate_series",
            "any_near_degenerate_correlation",
        ):
            self.assertIsNone(flags[field])
        self.assertFalse(flags["defined"])
        self.assertEqual(flags["reason"], reason)
        for key in (
            "main_log_price_on_log_value_log_cost",
            "adjusted_margin_log_ratio",
        ):
            reg = block["regressions"][key]
            self.assertFalse(reg["defined"])
            self.assertEqual(reg["reason"], reason)
            self.assertIsNone(reg["coefficients"])
            self.assertEqual(reg["coefficients_reason"], reason)
            self.assertIsNone(reg["rank"])
            self.assertIsNone(reg["rank_deficient"])
            self.assertIsNone(reg["singular_values"])
            self.assertIsNone(reg["collinear_columns"])
            self.assertIsNone(reg["r_squared"])
            self.assertIsNone(reg["residual_sum_of_squares"])
        return reason

    def _assert_compact_schema(self, parsed: dict[str, object]) -> None:
        for sample_name in SAMPLES:
            omissions = parsed["loo"]["samples"][sample_name]["omissions"]
            self.assertTrue(omissions)
            first = next(iter(omissions.values()))
            self.assertIn(
                "e2",
                first,
                f"compact LOO omission e2 missing for {sample_name}",
            )
            self.assertEqual(
                set(first),
                {
                    "cpa",
                    "sample",
                    "omitted_local_position",
                    "sample_index_table",
                    "remaining_sample_size",
                    "e2",
                    "control_a",
                    "control_b",
                    "control_b_classification",
                },
                f"compact LOO omission keys for {sample_name}",
            )
            for cost_name in COSTS:
                self.assertEqual(
                    set(first["e2"][cost_name]),
                    {
                        "defined",
                        "reason",
                        "D",
                        "D_squared",
                        "max_relative_deviation",
                        "correlations",
                        "k2",
                        "regressions",
                    },
                    f"compact LOO e2 keys {sample_name}/{cost_name}",
                )
                compact_a = first["control_a"][cost_name]
                self.assertEqual(
                    set(compact_a),
                    {
                        "defined",
                        "reason",
                        "p_A",
                        "p_A_le_0_05",
                        "D",
                        "raw_level",
                        "raw_log",
                        "raw_survives_A",
                        "survives_A_raw_level",
                        "survives_A_raw_log",
                    },
                    f"compact LOO control_a keys {sample_name}/{cost_name}",
                )
            for family in FAMILIES:
                family_block = first["control_b"][family]
                self.assertEqual(
                    set(family_block),
                    {"direct_dispersion", "G", "I", "I_plus_A_T"},
                    f"compact LOO control_b family keys {sample_name}/{family}",
                )
                for matrix_name in ("G", "I", "I_plus_A_T"):
                    self.assertEqual(
                        set(family_block[matrix_name]),
                        {"D"},
                        f"compact LOO control_b matrix keys {sample_name}/{family}/{matrix_name}",
                    )
        self.assertNotIn(
            "overlap_distribution_sorted",
            parsed["network_overlap"]["matrices"]["G"]["row_sets"]["all_74"],
            "compact scorecard must not store full sorted overlap array",
        )
        self.assertIn(
            "null_score_digests",
            parsed["control_a"]["primary_21"]["C0"],
            "compact control A null_score_digests missing",
        )

    def _assert_undefined_null(
        self, summary: dict[str, object], reason: str, label: str
    ) -> None:
        for field in ("observed", "min", "max", "mean", "null_median", "median_gap"):
            self.assertIsNone(summary[field], f"{label} {field}")
        self.assertEqual(summary["draw_count"], 9999, label)
        for qkey in ("2.5", "50", "97.5"):
            self.assertIsNone(summary["quantiles"][qkey], f"{label} q {qkey}")
            self.assertIsNone(
                summary["gap_quantiles"][qkey], f"{label} gap q {qkey}"
            )
        self.assertFalse(summary["defined"], label)
        self.assertEqual(summary["reason"], reason, label)
        if "p_value" in summary:
            self.assertIsNone(summary["p_value"], f"{label} p_value")
            self.assertIsNone(
                summary["count_le_observed"], f"{label} count_le"
            )
            self.assertIsNone(
                summary["close_fraction"], f"{label} close_fraction"
            )

    def test_unavailable_observation_and_undefined_panels(self) -> None:
        self.assert_output_ready()
        assert self.scorecard is not None
        assert self.report is not None
        parsed = json.loads(self.scorecard_text)
        json.dumps(parsed, allow_nan=False)
        self._assert_compact_schema(parsed)

        def check_finite(obj: object) -> None:
            if isinstance(obj, dict):
                for value in obj.values():
                    check_finite(value)
            elif isinstance(obj, list):
                for value in obj:
                    check_finite(value)
            elif isinstance(obj, float):
                self.assertTrue(math.isfinite(obj), "non-finite float in scorecard")

        check_finite(parsed)
        self.assertNotIn("NaN", self.scorecard_text)
        self.assertNotIn("Infinity", self.scorecard_text)
        observations = parsed["unavailable_observations"]
        self.assertEqual(len(observations), 2)
        observed_by_sample = {
            (item["sample"], item["cost_convention"]): item
            for item in observations
        }
        self.assertEqual(
            set(observed_by_sample),
            {("primary_21", "C0"), ("all_eligible_74", "C0")},
        )
        for sample_name in SAMPLES:
            obs = observed_by_sample[(sample_name, "C0")]
            self.assertEqual(obs["denominator"], "C")
            self.assertEqual(obs["product"], self.target_code)
            self.assertEqual(obs["cpa"], self.target_code)
            self.assertEqual(obs["product_index"], self.target_index)
            self.assertEqual(obs["value"], 0.0)
            self.assertEqual(obs["reason"], "nonpositive")
            reason = self._assert_undefined_e2(
                parsed["e2"][sample_name]["C0"], sample_name
            )
            ca = parsed["control_a"][sample_name]["C0"]
            self.assertFalse(ca["defined"])
            self.assertEqual(ca["reason"], reason)
            self.assertEqual(ca["sample"], sample_name)
            self.assertEqual(ca["cost_convention"], "C0")
            self.assertEqual(ca["draw_count"], 9999)
            self.assertEqual(ca["seed"], 3519)
            self.assertEqual(
                ca["draw_metadata"]["shape"],
                [9999, 21 if sample_name == "primary_21" else 74],
            )
            self.assertEqual(len(ca["unavailable_observations"]), 1)
            self.assertIn(
                "null_score_digests",
                ca,
                f"{sample_name} compact control A null_score_digests missing",
            )
            self.assertEqual(
                set(ca["null_score_digests"]),
                {
                    "D_star",
                    "raw_level_correlation",
                    "raw_log_correlation",
                    "adjusted_level_correlation",
                    "adjusted_log_correlation",
                },
                f"{sample_name} null_score_digests keys",
            )
            for digest_value in ca["null_score_digests"].values():
                self.assertIsNone(digest_value, f"{sample_name} undefined digest")
            self._assert_undefined_null(
                ca["primary_D_test"], reason, f"{sample_name} control A D test"
            )
            self.assertEqual(
                set(ca["statistics"]),
                {
                    "raw_level_correlation",
                    "raw_log_correlation",
                    "adjusted_level_correlation",
                    "adjusted_log_correlation",
                    "D",
                    "D_squared",
                    "max_relative_deviation",
                    "S_x_star",
                    "S_y",
                    "S_e_star",
                    "B_xy_star",
                    "B_ye_star",
                },
            )
            for name, summary in ca["statistics"].items():
                self._assert_undefined_null(
                    summary, reason, f"{sample_name} control A {name}"
                )
            raw_surv = ca["raw_survival"]
            self.assertFalse(raw_surv["defined"])
            self.assertEqual(raw_surv["reason"], reason)
            self.assertIsNone(raw_surv["raw_survives_A"])
            for raw_key in ("raw_level", "raw_log"):
                block = raw_surv[raw_key]
                self.assertFalse(block["defined"])
                self.assertEqual(block["reason"], reason)
                for field in (
                    "observed",
                    "null_median",
                    "null_substantial",
                    "observed_le_2_5",
                    "observed_ge_97_5",
                    "observed_le_null_97_5",
                    "observed_ge_null_2_5",
                    "observed_within_null_bulk",
                ):
                    self.assertIsNone(block[field], f"{sample_name} {raw_key} {field}")
            k6 = ca["k6_expectation_identity"]
            self.assertFalse(k6["defined"])
            self.assertEqual(k6["reason"], reason)
            self.assertEqual(k6["draw_count"], 9999)
            for field in (
                "n",
                "variance_x",
                "variance_y",
                "covariance_xy",
                "D_squared_observed",
                "theoretical_E_D_squared",
                "theoretical_E_D_squared_minus_D_squared",
                "two_covariance_xy",
                "observed_D_squared_plus_2_cov_xy",
                "identity_residual",
                "identity_residual_within_tolerance",
                "var_y_minus_x",
                "variance_identity_residual",
                "variance_identity_within_tolerance",
                "empirical_mean_D_squared",
                "empirical_mean_minus_theory",
                "empirical_mean_minus_observed_plus_2cov",
            ):
                self.assertIsNone(k6[field], f"{sample_name} k6 {field}")
            rank = ca["k6_rank_equivalence"]
            self.assertFalse(rank["defined"])
            self.assertEqual(rank["reason"], reason)
            for field in (
                "checked_draw_count",
                "excluded_draw_count",
                "fixed_variances_positive",
                "algebraic_defect_violation_count",
                "ordering_violation_count",
                "rank_equivalence_violation_count",
                "max_abs_algebraic_residual",
            ):
                self.assertIsNone(rank[field], f"{sample_name} rank {field}")
            k2_summary = ca["k2_draw_summary"]
            self.assertFalse(k2_summary["defined"])
            self.assertEqual(k2_summary["reason"], reason)
            self.assertEqual(k2_summary["draw_count"], 9999)
            for field in (
                "applicable_count",
                "not_applicable_count",
                "condition_S_e_lt_S_x_count",
                "condition_S_y_gt_0_count",
                "positive_rhs_count",
                "holds_count",
                "holds_violation_count",
                "equality_B_ye_zero_count",
                "equality_bound_consistency_violation_count",
                "zero_condition_checked_count",
                "zero_requires_count",
                "polynomial_identity_1_within_tolerance_count",
                "polynomial_identity_1_violation_count",
                "max_abs_polynomial_residual_1",
                "polynomial_identity_2_within_tolerance_count",
                "polynomial_identity_2_violation_count",
                "max_abs_polynomial_residual_2",
            ):
                self.assertIsNone(k2_summary[field], f"{sample_name} k2 {field}")
            flags = ca["flags_draw_summary"]
            self.assertFalse(flags["defined"])
            self.assertEqual(flags["reason"], reason)
            self.assertEqual(flags["draw_count"], 9999)
            self.assertIsNone(flags["constant_series_draw_counts"])
            self.assertIsNone(flags["near_degenerate_series_draw_counts"])
            self.assertIsNone(flags["near_degenerate_correlation_draw_counts"])

        primary_reason = str(
            parsed["e2"]["primary_21"]["C0"]["availability"]["reason"]
        )
        all_reason = str(
            parsed["e2"]["all_eligible_74"]["C0"]["availability"]["reason"]
        )
        for sample_name, reason in (
            ("primary_21", primary_reason),
            ("all_eligible_74", all_reason),
        ):
            omissions = parsed["loo"]["samples"][sample_name]["omissions"]
            self.assertEqual(len(omissions), 21 if sample_name == "primary_21" else 74)
            for cpa, omission in omissions.items():
                self.assertIn(
                    "e2",
                    omission,
                    f"compact LOO omission e2 missing for {sample_name}/{cpa}",
                )
                e2_c0 = omission["e2"]["C0"]
                self.assertEqual(
                    set(e2_c0),
                    {
                        "defined",
                        "reason",
                        "D",
                        "D_squared",
                        "max_relative_deviation",
                        "correlations",
                        "k2",
                        "regressions",
                    },
                    f"{sample_name}/{cpa} compact e2 keys",
                )
                self.assertFalse(e2_c0["defined"], cpa)
                self.assertEqual(e2_c0["reason"], reason, cpa)
                for field in ("D", "D_squared", "max_relative_deviation"):
                    self.assertIsNone(e2_c0[field], f"{sample_name}/{cpa} e2 {field}")
                self.assertEqual(
                    set(e2_c0["correlations"]),
                    {"raw_level", "raw_log", "adjusted_level", "adjusted_log"},
                    f"{sample_name}/{cpa} e2 correlations keys",
                )
                for value in e2_c0["correlations"].values():
                    self.assertIsNone(value, f"{sample_name}/{cpa} e2 corr")
                self.assertEqual(
                    set(e2_c0["k2"]), {"applicable", "holds", "rhs"}, cpa
                )
                for value in e2_c0["k2"].values():
                    self.assertIsNone(value, f"{sample_name}/{cpa} e2 k2")
                self.assertEqual(
                    set(e2_c0["regressions"]),
                    {
                        "main_log_price_on_log_value_log_cost",
                        "adjusted_margin_log_ratio",
                    },
                    f"{sample_name}/{cpa} e2 regressions keys",
                )
                for reg in e2_c0["regressions"].values():
                    self.assertEqual(set(reg), {"rank", "reason"}, cpa)
                    self.assertIsNone(reg["rank"], cpa)
                    self.assertEqual(reg["reason"], reason, cpa)

                c0 = omission["control_a"]["C0"]
                expected_compact_a_keys = {
                    "defined",
                    "reason",
                    "p_A",
                    "p_A_le_0_05",
                    "D",
                    "raw_level",
                    "raw_log",
                    "raw_survives_A",
                    "survives_A_raw_level",
                    "survives_A_raw_log",
                }
                self.assertEqual(
                    set(c0), expected_compact_a_keys, f"{sample_name}/{cpa} compact control_a keys"
                )
                self.assertFalse(c0["defined"], cpa)
                self.assertEqual(c0["reason"], reason, cpa)
                for field in (
                    "p_A",
                    "p_A_le_0_05",
                    "raw_survives_A",
                    "survives_A_raw_level",
                    "survives_A_raw_log",
                ):
                    self.assertIsNone(c0[field], f"{sample_name}/{cpa} control_a {field}")
                self.assertEqual(
                    set(c0["D"]),
                    {
                        "observed",
                        "null_median",
                        "p_value",
                        "quantiles",
                        "median_gap",
                        "close_fraction",
                    },
                    f"{sample_name}/{cpa} compact control_a D keys",
                )
                for field in (
                    "observed",
                    "null_median",
                    "p_value",
                    "median_gap",
                    "close_fraction",
                ):
                    self.assertIsNone(c0["D"][field], f"{sample_name}/{cpa} D {field}")
                for qkey in ("2.5", "50", "97.5"):
                    self.assertIsNone(c0["D"]["quantiles"][qkey], f"{sample_name}/{cpa} D q {qkey}")
                for raw_key, survival_key in (
                    ("raw_level", "survives_A_raw_level"),
                    ("raw_log", "survives_A_raw_log"),
                ):
                    block = c0[raw_key]
                    self.assertEqual(
                        set(block),
                        {
                            "observed",
                            "null_median",
                            "quantiles",
                            "null_substantial",
                            "observed_within_null_bulk",
                            survival_key,
                        },
                        f"{sample_name}/{cpa} compact control_a {raw_key} keys",
                    )
                    for field in (
                        "observed",
                        "null_median",
                        "null_substantial",
                        "observed_within_null_bulk",
                        survival_key,
                    ):
                        self.assertIsNone(block[field], f"{sample_name}/{cpa} {raw_key} {field}")
                    for qkey in ("2.5", "50", "97.5"):
                        self.assertIsNone(
                            block["quantiles"][qkey],
                            f"{sample_name}/{cpa} {raw_key} q {qkey}",
                        )

                for cost_name in ("C_tax", "C_imp"):
                    unaffected_e2 = omission["e2"][cost_name]
                    self.assertEqual(
                        set(unaffected_e2),
                        {
                            "defined",
                            "reason",
                            "D",
                            "D_squared",
                            "max_relative_deviation",
                            "correlations",
                            "k2",
                            "regressions",
                        },
                        f"{sample_name}/{cpa}/{cost_name} compact e2 keys",
                    )
                    self.assertTrue(unaffected_e2["defined"], f"{sample_name}/{cpa}/{cost_name}")
                    self.assertIsNone(unaffected_e2["reason"], f"{sample_name}/{cpa}/{cost_name}")
                    for field in ("D", "D_squared", "max_relative_deviation"):
                        self.assertIsInstance(
                            unaffected_e2[field],
                            float,
                            f"{sample_name}/{cpa}/{cost_name} e2 {field}",
                        )
                    for corr_name in ("raw_level", "raw_log", "adjusted_level", "adjusted_log"):
                        self.assertIsInstance(
                            unaffected_e2["correlations"][corr_name],
                            float,
                            f"{sample_name}/{cpa}/{cost_name} corr {corr_name}",
                        )
                    self.assertEqual(set(unaffected_e2["k2"]), {"applicable", "holds", "rhs"})
                    self.assertIsInstance(unaffected_e2["k2"]["applicable"], bool)
                    for reg in unaffected_e2["regressions"].values():
                        self.assertIn("rank", reg)
                        self.assertIsInstance(reg["rank"], int)
                    unaffected = omission["control_a"][cost_name]
                    self.assertEqual(
                        set(unaffected), expected_compact_a_keys,
                        f"{sample_name}/{cpa}/{cost_name} compact control_a keys",
                    )
                    self.assertTrue(unaffected["defined"])
                    self.assertIsNone(unaffected["reason"])
                    self.assertIsInstance(unaffected["p_A"], float)
                    self.assertIsInstance(unaffected["p_A_le_0_05"], bool)
                    self.assertEqual(
                        set(unaffected["D"]),
                        {
                            "observed",
                            "null_median",
                            "p_value",
                            "quantiles",
                            "median_gap",
                            "close_fraction",
                        },
                    )
                    for field in (
                        "observed",
                        "null_median",
                        "p_value",
                        "median_gap",
                        "close_fraction",
                    ):
                        self.assertIsInstance(
                            unaffected["D"][field],
                            float,
                            f"{sample_name}/{cpa}/{cost_name} D {field}",
                        )
                    for qkey in ("2.5", "50", "97.5"):
                        self.assertIsInstance(unaffected["D"]["quantiles"][qkey], float)
                    for raw_key, survival_key in (
                        ("raw_level", "survives_A_raw_level"),
                        ("raw_log", "survives_A_raw_log"),
                    ):
                        block = unaffected[raw_key]
                        self.assertEqual(
                            set(block),
                            {
                                "observed",
                                "null_median",
                                "quantiles",
                                "null_substantial",
                                "observed_within_null_bulk",
                                survival_key,
                            },
                        )
                        self.assertIsInstance(block["observed"], float)
                        self.assertIsInstance(block["null_median"], float)
                        self.assertIsInstance(block["null_substantial"], bool)
                        self.assertIsInstance(block["observed_within_null_bulk"], bool)
                        self.assertIsInstance(block[survival_key], bool)
                        for qkey in ("2.5", "50", "97.5"):
                            self.assertIsInstance(block["quantiles"][qkey], float)
                    self.assertIsInstance(unaffected["raw_survives_A"], bool)
                    self.assertIsInstance(unaffected["survives_A_raw_level"], bool)
                    self.assertIsInstance(unaffected["survives_A_raw_log"], bool)

                self.assertEqual(
                    set(omission["control_b"]),
                    {"within_stratum_primary", "unrestricted_74"},
                    cpa,
                )
                for family in FAMILIES:
                    family_block = omission["control_b"][family]
                    self.assertEqual(
                        set(family_block),
                        {"direct_dispersion", "G", "I", "I_plus_A_T"},
                        f"{sample_name}/{cpa}/{family} compact control_b keys",
                    )
                    direct = family_block["direct_dispersion"]
                    self.assertEqual(
                        set(direct),
                        {"observed", "null_median", "quantiles"},
                        f"{sample_name}/{cpa}/{family} direct dispersion keys",
                    )
                    self.assertIsInstance(direct["observed"], float)
                    self.assertIsInstance(direct["null_median"], float)
                    for qkey in ("2.5", "50", "97.5"):
                        self.assertIsInstance(direct["quantiles"][qkey], float)
                    for matrix_name in ("G", "I", "I_plus_A_T"):
                        matrix_block = family_block[matrix_name]
                        self.assertEqual(
                            set(matrix_block),
                            {"D"},
                            f"{sample_name}/{cpa}/{family}/{matrix_name} compact keys",
                        )
                        block = matrix_block["D"]
                        self.assertEqual(
                            set(block),
                            {
                                "observed",
                                "p_value",
                                "null_median",
                                "quantiles",
                                "median_gap",
                                "close_fraction",
                            },
                            f"{sample_name}/{cpa}/{family}/{matrix_name} D keys",
                        )
                        for field in (
                            "observed",
                            "p_value",
                            "null_median",
                            "median_gap",
                            "close_fraction",
                        ):
                            self.assertIsInstance(
                                block[field],
                                float,
                                f"{sample_name}/{cpa}/{family}/{matrix_name} {field}",
                            )
                        for qkey in ("2.5", "50", "97.5"):
                            self.assertIsInstance(block["quantiles"][qkey], float)
                cb_classification = omission["control_b_classification"]
                for field in (
                    "p_B",
                    "p_B_le_0_05",
                    "D_obs_G",
                    "unrestricted_D_median",
                    "unrestricted_same_direction",
                    "trigger",
                ):
                    self.assertIn(
                        field,
                        cb_classification,
                        f"{sample_name}/{cpa} control_b_classification {field}",
                    )
                self.assertIsInstance(cb_classification["p_B"], float)
                self.assertIsInstance(cb_classification["trigger"], bool)

    def test_unaffected_panels_and_interpretation(self) -> None:
        self.assert_output_ready()
        assert self.scorecard is not None
        assert self.report is not None
        self._assert_compact_schema(self.scorecard)
        baseline = self.baseline
        for sample_name in SAMPLES:
            for cost_name in ("C_tax", "C_imp"):
                generated_e2 = self.scorecard["e2"][sample_name][cost_name]
                baseline_e2 = baseline["e2"][sample_name][cost_name]
                self.assertTrue(
                    generated_e2["availability"]["all_scored_denominators_positive"],
                    f"{sample_name}/{cost_name}",
                )
                self.assertEqual(generated_e2["availability"]["unavailable_codes"], [])
                for key in ("S_x", "S_y", "S_e", "B_xy", "B_ye"):
                    self.assert_close_value(
                        float(generated_e2["sums"][key]),
                        float(baseline_e2["sums"][key]),
                        f"{sample_name}/{cost_name} {key}",
                    )
                for corr_name in (
                    "raw_level",
                    "raw_log",
                    "adjusted_level",
                    "adjusted_log",
                ):
                    self.assert_close_value(
                        float(
                            generated_e2["correlations"][corr_name]["value"]
                        ),
                        float(
                            baseline_e2["correlations"][corr_name]["value"]
                        ),
                        f"{sample_name}/{cost_name} {corr_name}",
                    )
                self.assert_close_value(
                    float(generated_e2["dispersion"]["D"]),
                    float(baseline_e2["dispersion"]["D"]),
                    f"{sample_name}/{cost_name} D",
                )
                self.assertEqual(
                    generated_e2["k2"]["applicable"],
                    baseline_e2["k2"]["applicable"],
                )
                for reg_key in (
                    "main_log_price_on_log_value_log_cost",
                    "adjusted_margin_log_ratio",
                ):
                    generated_reg = generated_e2["regressions"][reg_key]
                    baseline_reg = baseline_e2["regressions"][reg_key]
                    self.assertEqual(generated_reg["rank"], baseline_reg["rank"])
                    if baseline_reg["coefficients"] is not None:
                        for name, value in baseline_reg["coefficients"].items():
                            self.assert_close_value(
                                float(generated_reg["coefficients"][name]),
                                float(value),
                                f"{sample_name}/{cost_name} {reg_key} {name}",
                            )
                generated_a = self.scorecard["control_a"][sample_name][cost_name]
                baseline_a = baseline["control_a"][sample_name][cost_name]
                self.assertTrue(generated_a.get("defined", True))
                self.assert_close_value(
                    float(generated_a["primary_D_test"]["p_value"]),
                    float(baseline_a["primary_D_test"]["p_value"]),
                    f"{sample_name}/{cost_name} p_A",
                )
                for stat_name in (
                    "raw_level_correlation",
                    "raw_log_correlation",
                    "adjusted_level_correlation",
                    "adjusted_log_correlation",
                ):
                    self.assert_close_value(
                        float(
                            generated_a["statistics"][stat_name][
                                "null_median"
                            ]
                        ),
                        float(
                            baseline_a["statistics"][stat_name][
                                "null_median"
                            ]
                        ),
                        f"{sample_name}/{cost_name} {stat_name}",
                    )
                for omission_code in baseline["loo"]["samples"][sample_name]["omissions"]:
                    generated_omission = self.scorecard["loo"]["samples"][
                        sample_name
                    ]["omissions"][omission_code]
                    baseline_omission = baseline["loo"]["samples"][
                        sample_name
                    ]["omissions"][omission_code]
                    self.assert_close_value(
                        float(generated_omission["control_a"][cost_name]["p_A"]),
                        float(baseline_omission["control_a"][cost_name]["p_A"]),
                        f"{sample_name}/{omission_code}/{cost_name} LOO p_A",
                    )
                    self.assertTrue(
                        generated_omission["e2"][cost_name]["defined"],
                        f"{sample_name}/{omission_code}/{cost_name} LOO e2 defined",
                    )
                    self.assert_close_value(
                        float(generated_omission["e2"][cost_name]["D"]),
                        float(baseline_omission["e2"][cost_name]["D"]),
                        f"{sample_name}/{omission_code}/{cost_name} LOO e2 D",
                    )
            generated_b = self.scorecard["control_b"]["samples"][sample_name]
            baseline_b = baseline["control_b"]["samples"][sample_name]
            for field in (
                "p_B",
                "p_B_le_0_05",
                "B_unusual",
                "D_obs_G",
                "unrestricted_D_median",
                "unrestricted_same_direction",
                "trigger",
            ):
                generated_value = generated_b["classification"][field]
                baseline_value = baseline_b["classification"][field]
                if isinstance(baseline_value, bool):
                    self.assertEqual(
                        generated_value,
                        baseline_value,
                        f"{sample_name} control B {field}",
                    )
                else:
                    self.assert_close_value(
                        float(generated_value),
                        float(baseline_value),
                        f"{sample_name} control B {field}",
                    )
            for family in FAMILIES:
                for matrix_name in ("G", "I", "I_plus_A_T"):
                    generated_d = generated_b[family][matrix_name]["D"]
                    baseline_d = baseline_b[family][matrix_name]["D"]
                    self.assert_close_value(
                        float(generated_d["observed"]),
                        float(baseline_d["observed"]),
                        f"{sample_name}/{family}/{matrix_name} observed",
                    )
                    self.assert_close_value(
                        float(generated_d["p_value"]),
                        float(baseline_d["p_value"]),
                        f"{sample_name}/{family}/{matrix_name} p",
                    )
        overlap_generated = self.scorecard["network_overlap"]["matrices"]["G"][
            "row_sets"
        ]["primary_21"]
        overlap_baseline = baseline["network_overlap"]["matrices"]["G"][
            "row_sets"
        ]["primary_21"]
        self.assert_close_value(
            float(overlap_generated["tau"]),
            float(overlap_baseline["tau"]),
            "overlap tau",
        )
        self.assertEqual(
            overlap_generated["least_overlapping_pair"],
            overlap_baseline["least_overlapping_pair"],
        )

        interpretation = self.scorecard["interpretation"]
        rows = {row["id"]: row for row in interpretation["rows"]}
        primary_reason = str(
            self.scorecard["e2"]["primary_21"]["C0"]["availability"]["reason"]
        )
        classif = interpretation["classification"]
        self.assertIsNone(classif["p_A"])
        self.assertIsNone(classif["p_A_le_0_05"])
        self.assertIsNone(classif["adjusted_ordinary"])
        self.assertIsNone(classif["raw_survives_A"])
        for key in (
            "p_A_reason",
            "p_A_le_0_05_reason",
            "adjusted_ordinary_reason",
            "raw_survives_A_reason",
        ):
            self.assertEqual(classif[key], primary_reason, key)
        for row_id in ("R1", "R3", "R4"):
            self.assertIsNone(rows[row_id]["applicable"], row_id)
            self.assertEqual(
                rows[row_id]["undefined_reason"], primary_reason, row_id
            )
        self.assertIsNone(rows["R5"]["applicable"])
        self.assertTrue(rows["R5"]["undefined_reason"])
        self.assertIsInstance(rows["R2"]["applicable"], bool)
        baseline_rows = {
            row["id"]: row for row in baseline["interpretation"]["rows"]
        }
        self.assertEqual(
            rows["R2"]["applicable"],
            baseline_rows["R2"]["applicable"],
            "R2 depends on control B and remains defined",
        )
        self.assertTrue(
            interpretation["switch_details"].get("comparisons_undefined", False)
        )
        self.assertIn(
            "undefined_comparisons", interpretation["switch_details"]
        )
        self.assertTrue(
            interpretation["switch_details"]["undefined_comparisons"]
        )
        for item in interpretation["switch_details"]["undefined_comparisons"]:
            self.assertIn("undefined", str(item["reason"]))
        expected_applicable = [
            row["id"]
            for row in interpretation["rows"]
            if row["applicable"] is True
        ]
        self.assertEqual(interpretation["applicable_rows"], expected_applicable)
        self.assertIn("## Unavailable denominator observations", self.report)
        self.assertIn(self.target_code, self.report)
        self.assertIn("nonpositive", self.report)
        self.assertIn("C0", self.report)
        self.assertIn("undefined", self.report)
        self.assertNotIn("NaN", self.report)
        self.assertNotIn("Infinity", self.report)


if __name__ == "__main__":
    unittest.main()
