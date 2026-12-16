"""Documentation checks for the Austrian diagnostic README.

The test reads the README and the stored compact results offline, binds the
required headings, commands, tables, readings, provenance values, limits and
wording to the stored results, and checks that no internal process vocabulary
or absolute machine paths appear in the README.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import json
import math
import re
import unittest
from pathlib import Path

KLIMAN = Path(__file__).resolve().parents[1]
README_PATH = KLIMAN / "README.md"
SCORECARD_PATH = KLIMAN / "results" / "scorecard.json"
REPORT_PATH = KLIMAN / "results" / "report.md"

SAMPLES = ("primary_21", "all_eligible_74")
COSTS = ("C0", "C_tax", "C_imp")
FAMILIES = ("within_stratum_primary", "unrestricted_74")
MATRIX_NAMES = ("G", "I", "I_plus_A_T")

EXPECTED_TEST_FILES = (
    "test_k2_k6.py",
    "test_control_a.py",
    "test_control_b_and_overlap.py",
    "test_reproduction_and_loo.py",
    "test_interpretation.py",
    "test_unavailable_denominators.py",
)
REQUIRED_HEADINGS = (
    "# Austrian diagnostic under both permutation controls",
    "## Commands",
    "### Deterministic repetition and check semantics",
    "### Standalone checks",
    "## Result files, compact digests and budgets",
    "## Fixed readings of DESIGN.md resolved before scores",
    "## Observed results from the stored results",
    "## Provenance",
    "## Limits and warnings",
)
OBSERVED_HEADINGS = (
    "### E2 headline statistics",
    "### Control A",
    "### Control B",
    "### Network and overlap summary",
    "### Interpretation rows and switches",
)


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_sections(text: str) -> dict[str, str]:
    lines = text.splitlines()
    headings: list[tuple[int, str]] = []
    for index, line in enumerate(lines):
        if re.match(r"^#{1,3} ", line):
            headings.append((index, line.strip()))
    sections: dict[str, str] = {}
    for position, (line_index, heading) in enumerate(headings):
        end = headings[position + 1][0] if position + 1 < len(headings) else len(lines)
        body = "\n".join(lines[line_index + 1 : end])
        if heading in sections:
            raise AssertionError(f"duplicate heading {heading!r}")
        sections[heading] = body
    return sections


def markdown_tables(text: str) -> list[tuple[list[str], list[dict[str, str]]]]:
    blocks: list[list[str]] = []
    current: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("|"):
            current.append(stripped)
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    tables: list[tuple[list[str], list[dict[str, str]]]] = []
    for block in blocks:
        if len(block) < 2:
            continue
        headers = [cell.strip() for cell in block[0].strip("|").split("|")]
        rows: list[dict[str, str]] = []
        for line in block[2:]:
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if len(cells) != len(headers):
                raise AssertionError(
                    f"table row has {len(cells)} cells for {headers!r}: {line!r}"
                )
            rows.append(dict(zip(headers, cells)))
        tables.append((headers, rows))
    return tables


def strip_code(cell: str) -> str:
    return cell.strip().strip("`")


def f6(value: float) -> str:
    return format(float(value), ".6f")


def f4(value: float) -> str:
    return format(float(value), ".4f")


def join_or(items: list[str]) -> str:
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} or {items[1]}"
    return ", ".join(items[:-1]) + f" or {items[-1]}"


def join_and(items: list[str]) -> str:
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + f" and {items[-1]}"


class ReadmeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.readme = README_PATH.read_text(encoding="utf-8")
        cls.sections = parse_sections(cls.readme)
        cls.scorecard = json.loads(SCORECARD_PATH.read_text(encoding="utf-8"))
        cls.report_text = REPORT_PATH.read_text(encoding="utf-8")
        cls.norm_sections = {
            heading: normalize(body) for heading, body in cls.sections.items()
        }
        cls.norm_readme = normalize(cls.readme)

    def section_contains(self, heading: str, phrase: str) -> None:
        self.assertIn(
            normalize(phrase),
            self.norm_sections[heading],
            f"missing expected text in section {heading}",
        )

    def test_exact_section_headings_and_order(self) -> None:
        lines = [line.strip() for line in self.readme.splitlines()]
        positions: list[int] = []
        for heading in REQUIRED_HEADINGS:
            self.assertEqual(
                lines.count(heading),
                1,
                f"required heading must appear exactly once: {heading}",
            )
            positions.append(lines.index(heading))
        self.assertEqual(positions, sorted(positions))
        observed_positions: list[int] = []
        for heading in OBSERVED_HEADINGS:
            self.assertEqual(
                lines.count(heading),
                1,
                f"required observed subsection must appear exactly once: {heading}",
            )
            observed_positions.append(lines.index(heading))
        self.assertEqual(observed_positions, sorted(observed_positions))
        self.assertLess(
            lines.index("## Observed results from the stored results"),
            observed_positions[0],
        )
        self.assertLess(
            observed_positions[-1],
            lines.index("## Provenance"),
        )

    def test_usage_commands_and_standalone_checks(self) -> None:
        lines = [line.strip() for line in self.readme.splitlines()]
        driver_commands = [
            "nix develop -i -k HOME -c python experiments/kliman/driver.py",
            "nix develop -i -k HOME -c python experiments/kliman/driver.py --output-dir DIR",
            "nix develop -i -k HOME -c python experiments/kliman/driver.py --check",
        ]
        for command in driver_commands:
            self.assertEqual(
                lines.count(command),
                1,
                f"expected driver command line once: {command}",
            )
        standalone_commands = [
            "nix develop -i -k HOME -c python experiments/kliman/tests/" + name
            for name in EXPECTED_TEST_FILES
        ]
        for command, name in zip(standalone_commands, EXPECTED_TEST_FILES):
            self.assertEqual(
                lines.count(command),
                1,
                f"expected standalone command line once: {command}",
            )
            self.assertTrue(
                (KLIMAN / "tests" / name).is_file(),
                f"advertised standalone test path must exist: {name}",
            )
        advertised_tests = set(
            re.findall(
                r"experiments/kliman/tests/(test_[A-Za-z0-9_]+\.py)",
                self.readme,
            )
        )
        self.assertEqual(advertised_tests, set(EXPECTED_TEST_FILES))
        self.assertTrue((KLIMAN / "driver.py").is_file())
        self.section_contains(
            "## Commands",
            "With no options, the driver writes `experiments/kliman/results/scorecard.json` and `experiments/kliman/results/report.md`.",
        )
        self.section_contains(
            "## Commands",
            "`--output-dir DIR` writes the same two files into `DIR`, creating the directory if needed and writing only inside it. The driver reads stored inputs only from `experiments/kliman/data/`; callers must choose `DIR` outside that read-only input tree (the CLI does not reject paths under it).",
        )
        self.section_contains(
            "## Commands",
            "`--check` regenerates both result files from the stored inputs in a fresh temporary directory outside the repository, compares every stored file with the regenerated file byte-for-byte, and writes nothing in the repository. It reports missing, extra and differing paths and exits nonzero on any discrepancy; on agreement it exits zero. `--check` cannot be combined with `--output-dir`.",
        )
        self.section_contains(
            "### Deterministic repetition and check semantics",
            "all 9,999 draws of each control enter every summary, and an undefined primary score in a null draw stops the computation with a diagnostic rather than dropping or substituting that draw.",
        )
        self.section_contains(
            "### Deterministic repetition and check semantics",
            "`--check` never overwrites or repairs stored results; it only reports discrepancies and fails when stored and regenerated bytes differ.",
        )
        self.section_contains(
            "### Deterministic repetition and check semantics",
            "not by a silent retry.",
        )
        self.section_contains(
            "### Standalone checks",
            "Each check is a standalone `unittest` script, offline, writing only temporary directories and exiting zero or nonzero:",
        )
        for name in EXPECTED_TEST_FILES:
            self.section_contains("### Standalone checks", f"`{name}`:")
        self.section_contains(
            "### Standalone checks",
            "`test_unavailable_denominators.py`: an isolated temporary copy of `experiments/kliman/` with one primary `C0` value set to zero in the copied table module; the copied driver must exit zero, record the structured unavailable observation, mark dependent statistics undefined with a reason and leave unaffected panels computed.",
        )

    def test_result_files_writer_digests_and_budgets(self) -> None:
        heading = "## Result files, compact digests and budgets"
        section = self.sections[heading]
        self.section_contains(
            heading,
            "`experiments/kliman/results/scorecard.json` is the compact structured JSON result.",
        )
        self.section_contains(
            heading,
            "Leave-one-output-out entries are compact records under `loo.samples.<sample>.omissions.<cpa>`: metadata (`cpa`, `sample`, `sample_index_table`, `omitted_local_position`, `remaining_sample_size`); per-cost compact `e2` (`defined`, `reason`, `D`, `D_squared`, `max_relative_deviation`, `correlations`, `k2` `{applicable, holds, rhs}` and regression `rank` for the main and adjusted-margin models); per-cost compact `control_a` (`defined`, `reason`, `p_A`, `p_A_le_0_05`, a `D` summary with `observed`, `null_median`, `p_value`, `quantiles`, `median_gap` and `close_fraction`, `raw_level`/`raw_log` survival fields, `raw_survives_A`, `survives_A_raw_level` and `survives_A_raw_log`); cost-independent compact `control_b` (`within_stratum_primary` and `unrestricted_74`, each with one family-level `direct_dispersion` and per-matrix compact `D` summaries for `G`, `I` and `I_plus_A_T`); and compact `control_b_classification` (`p_B`, `p_B_le_0_05`, `B_unusual` where present, `D_obs_G`, `unrestricted_D_median`, `unrestricted_same_direction` and `trigger`).",
        )
        self.section_contains(
            heading,
            "Undefined values are `null` with an adjacent reason field; the file contains no `NaN` or `Infinity`, no absolute paths and no fields outside data, statistics and provenance.",
        )
        self.section_contains(
            heading,
            "`scorecard.json` uses a deterministic canonical writer: recursively sorted keys, `allow_nan=False`, two-space indentation for non-leaf containers, one-line inline emission for leaf containers (an empty container, or a dict or list whose descendants are all scalars and whose single-line rendering with separators `(\",\", \": \")` is at most 160 characters), and a trailing newline. Regeneration is byte-identical as checked by `--check`.",
        )
        self.section_contains(
            heading,
            "`experiments/kliman/results/report.md` is the deterministic human-readable report generated from the same computation. It contains compact summary tables per sample and cost convention, control A and control B headline summaries, a compact network overlap summary (`tau`, least pair, overlap quantiles, histogram and digest), a compact leave-one-output-out table with sample, omitted CPA, cost, `p_A`, observed/null-median/median-gap `D`, raw survival, `p_B`, trigger and switch indication plus ranges and flips, all interpretation rows (applicable and adverse), switch details, provenance and warnings; it does not print full nested leave-one-output-out panels.",
        )
        scorecard_bytes = SCORECARD_PATH.read_bytes()
        report_bytes = REPORT_PATH.read_bytes()
        scorecard_size = len(scorecard_bytes)
        scorecard_lines = len(scorecard_bytes.splitlines())
        report_size = len(report_bytes)
        report_lines = len(report_bytes.splitlines())
        self.assertLessEqual(scorecard_size, 2_097_152)
        self.assertLessEqual(scorecard_lines, 40_000)
        self.assertLessEqual(report_size, 153_600)
        self.assertLessEqual(report_lines, 3_000)
        self.section_contains(
            heading,
            "`scorecard.json` must be at most `2,097,152` bytes (2 MiB) and at most `40,000` lines; "
            f"the stored file is `{scorecard_size:,}` bytes and `{scorecard_lines:,}` lines.",
        )
        self.section_contains(
            heading,
            "`report.md` must be at most `153,600` bytes (150 KiB) and at most `3,000` lines; "
            f"the stored file is `{report_size:,}` bytes and `{report_lines:,}` lines.",
        )
        self.assertIn("Leave-one-output-out", self.report_text)
        self.assertIn("Interpretation table mapping", self.report_text)

        tables = markdown_tables(section)
        draw_table = None
        for headers, rows in tables:
            if headers == ["control", "array", "shape", "SHA-256"]:
                draw_table = rows
                break
        self.assertIsNotNone(draw_table)
        assert draw_table is not None
        actual_draw_rows: dict[tuple[str, str], tuple[str, str]] = {}
        for row in draw_table:
            actual_draw_rows[(row["control"], row["array"])] = (
                strip_code(row["shape"]),
                strip_code(row["SHA-256"]),
            )
        draws = self.scorecard["provenance"]["draws"]["control_a"]
        draws_b = self.scorecard["provenance"]["draws"]["control_b"]
        expected_draw_rows = {
            (
                "control A",
                "`primary_21` permutations",
            ): (
                str(draws["primary_21"]["shape"]),
                draws["primary_21"]["sha256"],
            ),
            (
                "control A",
                "`all_eligible_74` permutations",
            ): (
                str(draws["all_eligible_74"]["shape"]),
                draws["all_eligible_74"]["sha256"],
            ),
            (
                "control B",
                "`within_stratum_primary` supplier permutations",
            ): (
                str(draws_b["within_stratum_primary"]["shape"]),
                draws_b["within_stratum_primary"]["sha256"],
            ),
            (
                "control B",
                "`unrestricted_74` supplier permutations",
            ): (
                str(draws_b["unrestricted_74"]["shape"]),
                draws_b["unrestricted_74"]["sha256"],
            ),
        }
        self.assertEqual(actual_draw_rows, expected_draw_rows)

        self.section_contains(
            heading,
            "Control A per sample and cost convention stores `null_score_digests` for `D_star`, `raw_level_correlation`, `raw_log_correlation`, `adjusted_level_correlation` and `adjusted_log_correlation`; each control B matrix block stores `null_digests` for `D`, `H` and `dispersion_change_from_I`; each control B family-level `direct_dispersion` stores `null_digest`.",
        )
        self.section_contains(
            heading,
            "Each digest object gives `shape`, `dtype`, `endianness`, `order`, `serialization` and `sha256`: the canonical little-endian C-order float64 `tobytes()` of the 9,999-draw null-score array hashed with SHA-256. No full draw or null-score arrays are stored.",
        )
        expected_ca_digest_keys = {
            "D_star",
            "raw_level_correlation",
            "raw_log_correlation",
            "adjusted_level_correlation",
            "adjusted_log_correlation",
        }
        for sample_name in SAMPLES:
            for cost_name in COSTS:
                panel = self.scorecard["control_a"][sample_name][cost_name]
                self.assertEqual(
                    set(panel["null_score_digests"]), expected_ca_digest_keys
                )
                for digest in panel["null_score_digests"].values():
                    self.assertEqual(
                        set(digest),
                        {
                            "shape",
                            "dtype",
                            "endianness",
                            "order",
                            "serialization",
                            "sha256",
                        },
                    )
                    self.assertEqual(
                        digest["serialization"],
                        "little-endian C-order float64 tobytes()",
                    )
        expected_cb_digest_keys = {"D", "H", "dispersion_change_from_I"}
        for sample_name in SAMPLES:
            for family in FAMILIES:
                family_block = self.scorecard["control_b"]["samples"][
                    sample_name
                ][family]
                self.assertIn("null_digest", family_block["direct_dispersion"])
                for matrix_name in MATRIX_NAMES:
                    block = family_block[matrix_name]
                    self.assertEqual(set(block["null_digests"]), expected_cb_digest_keys)
                    for digest in block["null_digests"].values():
                        self.assertEqual(
                            digest["serialization"],
                            "little-endian C-order float64 tobytes()",
                        )
        self.section_contains(
            heading,
            "For network overlap, each matrix/row-set summary stores counts, extrema, mean, linear quantiles, the ten-bin histogram, least pair, `tau` and an `overlap_distribution_digest` (the canonical sorted pair-overlap float64 little-endian C-order `tobytes()` SHA-256 with shape, dtype, endianness, order and serialization); full sorted overlap arrays are not stored.",
        )
        primary_digests = []
        for matrix_name in MATRIX_NAMES:
            stored = self.scorecard["network_overlap"]["matrices"][matrix_name][
                "row_sets"
            ]["primary_21"]
            self.assertNotIn("overlap_distribution_sorted", stored)
            primary_digests.append(
                stored["overlap_distribution_digest"]["sha256"]
            )
        digest_sentence = (
            "For `primary_21` the digests are: `G` `"
            + primary_digests[0]
            + "`, `I` `"
            + primary_digests[1]
            + "`, and `I + A^T` `"
            + primary_digests[2]
            + "`."
        )
        self.section_contains(heading, digest_sentence)

        def walk_lists(obj: object) -> None:
            if isinstance(obj, dict):
                for key, value in obj.items():
                    self.assertNotEqual(key, "overlap_distribution_sorted")
                    walk_lists(value)
            elif isinstance(obj, list):
                self.assertLess(len(obj), 9999)
                for value in obj:
                    walk_lists(value)

        walk_lists(self.scorecard)
        self.assertFalse(
            self.scorecard["provenance"]["draw_serialization"][
                "full_draw_arrays_stored"
            ]
        )

    def test_fixed_readings_of_design(self) -> None:
        heading = "## Fixed readings of DESIGN.md resolved before scores"
        self.section_contains(
            heading,
            "These readings resolve the places where `DESIGN.md` admits more than one literal reading. They were fixed before any score was computed and are recorded both here and in the scorecard's `assumptions` list.",
        )
        reading_headings = (
            "1. **Ordering and strata.**",
            "2. **Quantities, frozen alpha and denominators.**",
            "3. **E2 log quantities.**",
            "4. **Adjusted correlations and regression readings.**",
            "5. **Statistics and K2 block.**",
            "6. **Constant and near-degeneracy flags.**",
            "7. **Control A.**",
            "8. **Control B.**",
            "9. **Overlap and `tau` with row restriction.**",
            "10. **Leave-one-output-out sensitivity.**",
            "11. **Interpretation rows and thresholds.**",
        )
        norm = self.norm_sections[heading]
        positions = []
        for reading in reading_headings:
            self.assertIn(reading, norm, f"missing reading: {reading}")
            positions.append(norm.index(reading))
        self.assertEqual(positions, sorted(positions))
        strata_sizes = self.scorecard["strata"]["stratum_sizes"]
        self.assertEqual(strata_sizes, [19, 18, 19, 18])
        self.section_contains(
            heading,
            "Supplier order is the 74-product order in `tables.codes`; scored-sample order is the subsequence of `tables.codes` matching the sample codes (`primary_21` has 21 products, `all_eligible_74` has all 74).",
        )
        self.section_contains(
            heading,
            "Strata are the frozen assignments in `validation_report.json` by supplier index: sort ascending by `(s_j, trimmed CPA string)`, rank `r = 0..73`, stratum `1 + floor(4 * r / 74)`, giving sizes "
            + f"`{strata_sizes}`"
            + " and zero share ties in the stored vintage.",
        )
        alpha_string = format(float(self.scorecard["alpha"]["value"]), ".12g")
        self.section_contains(
            heading,
            "`alpha = sum_{i in primary_21} P_i / sum_{i in primary_21} H_i = "
            + alpha_string
            + "` computed once on `primary_21` and frozen for both panels; `V = alpha * H` on all 74 products.",
        )
        self.section_contains(
            heading,
            "In the stored vintage all required denominators are positive; if a scored `P`, `V` or `C` were nonpositive or unavailable, the driver records a structured `unavailable_observations` entry (product CPA, sample, cost convention, denominator label, value and reason) and reports every dependent statistic, control and interpretation condition as undefined with that reason, without a log, division, epsilon, imputation or silent dropping. An unavailable panel leaves unaffected panels computed.",
        )
        self.section_contains(
            heading,
            "`x = log(V / C)`, `y = log(P / C)`, `e = log(P / V) = y - x` (natural logarithms); centred `z° = z - mean(z) 1`; `S(z) = sum z_i°^2`; `B(a, b) = sum a_i° b_i°`; `sd(z) = sqrt(S(z) / n)` with population denominator `n` scored products; `rho(a, b) = B(a, b) / sqrt(S(a) S(b))` only when `S(a) S(b) > 0`.",
        )
        self.section_contains(
            heading,
            "The adjusted log correlation is `rho(x, y) = corr(log(V / C), log(P / C))`, as DESIGN's explicit \"i.e. rho(x,y)\" and the K2 identity require; the literal phrase \"of log P with log(V/C)\" is read as this cost-adjusted log pairing and is not replaced by a separate `corr(log P, log(V/C))`.",
        )
        self.section_contains(
            heading,
            "The adjusted level correlation is `rho(P / C, V / C)`, following K2's \"the same algebra applies to the levels V/C, P/C with error (P - V)/C\"; raw level correlation is `rho(P, V)` and raw log correlation is `rho(log P, log V)`.",
        )
        self.section_contains(
            heading,
            "The main regression is OLS of `log P` on an intercept, `log V` and `log C` (`log P ~ 1 + log V + log C`); the separate adjusted-margin regression is OLS of `log(P / C)` on an intercept and `log(V / C)` (`log(P / C) ~ 1 + log(V / C)`). The two regressions are reported separately and never mixed.",
        )
        self.section_contains(
            heading,
            "Rank is checked through SVD with tolerance `max(shape) * eps * sigma_max`; singular values, condition number, residual and explained sums of squares, `R^2` where defined, named collinear columns and null-space descriptions are stored when rank is deficient, with no silent column dropping or pseudo-inverse coefficients presented as full rank.",
        )
        self.section_contains(
            heading,
            "the K2 bound block: applicable when `S(e) < S(x)` and `S(y) > 0`; when applicable, `rhs = sqrt(1 - S(e)/S(x))`, `positive_rhs = rhs > 0`, `holds = rho(x, y) >= rhs`, and equality `B(y, e) == 0` within tolerance. The exactly-zero condition `S(e) == S(x) + S(y)` is stored when both series vary.",
        )
        self.section_contains(
            heading,
            "The two polynomial identity residuals `2 B(x, y) - (S(x) + S(y) - S(e))` and `B(x, y)^2 - S(y)(S(x) - S(e)) - (S(y) - B(x, y))^2` are stored alongside their within-tolerance booleans.",
        )
        self.section_contains(
            heading,
            "A series `z` is `constant` when `max(z) - min(z) == 0.0` in float64; a constant series has `S(z) = 0` and any statistic dividing by it is undefined with reason `\"constant series\"`, never patched to zero with an epsilon.",
        )
        self.section_contains(
            heading,
            "A varying series is `numerically_near_degenerate` when `S(z) <= 1e-20 * max(1.0, sum z_i^2)`; a correlation is near-degenerate if either operand is so flagged or `S(a) S(b) <= 1e-40 * max(1.0, (sum a_i^2)(sum b_i^2))`. Such a correlation still uses the exact formula when `S > 0` and records the flag.",
        )
        self.section_contains(
            heading,
            "Equality and identity comparisons use `abs(lhs - rhs) <= 1e-12 * max(1.0, abs(lhs), abs(rhs))`; raw values and residuals are stored too.",
        )
        seed_a = self.scorecard["provenance"]["seeds"]["control_a"]
        self.section_contains(
            heading,
            "Hold `P` and `C` fixed per sample and cost convention; permute `x = log(V / C)` across scored positions, form `V*_i = C_i * exp(x_sigma(i))`, and recompute the published E2 correlation and dispersion list for every draw. OLS regressions appear only in the E2 panel, not per draw.",
        )
        self.section_contains(
            heading,
            f"Draws are 9,999 permutations from `np.random.Generator(np.random.PCG64({seed_a}))`, generated in sample order `primary_21` then `all_eligible_74` with `rng.permutation(n)` per draw in draw order; the same per-sample draw array is used for all three cost conventions.",
        )
        self.section_contains(
            heading,
            "The exact permutation arithmetic stores `var_x = S(x)/n`, `var_y = S(y)/n`, `cov_xy = B(x, y)/n`, theoretical `E_sigma[D(P, V*)^2] = var_x + var_y`, theoretical `E_sigma[D(P, V*)^2] - D^2 = 2 cov_xy`, the identity residual, the empirical mean of `D*^2` over the draws and its deviation from theory.",
        )
        self.section_contains(
            heading,
            "The K6 rank-equivalence check counts violations where lower `D*^2` fails to match higher `rho(x_sigma, y)` under positive fixed variances. The control A inference is one lower-tail test on `D`: `p = (1 + #{D* <= D_obs}) / 10000`; adjusted correlation is not counted as a second finding.",
        )
        self.section_contains(
            heading,
            "Here `D* <= D_obs` counts `D* < D_obs` or `abs(D* - D_obs) <= 1e-12 * max(1, |D*|, |D_obs|)` (identity draws count as ties). Raw correlations are reported with observed value, null median and linear 2.5/50/97.5 null quantiles. In control A, any non-finite or undefined draw raw/adjusted correlation (for example a constant series on a hypothetical vintage) stops the computation with a diagnostic naming the sample, cost convention and first draw index rather than dropping or substituting the draw; E2 constant-series statistics remain undefined with reason.",
        )
        seed_b = self.scorecard["provenance"]["seeds"]["control_b"]
        self.section_contains(
            heading,
            "Hold `G` and `P` fixed and permute `ell = h / P` across the 74 supplier positions, with `b[i] = ell[sigma[i]]`.",
        )
        self.section_contains(
            heading,
            f"Draws use one `np.random.Generator(np.random.PCG64({seed_b}))`: first the primary within-stratum family for 9,999 draws (ascending stratum ids 1..4 and ascending supplier index within each stratum, applying `rng.permutation(group_size)` per group, forming a canonical full 74-supplier permutation array), then the unrestricted 74-way family for 9,999 draws (`rng.permutation(74)` per draw).",
        )
        self.section_contains(
            heading,
            "The same draw arrays are used for the three matrices `M in {G, I, I + A^T}`. Each matrix is the full 74x74 matrix with scoring rows restricted for the statistic and all 74 supplier columns retained.",
        )
        self.section_contains(
            heading,
            "Every `D` summary uses `p = (1 + #{D* <= D_obs}) / 10000`, where `D* <= D_obs` counts `D* < D_obs` or `abs(D* - D_obs) <= 1e-12 * max(1, |D*|, |D_obs|)` (identity draws count as ties), median gap `median(D* - D_obs)` and linear 2.5/50/97.5 quantiles; p-values apply only to the smaller-is-closer `D` quantity, not to `H`, direct dispersion or dispersion changes. Null draws are never dropped; an undefined primary score stops the computation with a diagnostic.",
        )
        self.section_contains(
            heading,
            "For each `M in {G, I, I + A^T}` and reference `c = 1`, `W_ij = M_ij / (M1)_i` (row sums must be positive; `W` is row-stochastic), and `overlap(i, k) = sum_j min(W_ij, W_kj)` over all 74 supplier columns. Row sets are all 74 rows, `primary_21` rows and `all_eligible_74` rows, always retaining all 74 supplier columns so upstream propagation remains intact. `tau(M) = 1 - min_{i<k} overlap(i, k)`; the least-overlapping pair is `argmin_{i<k}` with deterministic tie-break by smallest `(i, k)` supplier indices.",
        )
        self.section_contains(
            heading,
            "For every row set the driver publishes count, min, max, mean, 2.5/50/97.5 linear quantiles, ten histogram bins over `[0, 1]`, least-pair supplier indices and CPA codes with overlap, `tau`, and the canonical `overlap_distribution_digest` of the complete sorted overlap distribution (full sorted arrays are not stored); `I` reports its trivial values.",
        )
        self.section_contains(
            heading,
            "For each sample, each omitted scored output and each cost convention, the full upstream network remains intact: `A`, `G`, `L`, `ell`, `v`, `H`, `V`, `alpha`, all 74 supplier positions, strata and draw sequences are unchanged; only the scoring set drops the omitted product.",
        )
        self.section_contains(
            heading,
            "Control A reduces each frozen draw by deleting the omitted target position from the ascending remaining-position list and deleting the omitted value from the draw's value list, pairing in order and reranking remaining values to `0..n-2`; it reuses the same frozen draw array and hash. Control B reuses the exact frozen 74-supplier draw arrays and full 74x74 `M`, restricting only the scored output rows.",
        )
        self.section_contains(
            heading,
            "Thus omitting `11-12` or `19` from an all-eligible scoring set still leaves both as upstream suppliers and rows of the network.",
        )
        self.section_contains(
            heading,
            "Let `p_A` be the control A `D` p-value, `p_B` the primary control B `D` p-value, `adjusted_ordinary = p_A > 0.05`, `B_unusual = p_B <= 0.05`, and `unrestricted_same_direction` be `D_obs < median(D*_unrestricted)` on the unrestricted 74-way family.",
        )
        self.section_contains(
            heading,
            "For each of raw level and raw log correlation, using its own control A null: `null_substantial = null_median >= M_raw` with fixed threshold `M_raw = 0.5`; `observed_within_null_bulk` means the observed raw correlation lies inclusively within the null's linear 2.5th–97.5th percentile interval; `survives_A = null_substantial and observed_within_null_bulk`; `raw_survives_A` requires survival of both raw level and raw log correlations.",
        )
        self.section_contains(
            heading,
            "Under primary control B (`within_stratum_primary`, `primary_21`, `G`), `close_fraction = #{D* <= D_obs} / 9999`, `many_draws_close = close_fraction >= 0.5`, and `propagation_reduction_fraction = #{D_G* < sd(log b)} / 9999` with `sd(log b)` over all 74 suppliers, alongside median and 2.5/50/97.5 quantiles of `sd(log b) - D_G*` and `D_I* - D_G*`.",
        )
        self.section_contains(
            heading,
            "The 5% trigger is `p_B <= 0.05 and unrestricted_same_direction`, with both components and the final boolean stored.",
        )
        for row_id, finding, condition in (
            (
                "R1",
                "Raw correlation survives A while the adjusted pairing is ordinary",
                "`raw_survives_A and adjusted_ordinary`",
            ),
            (
                "R2",
                "Labour is ordinary under B and many draws become close after propagation",
                "`not B_unusual and many_draws_close`, quantified with `close_fraction`, median gap, `propagation_reduction_fraction` and its median/quantiles, and `D_I* - D_G*`",
            ),
            (
                "R3",
                "Labour is unusual under B but ordinary under A",
                "`B_unusual and adjusted_ordinary`",
            ),
            (
                "R4",
                "Labour is unusual under both",
                "`B_unusual and not adjusted_ordinary`",
            ),
            (
                "R5",
                "Conclusions switch with cost convention or one omitted product",
                "applicable when any classification boolean (`p_A <= 0.05`, `raw_survives_A`, `survives_A_raw_level`, `survives_A_raw_log`, `p_B <= 0.05` where applicable, or the trigger) changes across cost conventions for either sample or across any one-output omission; the exact switching variable, sample, cost and omitted CPA are recorded and the claim is limited accordingly.",
            ),
        ):
            self.section_contains(
                heading, f"{row_id} \"{finding}\": {condition}"
            )

    def test_observed_results_match_stored_scorecard(self) -> None:
        scorecard = self.scorecard
        self.assertEqual(scorecard["interpretation"]["applicable_rows"], ["R1", "R5"])
        rows = {
            row["id"]: row
            for row in scorecard["interpretation"]["rows"]
        }
        self.assertTrue(rows["R1"]["applicable"])
        self.assertTrue(rows["R5"]["applicable"])
        for row_id in ("R2", "R3", "R4"):
            self.assertFalse(rows[row_id]["applicable"])

        e2_heading = "### E2 headline statistics"
        e2_tables = markdown_tables(self.sections[e2_heading])
        self.assertEqual(len(e2_tables), 1)
        headers, e2_rows = e2_tables[0]
        self.assertEqual(
            headers,
            [
                "sample / cost",
                "raw level",
                "raw log",
                "adjusted level",
                "adjusted log",
                "D",
                "max relative deviation",
            ],
        )
        self.assertEqual(len(e2_rows), 6)
        for row in e2_rows:
            sample_name, cost_name = [
                part.strip() for part in row["sample / cost"].split("/")
            ]
            block = scorecard["e2"][sample_name][cost_name]
            expected_cells = {
                "raw level": f6(block["correlations"]["raw_level"]["value"]),
                "raw log": f6(block["correlations"]["raw_log"]["value"]),
                "adjusted level": f6(
                    block["correlations"]["adjusted_level"]["value"]
                ),
                "adjusted log": f6(
                    block["correlations"]["adjusted_log"]["value"]
                ),
                "D": f6(block["dispersion"]["D"]),
                "max relative deviation": f6(
                    block["dispersion"]["max_relative_deviation"]
                ),
            }
            for column, expected_cell in expected_cells.items():
                self.assertEqual(
                    row[column],
                    expected_cell,
                    f"E2 table {sample_name}/{cost_name} {column}",
                )
        for sample_name in SAMPLES:
            for cost_name in COSTS:
                block = scorecard["e2"][sample_name][cost_name]
                self.assertFalse(block["flags"]["any_constant_series"])
                self.assertFalse(block["flags"]["any_near_degenerate_series"])
                for regression in block["regressions"].values():
                    self.assertFalse(regression["rank_deficient"])
                    self.assertEqual(regression["collinear_columns"], [])
        self.section_contains(
            e2_heading,
            "All stored series are varying and not near-degenerate, and all regressions have full rank with no collinear columns.",
        )
        applicable_pairs = []
        for sample_name in SAMPLES:
            for cost_name in COSTS:
                k2 = scorecard["e2"][sample_name][cost_name]["k2"]
                if k2["applicable"]:
                    applicable_pairs.append((sample_name, cost_name))
                    self.assertTrue(k2["holds"])
        self.assertEqual(
            applicable_pairs,
            [
                ("primary_21", "C0"),
                ("primary_21", "C_tax"),
                ("all_eligible_74", "C0"),
                ("all_eligible_74", "C_tax"),
            ],
        )
        primary_c0_k2 = scorecard["e2"]["primary_21"]["C0"]["k2"]
        self.section_contains(
            e2_heading,
            "The K2 bound is applicable in `primary_21`/`C0` (`rho = "
            + f6(primary_c0_k2["rho_xy"])
            + "`, `rhs = "
            + f6(primary_c0_k2["rhs"])
            + "`, holds), `primary_21`/`C_tax`, `all_eligible_74`/`C0` and `all_eligible_74`/`C_tax`; it is not applicable with reason `S(e) >= S(x)` in `primary_21`/`C_imp` and `all_eligible_74`/`C_imp`.",
        )
        for sample_name, cost_name in (
            ("primary_21", "C_imp"),
            ("all_eligible_74", "C_imp"),
        ):
            k2 = scorecard["e2"][sample_name][cost_name]["k2"]
            self.assertFalse(k2["applicable"])
            self.assertEqual(k2["not_applicable_reason"], "S(e) >= S(x)")
        primary_regs = scorecard["e2"]["primary_21"]["C0"]["regressions"]
        main_coeff = primary_regs["main_log_price_on_log_value_log_cost"][
            "coefficients"
        ]
        adjusted_coeff = primary_regs["adjusted_margin_log_ratio"][
            "coefficients"
        ]
        self.section_contains(
            e2_heading,
            "For `primary_21`/`C0` the main regression has `log_V = "
            + f6(main_coeff["log_V"])
            + "`, `log_C = "
            + f6(main_coeff["log_C"])
            + "`, `R^2 = "
            + f6(primary_regs["main_log_price_on_log_value_log_cost"]["r_squared"])
            + "`, and the separate adjusted-margin regression has `log_V_over_C = "
            + f6(adjusted_coeff["log_V_over_C"])
            + "`, `R^2 = "
            + f6(primary_regs["adjusted_margin_log_ratio"]["r_squared"])
            + "`.",
        )

        ca_heading = "### Control A"
        ca_tables = markdown_tables(self.sections[ca_heading])
        self.assertEqual(len(ca_tables), 1)
        headers, ca_rows = ca_tables[0]
        self.assertEqual(headers[0], "sample / cost")
        self.assertEqual(
            headers[1:],
            ["D observed", "count `D* <= D_obs`", "p", "median gap", "null 2.5 / 50 / 97.5"],
        )
        self.assertEqual(len(ca_rows), 6)
        for row in ca_rows:
            sample_name, cost_name = [
                part.strip() for part in row["sample / cost"].split("/")
            ]
            d_test = scorecard["control_a"][sample_name][cost_name][
                "primary_D_test"
            ]
            quantiles = d_test["quantiles"]
            self.assertEqual(row["D observed"], f6(d_test["observed"]))
            self.assertEqual(row["count `D* <= D_obs`"], str(int(d_test["count_le_observed"])))
            self.assertEqual(row["p"], f4(d_test["p_value"]))
            self.assertEqual(row["median gap"], f6(d_test["median_gap"]))
            self.assertEqual(
                row["null 2.5 / 50 / 97.5"],
                f"{f6(quantiles['2.5'])} / {f6(quantiles['50'])} / {f6(quantiles['97.5'])}",
            )
        for sample_name in SAMPLES:
            for cost_name in COSTS:
                panel = scorecard["control_a"][sample_name][cost_name]
                self.assertTrue(panel["raw_survival"]["raw_survives_A"])
                self.assertTrue(panel["k6_expectation_identity"]["identity_residual_within_tolerance"])
                self.assertTrue(panel["k6_expectation_identity"]["variance_identity_within_tolerance"])
                rank = panel["k6_rank_equivalence"]
                self.assertEqual(rank["rank_equivalence_violation_count"], 0)
                self.assertEqual(rank["algebraic_defect_violation_count"], 0)
                self.assertEqual(rank["ordering_violation_count"], 0)
        self.section_contains(
            ca_heading,
            "Raw correlation survives control A (`raw_survives_A = true`) in every sample and cost convention: both raw level and raw log null medians are at or above `M_raw = 0.5` and both observed values lie inside the inclusive 2.5–97.5 null interval.",
        )
        ca_primary = scorecard["control_a"]["primary_21"]["C0"]
        raw_survival = ca_primary["raw_survival"]
        level = raw_survival["raw_level"]
        log = raw_survival["raw_log"]
        self.section_contains(
            ca_heading,
            "For `primary_21`/`C0`, raw level observed `"
            + f6(level["observed"])
            + "` with null median `"
            + f6(level["null_median"])
            + "` and quantiles `"
            + f6(level["null_quantiles"]["2.5"])
            + " / "
            + f6(level["null_quantiles"]["50"])
            + " / "
            + f6(level["null_quantiles"]["97.5"])
            + "`; raw log observed `"
            + f6(log["observed"])
            + "` with null median `"
            + f6(log["null_median"])
            + "` and quantiles `"
            + f6(log["null_quantiles"]["2.5"])
            + " / "
            + f6(log["null_quantiles"]["50"])
            + " / "
            + f6(log["null_quantiles"]["97.5"])
            + "`.",
        )
        self.section_contains(
            ca_heading,
            "The K6 expectation identity residuals are within tolerance in all panels and the K6 rank-equivalence check reports zero violations.",
        )

        cb_heading = "### Control B"
        direct_value = scorecard["control_b"]["direct_dispersion_observed"]["value"]
        self.section_contains(
            cb_heading,
            "Observed direct dispersion `sd(log ell)` over all 74 suppliers is `"
            + f6(direct_value)
            + "`.",
        )
        cb_tables = markdown_tables(self.sections[cb_heading])
        self.assertEqual(len(cb_tables), 1)
        headers, cb_rows = cb_tables[0]
        self.assertEqual(headers[0], "sample / family / matrix")
        self.assertEqual(headers[1:], ["p", "median gap", "null 2.5 / 50 / 97.5"])
        self.assertEqual(len(cb_rows), 12)
        matrix_display = {"G": "G", "I": "I", "I_plus_A_T": "I + A^T"}
        for row in cb_rows:
            parts = [part.strip() for part in row["sample / family / matrix"].split("/")]
            self.assertEqual(len(parts), 3)
            sample_name, family, display_matrix = parts
            matrix_name = next(
                key for key, value in matrix_display.items() if value == display_matrix
            )
            d_block = scorecard["control_b"]["samples"][sample_name][family][
                matrix_name
            ]["D"]
            quantiles = d_block["quantiles"]
            self.assertEqual(row["p"], f4(d_block["p_value"]))
            self.assertEqual(row["median gap"], f6(d_block["median_gap"]))
            self.assertEqual(
                row["null 2.5 / 50 / 97.5"],
                f"{f6(quantiles['2.5'])} / {f6(quantiles['50'])} / {f6(quantiles['97.5'])}",
            )
            if sample_name == "all_eligible_74" and matrix_name == "I":
                self.assertEqual(
                    d_block["count_le_observed"],
                    9999,
                    f"identity table {family} count",
                )
                self.assertTrue(
                    math.isclose(float(d_block["p_value"]), 1.0, rel_tol=0.0, abs_tol=0.0),
                    f"identity table {family} p_value",
                )
                self.assertTrue(
                    math.isclose(
                        float(d_block["close_fraction"]),
                        1.0,
                        rel_tol=0.0,
                        abs_tol=0.0,
                    ),
                    f"identity table {family} close_fraction",
                )
                self.assertTrue(
                    math.isclose(
                        float(d_block["median_gap"]),
                        0.0,
                        rel_tol=0.0,
                        abs_tol=1e-12,
                    ),
                    f"identity table {family} median_gap",
                )
                self.assertTrue(
                    math.isclose(
                        float(d_block["observed"]),
                        float(direct_value),
                        rel_tol=1e-12,
                        abs_tol=1e-12,
                    ),
                    f"identity table {family} observed equals direct dispersion",
                )
                self.assertEqual(row["p"], "1.0000", f"identity row {family} p")
                self.assertEqual(
                    row["median gap"],
                    "0.000000",
                    f"identity row {family} median gap",
                )
        primary_cb = scorecard["control_b"]["samples"]["primary_21"][
            "within_stratum_primary"
        ]["G"]
        many = scorecard["interpretation"]["classification"]["many_draws_close"]
        self.section_contains(
            cb_heading,
            "For `primary_21` and the primary within-stratum `G` panel, `close_fraction = "
            + f6(many["close_fraction"])
            + "` (`many_draws_close = "
            + ("true" if many["many_draws_close"] else "false")
            + "`), median gap `"
            + f6(many["median_gap"])
            + "`, and `propagation_reduction_fraction = "
            + str(many["propagation_reduction_fraction"])
            + "`; median `sd(log b) - D_G* = "
            + f6(many["sd_log_b_minus_D_G_star"]["median"])
            + "` with quantiles `"
            + " / ".join(
                f6(many["sd_log_b_minus_D_G_star"]["quantiles"][key])
                for key in ("2.5", "50", "97.5")
            )
            + "`, and median `D_I* - D_G* = "
            + f6(many["D_I_star_minus_D_G_star"]["median"])
            + "` with quantiles `"
            + " / ".join(
                f6(many["D_I_star_minus_D_G_star"]["quantiles"][key])
                for key in ("2.5", "50", "97.5")
            )
            + "`.",
        )
        h_block = primary_cb["H"]
        self.section_contains(
            cb_heading,
            "For that panel `H(Gb, G1)` has observed `"
            + f6(h_block["observed"])
            + "`, null median `"
            + f6(h_block["null_median"])
            + "`, median gap `"
            + f6(h_block["median_gap"])
            + "` and quantiles `"
            + " / ".join(
                f6(h_block["quantiles"][key]) for key in ("2.5", "50", "97.5")
            )
            + "`; the observed dispersion change relative to `I` is `"
            + f6(primary_cb["dispersion_change_from_I"]["observed"])
            + "`, shuffled median `"
            + f6(primary_cb["dispersion_change_from_I"]["null_median"])
            + "` and median gap `"
            + f6(primary_cb["dispersion_change_from_I"]["median_gap"])
            + "` (quantiles `"
            + " / ".join(
                f6(primary_cb["dispersion_change_from_I"]["quantiles"][key])
                for key in ("2.5", "50", "97.5")
            )
            + "`).",
        )
        cb_class = scorecard["control_b"]["samples"]["primary_21"]["classification"]
        self.section_contains(
            cb_heading,
            "On `primary_21`, `p_B = "
            + f4(cb_class["p_B"])
            + "`, `B_unusual = "
            + ("true" if cb_class["B_unusual"] else "false")
            + "`, unrestricted median `D* = "
            + f6(cb_class["unrestricted_D_median"])
            + "` and `unrestricted_same_direction = "
            + ("true" if cb_class["unrestricted_same_direction"] else "false")
            + "`; the 5% trigger is `"
            + ("true" if cb_class["trigger"] else "false")
            + "`.",
        )

        overlap_heading = "### Network and overlap summary"
        self.section_contains(overlap_heading, "All row sets retain all 74 supplier columns.")
        overlap_tables = markdown_tables(self.sections[overlap_heading])
        self.assertEqual(len(overlap_tables), 1)
        headers, overlap_rows = overlap_tables[0]
        self.assertEqual(
            headers,
            ["matrix", "row set", "tau", "least pair (indices, CPA codes)", "overlap"],
        )
        self.assertEqual(len(overlap_rows), 6)
        matrix_display = {"G": "G", "I": "I", "I_plus_A_T": "I + A^T"}
        for row in overlap_rows:
            matrix_name = next(
                key for key, value in matrix_display.items() if value == row["matrix"]
            )
            if row["row set"] == "all 74 / all_eligible_74":
                stored_all = scorecard["network_overlap"]["matrices"][matrix_name][
                    "row_sets"
                ]["all_74"]
                stored_eligible = scorecard["network_overlap"]["matrices"][matrix_name][
                    "row_sets"
                ]["all_eligible_74"]
                self.assertEqual(
                    stored_all["tau"], stored_eligible["tau"]
                )
                self.assertEqual(
                    stored_all["least_overlapping_pair"],
                    stored_eligible["least_overlapping_pair"],
                )
                stored = stored_eligible
            else:
                self.assertEqual(row["row set"], "primary_21")
                stored = scorecard["network_overlap"]["matrices"][matrix_name][
                    "row_sets"
                ]["primary_21"]
            expected_tau = (
                str(int(stored["tau"]))
                if float(stored["tau"]).is_integer()
                else f6(stored["tau"])
            )
            self.assertEqual(row["tau"], expected_tau)
            pair = stored["least_overlapping_pair"]
            self.assertEqual(
                row["least pair (indices, CPA codes)"],
                f"({pair['index_a']}, {pair['index_b']}), (`{pair['cpa_a']}`, `{pair['cpa_b']}`)",
            )
            expected_overlap = (
                "0"
                if float(pair["overlap"]) == 0.0
                else f6(pair["overlap"])
            )
            self.assertEqual(row["overlap"], expected_overlap)
        for matrix_name in MATRIX_NAMES:
            for row_set_name in ("all_74", "primary_21", "all_eligible_74"):
                row_set = scorecard["network_overlap"]["matrices"][matrix_name][
                    "row_sets"
                ][row_set_name]
                self.assertEqual(row_set["supplier_column_count"], 74)
                self.assertTrue(row_set["supplier_columns_retained"])
                self.assertNotIn("overlap_distribution_sorted", row_set)
        primary_g = scorecard["network_overlap"]["matrices"]["G"]["row_sets"][
            "primary_21"
        ]
        primary_i_at = scorecard["network_overlap"]["matrices"]["I_plus_A_T"][
            "row_sets"
        ]["primary_21"]
        self.section_contains(
            overlap_heading,
            "For `primary_21` with `G`, `overlap` has minimum `"
            + f6(primary_g["min"])
            + "`, median `"
            + f6(primary_g["quantiles"]["50"])
            + "` and 97.5th percentile `"
            + f6(primary_g["quantiles"]["97.5"])
            + "`; with `I + A^T`, minimum `"
            + f6(primary_i_at["min"])
            + "`, median `"
            + f6(primary_i_at["quantiles"]["50"])
            + "` and 97.5th percentile `"
            + f6(primary_i_at["quantiles"]["97.5"])
            + "`.",
        )

        interp_heading = "### Interpretation rows and switches"
        self.section_contains(
            interp_heading,
            "Applicable rows are R1 and R5; R2, R3 and R4 are not applicable and are reported alongside them.",
        )
        classification = scorecard["interpretation"]["classification"]
        self.section_contains(
            interp_heading,
            "- R1 applicable: `raw_survives_A = true` and `adjusted_ordinary = true` (`p_A = "
            + f4(classification["p_A"])
            + "`).",
        )
        self.section_contains(
            interp_heading,
            "- R2 not applicable: `B_unusual = false` and `many_draws_close = false` (`close_fraction = "
            + f6(many["close_fraction"])
            + "`).",
        )
        self.section_contains(
            interp_heading,
            "- R3 not applicable: `B_unusual = false` and `adjusted_ordinary = true`.",
        )
        self.section_contains(
            interp_heading,
            "- R4 not applicable: `B_unusual = false`.",
        )
        switches = scorecard["interpretation"]["switch_details"]
        cost_switches = switches["cost_convention_switches"]
        omission_switches = switches["omission_switches"]
        self.assertEqual(len(cost_switches), 1)
        self.assertEqual(len(omission_switches), 18)
        unique_cpas = sorted({item["omitted_cpa"] for item in omission_switches})
        self.assertEqual(unique_cpas, ["10", "20", "25", "28", "31", "68"])
        self.section_contains(
            interp_heading,
            "R5 applicable: one cost-convention switch and "
            + str(len(omission_switches))
            + " switch entries across "
            + str(len(unique_cpas))
            + " omitted CPAs ("
            + ", ".join(f"`{cpa}`" for cpa in unique_cpas)
            + ").",
        )
        cost_switch = cost_switches[0]
        values_text = "{" + ", ".join(
            f"{key}: {'true' if cost_switch['values_by_cost'][key] else 'false'}"
            for key in sorted(cost_switch["values_by_cost"])
        ) + "}"
        self.section_contains(
            interp_heading,
            "Cost switch: sample `"
            + cost_switch["sample"]
            + "`, variable `"
            + cost_switch["variable"]
            + "`, values by cost `"
            + values_text
            + "`.",
        )

        def matching_switches(
            sample_name: str,
            variable: str,
            omitted: str | None = None,
            cost: str | None = None,
            group: str | None = None,
        ) -> list[dict[str, object]]:
            return [
                item
                for item in omission_switches
                if item["sample"] == sample_name
                and item["variable"] == variable
                and (omitted is None or item["omitted_cpa"] == omitted)
                and (cost is None or item["cost_convention"] == cost)
                and (group is None or item["classification_group"] == group)
            ]

        primary_trigger_cpas = sorted(
            {
                item["omitted_cpa"]
                for item in matching_switches(
                    "primary_21", "p_B_le_0_05", group="control_b"
                )
                if item["omitted_value"] is True and item["baseline_value"] is False
            }
        )
        self.assertEqual(primary_trigger_cpas, ["10", "20", "31"])
        for cpa in primary_trigger_cpas:
            self.assertEqual(
                len(matching_switches("primary_21", "trigger", cpa, group="control_b")),
                1,
            )
        self.section_contains(
            interp_heading,
            "Omission switches for `primary_21`: omitted "
            + join_or([f"`{cpa}`" for cpa in primary_trigger_cpas])
            + " changes `p_B_le_0_05` and `trigger` from `false` to `true` (cost-independent);",
        )
        for variable in ("raw_survives_A", "survives_A_raw_level"):
            self.assertEqual(
                len(
                    matching_switches(
                        "primary_21", variable, "25", "C_imp", "control_a"
                    )
                ),
                1,
            )
        self.section_contains(
            interp_heading,
            "omitted `25` under `C_imp` changes `raw_survives_A` and `survives_A_raw_level` from `true` to `false`;",
        )
        for cost_name in COSTS:
            for variable in ("raw_survives_A", "survives_A_raw_level"):
                self.assertEqual(
                    len(
                        matching_switches(
                            "primary_21", variable, "28", cost_name, "control_a"
                        )
                    ),
                    1,
                )
        self.section_contains(
            interp_heading,
            "omitted `28` under each of `C0`, `C_tax` and `C_imp` changes `raw_survives_A` and `survives_A_raw_level` from `true` to `false`.",
        )
        for cost_name in ("C0", "C_tax"):
            for variable in ("raw_survives_A", "survives_A_raw_level"):
                self.assertEqual(
                    len(
                        matching_switches(
                            "all_eligible_74", variable, "68", cost_name, "control_a"
                        )
                    ),
                    1,
                )
        self.section_contains(
            interp_heading,
            "Omission switches for `all_eligible_74`: omitted `68` under `C0` and `C_tax` changes `raw_survives_A` and `survives_A_raw_level` from `true` to `false`.",
        )
        trigger_block = classification["trigger"]
        self.section_contains(
            interp_heading,
            "5% trigger: `"
            + ("true" if trigger_block["trigger"] else "false")
            + "` (`p_B_le_0_05 = "
            + ("true" if trigger_block["p_B_le_0_05"] else "false")
            + "`, `unrestricted_same_direction = "
            + (
                "true"
                if trigger_block["unrestricted_same_direction"]
                else "false"
            )
            + "`).",
        )

    def test_provenance_matches_stored_results(self) -> None:
        heading = "## Provenance"
        section = self.sections[heading]
        self.section_contains(
            heading,
            "Input content SHA-256 hashes are stored in the scorecard and report and serve as the immutable input revision record.",
        )
        provenance = self.scorecard["provenance"]
        tables = markdown_tables(section)
        input_table = None
        for headers, rows in tables:
            if headers == ["input", "SHA-256"]:
                input_table = rows
                break
        self.assertIsNotNone(input_table)
        assert input_table is not None
        readme_input_hashes = {
            strip_code(row["input"]): strip_code(row["SHA-256"])
            for row in input_table
        }
        self.assertEqual(readme_input_hashes, provenance["input_sha256"])
        for hash_value in provenance["input_sha256"].values():
            self.assertIn(hash_value, self.report_text)
        vintage = provenance["data_vintage"]
        self.section_contains(
            heading,
            "Data vintage: Statistics Austria 2019 input–output archive, `"
            + vintage["archive_url"]
            + "`, archive SHA-256 `"
            + vintage["archive_sha256"]
            + "`.",
        )
        extract_pairs = dict(
            re.findall(r"`(E_tab[0-9]+\.xlsx)`: `([0-9a-f]{64})`", section)
        )
        expected_extracts = {
            item["file"]: item["sha256"]
            for item in vintage["extracts"]
        }
        self.assertEqual(extract_pairs, expected_extracts)
        match = re.search(
            r"Validation inverse maximum absolute error is `([^`]+)` against threshold `([^`]+)`; the validation report contains no scores\.",
            self.norm_sections[heading],
        )
        self.assertIsNotNone(match)
        assert match is not None
        readme_error = float(match.group(1))
        readme_threshold = float(match.group(2))
        stored_error = float(vintage["validation_inverse_max_abs_error"])
        stored_threshold = float(vintage["validation_inverse_threshold"])
        self.assertTrue(
            math.isclose(readme_error, stored_error, rel_tol=1e-9, abs_tol=0.0),
            f"validation inverse error mismatch: {readme_error} vs {stored_error}",
        )
        self.assertTrue(
            math.isclose(
                readme_threshold, stored_threshold, rel_tol=1e-9, abs_tol=0.0
            )
        )
        self.assertFalse(vintage["validation_contains_scores"])
        seeds = provenance["seeds"]
        self.section_contains(
            heading,
            "Seeds are `"
            + str(seeds["control_a"])
            + "` (control A) and `"
            + str(seeds["control_b"])
            + "` (control B) with `numpy.random.Generator(numpy.random.PCG64(...))`; draw serialization is little-endian C-order int64 `tobytes()`.",
        )
        self.assertEqual(provenance["rng"]["bit_generator"], "PCG64")
        self.assertEqual(
            provenance["draw_serialization"]["serialization"],
            "little-endian C-order int64 tobytes()",
        )
        alpha_string = format(float(self.scorecard["alpha"]["value"]), ".12g")
        self.section_contains(
            heading,
            "Frozen `alpha = "
            + alpha_string
            + "` on `primary_21`, applied as `V = alpha * H` to all 74 products and both panels.",
        )
        strata_hash = self.scorecard["strata"]["assignments_sha256"]
        self.assertEqual(len(strata_hash), 64)
        self.section_contains(
            heading,
            "Strata assignments SHA-256 is `" + strata_hash + "`.",
        )
        versions = provenance["tool_versions"]
        self.section_contains(
            heading,
            "Tool versions stored in the results: Python `"
            + versions["python"]
            + "`, NumPy `"
            + versions["numpy"]
            + "`, SciPy `"
            + versions["scipy"]
            + "`, openpyxl `"
            + versions["openpyxl"]
            + "`.",
        )
        self.section_contains(
            heading,
            "Stored source `fetch_date_utc` values appear only in the provenance data vintage record; no generation timestamp or mutable generation revision identifier is stored in the compared result files.",
        )
        self.assertIn("fetch_date_utc", vintage)

        def timestamp_paths(obj: object, path: tuple[str, ...] = ()) -> list[tuple[str, ...]]:
            found: list[tuple[str, ...]] = []
            if isinstance(obj, dict):
                for key, value in obj.items():
                    new_path = path + (key,)
                    if key == "fetch_date_utc":
                        found.append(new_path)
                    found.extend(timestamp_paths(value, new_path))
            elif isinstance(obj, list):
                for index, value in enumerate(obj):
                    found.extend(timestamp_paths(value, path + (str(index),)))
            return found

        fetch_paths = timestamp_paths(self.scorecard)
        self.assertTrue(fetch_paths)
        for path in fetch_paths:
            self.assertGreaterEqual(len(path), 3)
            self.assertEqual(path[0], "provenance")
            self.assertEqual(path[1], "data_vintage")

    def test_limits_warnings_truthfulness_and_clean_vocabulary(self) -> None:
        heading = "## Limits and warnings"
        required_clauses = (
            "This is an Austrian diagnostic, not a replication of Kliman's US definitions, data period, exclusions or specifications. Independent confirmation requires later vintages or other countries.",
            "Percentile ranks and permutation p-values are conditional diagnostics unless exchangeability of the permutations is defended; it is not assumed here. Supply-chain position, imports and labour intensity can remain confounded within strata even after stratifying by domestic intermediate input share.",
            "The 5% trigger is a predeclared project decision, not a causal mechanism; it does not establish special status or causal determination.",
            "`H` and `V` are gross embodied-hour quantities that count intermediate activity repeatedly; they are not national income estimates.",
            "Foreign labour and the history of fixed capital are missing from the accounting boundary, and no independent physical unit prices are predicted.",
            "Imports, foreign labour, energy and freight are not included; energy and freight real alternatives require independent physical measures mapped to the same products and period and are not stored.",
            "No epsilon, constant or imputation is added to make logarithms or variances work; constant series and nonpositive or unavailable denominators are reported as undefined with a reason and no observation is silently dropped.",
            "In control A, any non-finite or undefined draw raw/adjusted correlation (for example a constant series on a hypothetical vintage) stops the computation with a diagnostic naming the sample, cost convention and first draw index rather than dropping or substituting the draw; E2 constant-series statistics remain undefined with reason.",
            "Leave-one-output-out results are descriptive sensitivity checks; they do not refit `alpha` or upstream quantities and keep the full upstream network and frozen draw sequences intact.",
        )
        for clause in required_clauses:
            self.section_contains(heading, clause)
        self.section_contains(
            "# Austrian diagnostic under both permutation controls",
            "The driver reads only the stored extracts under `experiments/kliman/data/` through `experiments/kliman/data/tables.py` and the frozen `experiments/kliman/data/validation_report.json`; it performs no network access and uses no external model.",
        )
        self.section_contains(
            "# Austrian diagnostic under both permutation controls",
            "The extracts, `DESIGN.md`, `validation_report.json` and `experiments/austria_stress/common/` remain unchanged by the computation.",
        )
        self.assertGreaterEqual(
            self.norm_readme.count("contains no generation timestamp"),
            2,
            "both result-file descriptions must state no generation timestamp",
        )
        self.assertIn("fetch_date_utc", self.readme)
        self.assertIsNone(
            re.search(r"\bno timestamps\b", self.readme.lower()),
            "README must not claim the blanket phrase no timestamps",
        )
        self.assertIn(
            "Stored source `fetch_date_utc` values appear only in the provenance data vintage record",
            self.norm_sections["## Provenance"],
        )
        self.assertIn(
            "stored source `fetch_date_utc` values from frozen provenance are confined to the provenance data vintage record.",
            self.norm_sections[
                "## Result files, compact digests and budgets"
            ],
        )
        self.assertNotIn(
            "generation timestamp",
            self.report_text.lower().replace(
                "no generation timestamp", ""
            ),
        )
        self.assertIn("Fetch date (UTC)", self.report_text)
        forbidden_terms = [
            "".join(("work", "flow")),
            "".join(("plan", "ner")),
            "".join(("co", "der")),
            "".join(("re", "view", "er")),
            "".join(("br", "ief")),
            "".join(("sl", "ice")),
            "".join(("con", "tract")),
            "".join(("jour", "nal")),
            "".join(("ses", "sion")),
            "".join(("a", "gent")),
            "".join(("run", "-", "path")),
        ]
        lowered = self.readme.lower()
        for term in forbidden_terms:
            self.assertIsNone(
                re.search(r"\b" + re.escape(term) + r"\b", lowered),
                "internal process vocabulary found in README",
            )
        host_pattern = re.compile(
            r"(?<![\w:])/(?:ho"
            + r"me|Us"
            + r"ers|tm"
            + r"p)/"
        )
        self.assertIsNone(
            host_pattern.search(self.readme),
            "absolute home or temporary path found in README",
        )
        self.assertNotIn("~" + "/", self.readme)
        self.assertIsNone(
            re.search(r"[A-Za-z]:\\\\", self.readme),
            "drive path found in README",
        )


if __name__ == "__main__":
    unittest.main()
