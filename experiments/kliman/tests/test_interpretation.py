"""Interpretation rows, adverse results, switch detection and 5% trigger.

The test runs the diagnostic with --output-dir into a temporary directory,
binds every interpretation row to the handoff table text and to recomputed
criteria from the generated scorecard, recomputes specification switches from
stored booleans across cost conventions and omissions, and checks the trigger
components.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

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
TOL = 1e-12

EXPECTED_ROWS = (
    (
        "R1",
        "Raw correlation survives A while the adjusted pairing is ordinary",
        "Size and the observed distribution of margins can reproduce the headline result.",
    ),
    (
        "R2",
        "Labour is ordinary under B and many draws become close after propagation",
        "The network is a plausible contributor to low dispersion. Quantify the extent.",
    ),
    (
        "R3",
        "Labour is unusual under B but ordinary under A",
        "Its network position is informative even though matching cost-adjusted margins adds little.",
    ),
    (
        "R4",
        "Labour is unusual under both",
        "Replicate with physical quantities, imported inputs and independent resource alternatives before inferring special status.",
    ),
    (
        "R5",
        "Conclusions switch with cost convention or one omitted product",
        "Report the conditioning variable or influential sector and limit the claim.",
    ),
)
WARNINGS = (
    "Percentile ranks are conditional diagnostics unless exchangeability is defended.",
    "The 5% rule is a project decision and is not a causal mechanism.",
    "The Austrian diagnostic is not a replication of Kliman's US definitions, data period, exclusions or specifications.",
)


def close(lhs: float, rhs: float, tol: float = TOL) -> bool:
    return abs(lhs - rhs) <= tol * max(1.0, abs(lhs), abs(rhs))


def corr(a: np.ndarray, b: np.ndarray) -> float:
    ca = a - float(np.mean(a))
    cb = b - float(np.mean(b))
    return float(np.sum(ca * cb)) / math.sqrt(
        float(np.sum(ca * ca)) * float(np.sum(cb * cb))
    )


class InterpretationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tables = kl_tables.load_tables()
        cls.validation = kl_tables.load_validation_report()
        cls.codes = tuple(str(code) for code in cls.tables.codes)
        cls.p_all = np.asarray(cls.tables.P_euros, dtype=float)
        cls.h_embodied = np.asarray(cls.tables.H, dtype=float)
        primary_codes = list(cls.validation["samples"]["primary_21"])
        cls.primary_idx = np.asarray(
            [cls.codes.index(code) for code in primary_codes], dtype=int
        )
        cls.alpha = float(np.sum(cls.p_all[cls.primary_idx])) / float(
            np.sum(cls.h_embodied[cls.primary_idx])
        )
        cls.v_all = cls.alpha * cls.h_embodied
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
            cls.report = (cls.output_dir / "report.md").read_text(
                encoding="utf-8"
            )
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

    def _a_bools(
        self, sample_name: str, cost_name: str
    ) -> dict[str, bool]:
        assert self.scorecard is not None
        panel = self.scorecard["control_a"][sample_name][cost_name]
        p_a = float(panel["primary_D_test"]["p_value"])
        raw = panel["raw_survival"]
        return {
            "p_A_le_0_05": bool(p_a <= 0.05),
            "raw_survives_A": bool(raw["raw_survives_A"]),
            "survives_A_raw_level": bool(
                raw["raw_level"]["survives_A_raw_level"]
            ),
            "survives_A_raw_log": bool(raw["raw_log"]["survives_A_raw_log"]),
        }

    def _b_bools(self, sample_name: str) -> dict[str, bool]:
        assert self.scorecard is not None
        classification = self.scorecard["control_b"]["samples"][sample_name][
            "classification"
        ]
        p_b = float(classification["p_B"])
        return {
            "p_B_le_0_05": bool(p_b <= 0.05),
            "trigger": bool(classification["trigger"]),
        }

    def test_interpretation_trigger_and_switches(self) -> None:
        self.assert_output_ready()
        assert self.scorecard is not None
        assert self.report is not None
        interpretation = self.scorecard["interpretation"]
        rows = interpretation["rows"]
        self.assertEqual(
            [row["id"] for row in rows],
            [row_id for row_id, _, _ in EXPECTED_ROWS],
        )
        for row, (row_id, finding, interpretation_text) in zip(
            rows, EXPECTED_ROWS
        ):
            self.assertEqual(row["id"], row_id)
            self.assertEqual(row["finding"], finding, f"{row_id} finding")
            self.assertEqual(
                row["interpretation"],
                interpretation_text,
                f"{row_id} interpretation",
            )
        report_lines = self.report.splitlines()
        self.assertIn("### All interpretation rows (applicable and adverse)", report_lines)

        e2_primary = self.scorecard["e2"]["primary_21"]["C0"]
        control_a_primary = self.scorecard["control_a"]["primary_21"]["C0"]
        p_primary = self.p_all[self.primary_idx]
        v_primary = self.v_all[self.primary_idx]
        observed_raw_level = corr(p_primary, v_primary)
        observed_raw_log = corr(np.log(p_primary), np.log(v_primary))
        self.assert_close_value(
            float(e2_primary["correlations"]["raw_level"]["value"]),
            observed_raw_level,
            "stored raw level correlation",
        )
        self.assert_close_value(
            float(e2_primary["correlations"]["raw_log"]["value"]),
            observed_raw_log,
            "stored raw log correlation",
        )
        level_null = control_a_primary["statistics"]["raw_level_correlation"]
        log_null = control_a_primary["statistics"]["raw_log_correlation"]
        for observed, null_summary, label in (
            (observed_raw_level, level_null, "raw level"),
            (observed_raw_log, log_null, "raw log"),
        ):
            q_low = float(null_summary["quantiles"]["2.5"])
            q_high = float(null_summary["quantiles"]["97.5"])
            substantial = bool(float(null_summary["null_median"]) >= 0.5)
            within = bool(q_low <= observed <= q_high)
            stored = control_a_primary["raw_survival"][
                "raw_level" if label == "raw level" else "raw_log"
            ]
            self.assertEqual(
                stored["null_substantial"], substantial, f"{label} null_substantial"
            )
            self.assertEqual(
                stored["observed_within_null_bulk"],
                within,
                f"{label} within bulk",
            )
            self.assertEqual(
                stored["survives_A_raw_level" if label == "raw level" else "survives_A_raw_log"],
                bool(substantial and within),
                f"{label} survives",
            )
        level_survives = bool(
            float(level_null["null_median"]) >= 0.5
            and float(level_null["quantiles"]["2.5"])
            <= observed_raw_level
            <= float(level_null["quantiles"]["97.5"])
        )
        log_survives = bool(
            float(log_null["null_median"]) >= 0.5
            and float(log_null["quantiles"]["2.5"])
            <= observed_raw_log
            <= float(log_null["quantiles"]["97.5"])
        )
        raw_survives_a = bool(level_survives and log_survives)
        p_a = float(control_a_primary["primary_D_test"]["p_value"])
        adjusted_ordinary = bool(p_a > 0.05)
        self.assertEqual(
            control_a_primary["raw_survival"]["raw_survives_A"],
            raw_survives_a,
        )
        p_b = float(
            self.scorecard["control_b"]["samples"]["primary_21"][
                "classification"
            ]["p_B"]
        )
        within_g = self.scorecard["control_b"]["samples"]["primary_21"][
            "within_stratum_primary"
        ]["G"]
        self.assert_close_value(
            p_b, float(within_g["D"]["p_value"]), "p_B from D test"
        )
        b_unusual = bool(p_b <= 0.05)
        close_fraction = float(within_g["D"]["close_fraction"])
        self.assert_close_value(
            close_fraction,
            float(within_g["D"]["count_le_observed"]) / 9999.0,
            "close fraction from count",
        )
        many_draws_close = bool(close_fraction >= 0.5)
        many_block = interpretation["classification"]["many_draws_close"]
        self.assertEqual(
            many_block["close_fraction_threshold"], 0.5
        )
        self.assert_close_value(
            float(many_block["close_fraction"]),
            close_fraction,
            "many draws close_fraction",
        )
        self.assertEqual(
            many_block["many_draws_close"],
            many_draws_close,
        )
        self.assert_close_value(
            float(many_block["median_gap"]),
            float(within_g["D"]["median_gap"]),
            "many draws median_gap",
        )
        for qkey in ("2.5", "50", "97.5"):
            self.assert_close_value(
                float(many_block["null_quantiles"][qkey]),
                float(within_g["D"]["quantiles"][qkey]),
                f"many draws null quantile {qkey}",
            )
        self.assertEqual(
            many_block["propagation_reduction_count"],
            int(many_block["propagation_reduction_count"]),
        )
        self.assertGreaterEqual(
            int(many_block["propagation_reduction_count"]), 0
        )
        self.assertLessEqual(
            int(many_block["propagation_reduction_count"]), 9999
        )
        self.assert_close_value(
            float(many_block["propagation_reduction_fraction"]),
            float(many_block["propagation_reduction_count"]) / 9999.0,
            "propagation reduction fraction",
        )
        self.assertIn("propagation_reduction_formula", many_block)
        for subkey in (
            "sd_log_b_minus_D_G_star",
            "D_I_star_minus_D_G_star",
        ):
            sub = many_block[subkey]
            self.assertIn("median", sub)
            self.assertTrue(math.isfinite(float(sub["median"])))
            q = sub["quantiles"]
            self.assertLessEqual(float(q["2.5"]), float(q["50"]))
            self.assertLessEqual(float(q["50"]), float(q["97.5"]))

        def cost_switches() -> list[dict[str, object]]:
            switches: list[dict[str, object]] = []
            for sample_name in SAMPLES:
                per_cost = {
                    cost_name: self._a_bools(sample_name, cost_name)
                    for cost_name in COSTS
                }
                for variable in (
                    "p_A_le_0_05",
                    "raw_survives_A",
                    "survives_A_raw_level",
                    "survives_A_raw_log",
                ):
                    values_by_cost = {
                        cost_name: per_cost[cost_name][variable]
                        for cost_name in COSTS
                    }
                    if len(set(values_by_cost.values())) > 1:
                        switches.append(
                            {
                                "sample": sample_name,
                                "variable": variable,
                                "values_by_cost": values_by_cost,
                            }
                        )
            return switches

        def omission_switches() -> list[dict[str, object]]:
            switches: list[dict[str, object]] = []
            loo_samples = self.scorecard["loo"]["samples"]
            for sample_name in SAMPLES:
                baseline_a = {
                    cost_name: self._a_bools(sample_name, cost_name)
                    for cost_name in COSTS
                }
                baseline_b = self._b_bools(sample_name)
                omissions = loo_samples[sample_name]["omissions"]
                ordered = sorted(
                    omissions,
                    key=lambda code: int(omissions[code]["sample_index_table"]),
                )
                for cpa in ordered:
                    omission = omissions[cpa]
                    for cost_name in COSTS:
                        current = omission["control_a"][cost_name]
                        required_compact = {
                            "defined",
                            "reason",
                            "p_A",
                            "p_A_le_0_05",
                            "raw_survives_A",
                            "survives_A_raw_level",
                            "survives_A_raw_log",
                            "D",
                            "raw_level",
                            "raw_log",
                        }
                        self.assertTrue(
                            required_compact.issubset(set(current)),
                            f"compact LOO control_a fields missing for {sample_name}/{cpa}/{cost_name}",
                        )
                        self.assertTrue(
                            current["defined"],
                            f"compact LOO control_a defined for {sample_name}/{cpa}/{cost_name}",
                        )
                        for variable in (
                            "p_A_le_0_05",
                            "raw_survives_A",
                            "survives_A_raw_level",
                            "survives_A_raw_log",
                        ):
                            current_value = bool(current[variable])
                            base_value = baseline_a[cost_name][variable]
                            if current_value != base_value:
                                switches.append(
                                    {
                                        "sample": sample_name,
                                        "cost_convention": cost_name,
                                        "omitted_cpa": cpa,
                                        "variable": variable,
                                        "baseline_value": base_value,
                                        "omitted_value": current_value,
                                        "classification_group": "control_a",
                                    }
                                )
                    current_b = omission["control_b_classification"]
                    for variable in ("p_B_le_0_05", "trigger"):
                        current_value = bool(current_b[variable])
                        base_value = baseline_b[variable]
                        if current_value != base_value:
                            switches.append(
                                {
                                    "sample": sample_name,
                                    "cost_convention": "not_cost_dependent",
                                    "omitted_cpa": cpa,
                                    "variable": variable,
                                    "baseline_value": base_value,
                                    "omitted_value": current_value,
                                    "classification_group": "control_b",
                                }
                            )
            return switches

        computed_cost_switches = cost_switches()
        computed_omission_switches = omission_switches()
        computed_influential = sorted(
            {item["omitted_cpa"] for item in computed_omission_switches}
        )
        computed_changing = sorted(
            {item["variable"] for item in computed_cost_switches}
            | {item["variable"] for item in computed_omission_switches}
        )
        any_switch = bool(
            computed_cost_switches or computed_omission_switches
        )
        switch_details = interpretation["switch_details"]
        stored_cost_switches = switch_details["cost_convention_switches"]
        self.assertEqual(
            len(stored_cost_switches), len(computed_cost_switches)
        )
        for stored_item in stored_cost_switches:
            self.assertEqual(
                stored_item["values_by_cost"],
                next(
                    item["values_by_cost"]
                    for item in computed_cost_switches
                    if item["sample"] == stored_item["sample"]
                    and item["variable"] == stored_item["variable"]
                ),
            )
        stored_omission_switches = switch_details["omission_switches"]
        self.assertEqual(
            len(stored_omission_switches),
            len(computed_omission_switches),
        )
        computed_omission_set = {
            (
                item["sample"],
                item["cost_convention"],
                item["omitted_cpa"],
                item["variable"],
                item["baseline_value"],
                item["omitted_value"],
                item["classification_group"],
            )
            for item in computed_omission_switches
        }
        stored_omission_set = {
            (
                item["sample"],
                item["cost_convention"],
                item["omitted_cpa"],
                item["variable"],
                item["baseline_value"],
                item["omitted_value"],
                item["classification_group"],
            )
            for item in stored_omission_switches
        }
        self.assertEqual(stored_omission_set, computed_omission_set)
        self.assertEqual(
            switch_details["influential_omissions"], computed_influential
        )
        self.assertEqual(
            switch_details["changing_variables"], computed_changing
        )
        self.assertEqual(
            switch_details["any_switch"], any_switch
        )
        self.assertEqual(
            switch_details["cost_convention_switch_exists"],
            bool(computed_cost_switches),
        )
        self.assertEqual(
            switch_details["omission_switch_exists"],
            bool(computed_omission_switches),
        )
        self.assertEqual(
            len(stored_omission_switches),
            len(computed_omission_switches),
        )
        self.assertEqual(
            switch_details["baseline_control_b"]["primary_21"],
            self._b_bools("primary_21"),
        )
        for sample_name in SAMPLES:
            for cost_name in COSTS:
                self.assertEqual(
                    switch_details["baseline_control_a"][sample_name][cost_name],
                    self._a_bools(sample_name, cost_name),
                )

        expected_applicable = {
            "R1": bool(raw_survives_a and adjusted_ordinary),
            "R2": bool((not b_unusual) and many_draws_close),
            "R3": bool(b_unusual and adjusted_ordinary),
            "R4": bool(b_unusual and (not adjusted_ordinary)),
            "R5": any_switch,
        }
        stored_rows = {row["id"]: row for row in rows}
        for row_id in ("R1", "R2", "R3", "R4", "R5"):
            self.assertEqual(
                stored_rows[row_id]["applicable"],
                expected_applicable[row_id],
                f"{row_id} applicable",
            )
        self.assertTrue(expected_applicable["R5"])
        self.assertTrue(stored_rows["R5"]["applicable"])
        self.assertTrue(
            any(
                item["variable"] == "trigger"
                for item in stored_omission_switches
            ),
            "R5 switch details include trigger",
        )
        expected_applicable_rows = [
            row_id
            for row_id, _, _ in EXPECTED_ROWS
            if expected_applicable[row_id]
        ]
        self.assertEqual(
            interpretation["applicable_rows"],
            expected_applicable_rows,
        )
        self.assertEqual(
            stored_rows["R1"]["conditions"]["raw_survives_A"],
            raw_survives_a,
        )
        self.assertEqual(
            stored_rows["R1"]["conditions"]["adjusted_ordinary"],
            adjusted_ordinary,
        )
        self.assert_close_value(
            float(stored_rows["R1"]["conditions"]["p_A"]), p_a, "R1 p_A"
        )
        self.assertEqual(
            stored_rows["R1"]["conditions"]["p_A_gt_0_05"],
            adjusted_ordinary,
        )
        self.assertEqual(
            stored_rows["R2"]["conditions"]["B_unusual"], b_unusual
        )
        self.assertEqual(
            stored_rows["R2"]["conditions"]["many_draws_close"],
            many_draws_close,
        )
        self.assert_close_value(
            float(stored_rows["R2"]["conditions"]["close_fraction"]),
            close_fraction,
            "R2 close_fraction",
        )
        self.assert_close_value(
            float(stored_rows["R2"]["conditions"]["median_gap"]),
            float(within_g["D"]["median_gap"]),
            "R2 median_gap",
        )
        for row_id in ("R3", "R4"):
            self.assertEqual(
                stored_rows[row_id]["conditions"]["B_unusual"], b_unusual
            )
            self.assertEqual(
                stored_rows[row_id]["conditions"]["adjusted_ordinary"],
                adjusted_ordinary,
            )
        r5_conditions = stored_rows["R5"]["conditions"]
        self.assertEqual(
            r5_conditions["any_cost_convention_switch"],
            bool(computed_cost_switches),
        )
        self.assertEqual(
            r5_conditions["any_omission_switch"],
            bool(computed_omission_switches),
        )
        self.assertEqual(
            r5_conditions["changing_variables"], computed_changing
        )
        self.assertEqual(
            r5_conditions["influential_omissions"], computed_influential
        )
        for row_id, finding, interpretation_text in EXPECTED_ROWS:
            expected_line = (
                f"| {row_id} | {finding} | "
                f"{str(bool(expected_applicable[row_id])).lower()} | "
                f"{interpretation_text} |"
            )
            self.assertIn(
                expected_line,
                report_lines,
                f"report row {row_id} line",
            )
        self.assertIn(
            "Applicable rows: ["
            + ", ".join(expected_applicable_rows)
            + "]",
            report_lines,
        )
        self.assertTrue(
            any(row["applicable"] is False for row in rows),
            "adverse non-applicable rows are present and reported",
        )
        self.assertEqual(interpretation["warnings"], list(WARNINGS))
        for warning in WARNINGS:
            self.assertIn(warning, self.report)

        trigger_block = interpretation["classification"]["trigger"]
        self.assertEqual(trigger_block["p_B_le_0_05"], b_unusual)
        d_obs_g = float(
            self.scorecard["control_b"]["samples"]["primary_21"][
                "classification"
            ]["D_obs_G"]
        )
        unrestricted_g = self.scorecard["control_b"]["samples"]["primary_21"][
            "unrestricted_74"
        ]["G"]["D"]
        unrestricted_median = float(unrestricted_g["null_median"])
        same_direction = bool(d_obs_g < unrestricted_median)
        expected_trigger = bool(b_unusual and same_direction)
        self.assertEqual(
            trigger_block["unrestricted_same_direction"], same_direction
        )
        self.assertEqual(trigger_block["trigger"], expected_trigger)
        primary_b_class = self.scorecard["control_b"]["samples"]["primary_21"][
            "classification"
        ]
        self.assertEqual(
            primary_b_class["trigger"], expected_trigger, "control B trigger"
        )
        self.assertEqual(
            primary_b_class["p_B_le_0_05"], b_unusual, "control B p_B threshold"
        )
        self.assertEqual(
            primary_b_class["unrestricted_same_direction"],
            same_direction,
            "control B direction",
        )
        classification = interpretation["classification"]
        self.assertEqual(classification["p_B"], p_b)
        self.assertEqual(classification["p_B_le_0_05"], b_unusual)
        self.assertEqual(classification["B_unusual"], b_unusual)
        self.assertEqual(classification["adjusted_ordinary"], adjusted_ordinary)
        self.assertEqual(classification["p_A"], p_a)
        self.assertEqual(classification["p_A_le_0_05"], not adjusted_ordinary)
        self.assertEqual(classification["raw_survives_A"], raw_survives_a)
        self.assertEqual(
            interpretation["primary_specification"]["sample"], "primary_21"
        )
        self.assertEqual(
            interpretation["primary_specification"][
                "cost_convention_for_E2_and_A"
            ],
            "C0",
        )


if __name__ == "__main__":
    unittest.main()
