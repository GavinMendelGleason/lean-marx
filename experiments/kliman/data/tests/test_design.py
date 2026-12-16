"""DESIGN.md freezes provenance, samples, quantities, costs, strata, controls and the no-scores boundary."""

from __future__ import annotations

from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[4]
DESIGN_PATH = ROOT / "experiments" / "kliman" / "DESIGN.md"

ARCHIVE_URL = "https://www.statistik.at/fileadmin/user_upload/Online_Input-Output-Tabelle.zip"
ARCHIVE_SHA256 = "cdcd9469d0275e3d81d6193f26ce89b8f54de1d895dd5954df4b47758c71e4fe"
EXTRACT_HASHES = {
    "E_tab27.xlsx": "c716f530898700ba8b1284006f86ee374fe4c120d1d25cb8acf98d008bdf8646",
    "E_tab29.xlsx": "9855b10b8016e142786485dc2d4ed7e5bb5e4720be0b7a18c3f4312a660a9115",
    "E_tab32.xlsx": "bb3001723e65a8b4d52d4a6ddd9f263c90c844fb9309c303ca0541c7f9b8e399",
    "E_tab34.xlsx": "7208dda8e50281749cc89cdab74860e4d9a52db7704b3dc57a5a8ef2c468670f",
}


def normalized(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def section(text: str, start: str, end: str | None = None) -> str:
    begin = text.index(start)
    stop = text.index(end, begin) if end is not None else len(text)
    return normalized(text[begin:stop])


def require(condition: bool, message: str) -> None:
    assert condition, message


def contains_phrase(text: str, phrase: str) -> bool:
    return phrase in text


def require_absent(container: str, phrase: str, message: str) -> None:
    synthetic_positive = f"synthetic positive sample with {phrase} present"
    assert contains_phrase(synthetic_positive, phrase), (
        f"absence detector failed to fire on synthetic positive sample for {phrase!r}"
    )
    require(not contains_phrase(container, phrase), message)


SCORE_VALUE_PATTERN = r"\b(?:rho|correlation|p_value|p-value|score)\s*[=:]\s*[-+]?\d"


def contains_numeric_score_value(text: str) -> bool:
    return re.search(SCORE_VALUE_PATTERN, text) is not None


def main() -> int:
    text = DESIGN_PATH.read_text(encoding="utf-8")
    flat = normalized(text)

    # Provenance: archive URL, archive SHA-256, storage path and four extract hashes.
    s1 = section(text, "## 1. Provenance and vintage", "## 2.")
    require(ARCHIVE_URL in s1, "provenance section must contain the Statistics Austria archive URL")
    require(f"Archive SHA-256: `{ARCHIVE_SHA256}`" in s1, "archive SHA-256 must be paired with the archive label")
    require("extracts/statistik_austria/" in s1, "provenance must name the stored extract directory")
    require("Online_Input-Output-Tabellen/" in s1, "provenance must name the archive member directory")
    for filename, digest in EXTRACT_HASHES.items():
        require(
            f"`{filename}`, SHA-256 `{digest}`" in s1,
            f"{filename} must be paired with its archive member SHA-256",
        )

    # Accounting definitions and units.
    s2 = section(text, "## 2. Tables, accounting and units", "## 3.")
    require("`P` — basic-price gross output in euros, table 29 row 94 multiplied by 1000" in s2,
            "P must be defined as row 94 gross output in euros")
    require("`h` — direct total hours worked including self-employed, table 27 column 11 multiplied by 1000" in s2,
            "h must be defined as table 27 column 11 total hours including self-employed")
    require("`ell = h / P`" in s2, "ell must be defined as h / P")
    require("`G = L^T = ((I - A)^T)^{-1}`" in s2, "G must be defined as the transpose of the Leontief inverse")
    require("`v = G ell`" in s2, "v must be defined as G ell")
    require("`H = P * v`" in s2, "H must be defined as P * v")
    require("`V = alpha * H`" in s2, "V must be defined as alpha * H")
    require(
        "`alpha = sum_{i in primary 21} P_i / sum_{i in primary 21} H_i`" in s2,
        "alpha must be defined on the primary 21-product sample",
    )
    require(
        "computed once on the primary 21-product sample and frozen as one scalar for both the primary panel and the all-eligible 74-product panel" in s2,
        "alpha must be frozen on the primary 21 sample for both panels",
    )
    require_absent(s2, "primary 74", "alpha must not be computed on the 74-product panel")
    require("money is multiplied by 1000 to euros and hours are multiplied by 1000 to hours" in s2,
            "both table 27 hours and table 29 money must be scaled by 1000 before ratios")
    require("1000 h" in s2 and "1000 €" in s2, "table 27 and table 29 units must be stated")
    require("maximum absolute elementwise difference must be below `1e-7`" in s2,
            "table 34 inverse check threshold must be 1e-7")
    require("preserve leading zeroes" in s2, "trimmed CPA strings must preserve leading zeroes")
    require("all 74 product codes are verified across tables 27, 29, 32 and 34" in s2,
            "all 74 CPA codes must be verified across the four tables")

    # Samples, exclusions and upstream retention.
    s3 = section(text, "## 3. Samples and exclusions", "## 4.")
    require(
        re.search(
            r"\*\*Primary scored sample:\*\* the 21 CPA product groups `10`, `13`[–-]`18` and `20`[–-]`33`",
            s3,
        )
        is not None,
        "primary scored sample must be the 21 CPA product groups 10, 13-18, 20-33",
    )
    require("**Predeclared all-eligible panel:** all 74 products" in s3,
            "all-eligible panel must be all 74 products")
    require(
        re.search(
            r"\*\*Upstream retention:\*\* combined group `11-12` and combined group `19` remain in upstream calculations",
            s3,
        )
        is not None,
        "combined groups 11-12 and 19 must remain in upstream calculations",
    )
    require("not removed from any 74-product matrix or propagation" in s3,
            "11-12 and 19 must stay in every 74-product matrix")
    require("**Zero self-employed hours:** 21 of the 74 products report zero self-employed hours" in s3,
            "the 21 zero self-employed hours products must be recorded")
    require("not exclusions" in s3 and "no arbitrary positive constant is added" in s3,
            "zero self-employed hours are recorded and no positive constant is added for logs")

    # Cost proxy, recomputations, separate reporting and denominator rule.
    s4 = section(text, "## 4. Cost proxy and recomputations", "## 5.")
    require("**Primary cost proxy `C0`:** `C0 = row86 + rows87 + rows88 + row91`" in s4,
            "C0 must be row86 + rows87 + rows88 + row91")
    require("Employee compensation is rows 87 + 88" in s4,
            "employee compensation must be rows 87 + 88")
    require("`C_tax = C0 + row89 + row90`" in s4,
            "C_tax must add net production taxes rows 89 + 90 to C0")
    require("row 90 is other subsidies on production stored negative; the sum is net production taxes and is added as reported, not sign-flipped" in s4,
            "row 90 negative sign must be kept in C_tax")
    require("`C_imp = C0 + impute_comp`" in s4,
            "C_imp must be C0 + impute_comp")
    require("`impute_comp = ((row87 + row88) / employee_hours) * self_employed_hours`" in s4,
            "impute_comp must use compensation per employee hour times self-employed hours")
    require("compensation per employee hour in the same product" in s4,
            "imputation must use the same product's compensation per employee hour")
    require("zero self-employed hours has a zero imputation contribution" in s4,
            "zero self-employed hours must have zero imputation contribution")
    require(
        "Net production taxes (rows 89 + 90) and mixed income/operating surplus (row 92) are reported separately for every product and are not silently absorbed into a proxy" in s4,
        "net production taxes and operating surplus row 92 must be reported separately",
    )
    require("fixed ex ante as `C0`; no proxy is selected by correlation" in s4,
            "C0 must be fixed ex ante without correlation selection")
    for denominator_label in ("`P` (gross output", "`h` (total hours", "employee hours (table 27 column 10)"):
        require(denominator_label in s4, f"denominator {denominator_label!r} must be listed")
    require("`C0`, `C_tax` and `C_imp`" in s4, "cost denominators C0, C_tax and C_imp must be listed")
    require("If a required denominator is nonpositive or unavailable" in s4,
            "the nonpositive/unavailable denominator rule must be stated")
    require("marked unavailable and recorded in `validation_report.json`" in s4,
            "unavailable denominators must be recorded in the validation report")
    require("not imputed, not replaced by a default, not offset by an epsilon or small positive constant, and no log is taken of it" in s4,
            "unavailable denominators must not be imputed or offset by an epsilon")

    # Fixed strata.
    s5 = section(text, "## 5. Fixed strata", "## 6.")
    require("`s_j = table29 row82_j / table29 row94_j`" in s5,
            "strata share must be row82 / row94 from table 29")
    require("ascending by the pair `(s_j, trimmed CPA string)`" in s5,
            "strata sort key must be (s_j, trimmed CPA string)")
    require("ascending CPA string breaks any tie in `s_j` deterministically" in s5,
            "CPA string must break ties in ascending order")
    require("Assign rank `r = 0, 1, ..., 73`" in s5,
            "strata ranks must run 0..73")
    require("Assign stratum `1 + floor(4 * r / 74)`" in s5,
            "stratum must be 1 + floor(4 * r / 74)")
    require("sizes 19, 18, 19 and 18" in s5,
            "strata sizes must be 19, 18, 19, 18")
    require(
        "Combined `11-12` and refining `19` remain in the upstream tables and receive strata with the other products" in s5,
        "11-12 and 19 must receive strata with the other products",
    )
    require("published in `validation_report.json` before any scoring" in s5,
            "strata assignments must be published before scoring")

    # E2 statistics and control A.
    s6 = section(text, "## 6. E2 statistics and control A", "## 7.")
    for phrase in (
        "raw level correlation of `P` with `V`",
        "raw log correlation of `log P` with `log V`",
        "adjusted level correlation of `P` with `V/C`",
        "adjusted log correlation of `log P` with `log(V/C)`",
        "`D = sd(e) = sd(log(P/V))`",
        "maximum relative deviation `max_i |P_i/V_i - 1|`",
        "`S(x)`, `S(y)`, `S(e)`",
        "K2 bound",
        "constant-series and numerical near-degeneracy flags",
        "regression of `log P` on `log V` and `log C` with an intercept, with a rank check of the design matrix",
        "ratio or adjusted-margin regression is reported separately",
    ):
        require(phrase in s6, f"statistics list must contain: {phrase}")

    control_a = section(text, "### Control A", "## 7.")
    require("Hold `P` and `C` fixed" in control_a,
            "control A must hold P and C fixed")
    require("`x = log(V/C)`" in control_a,
            "control A must permute x = log(V/C)")
    require("`V*_i = C_i * exp(x_{sigma(i)})`" in control_a,
            "control A must form V* = C exp(x_sigma)")
    require("`E_sigma D(P, V*)^2 = Var(x) + Var(y)`" in control_a,
            "control A must state E_sigma D(P,V*)^2 = Var(x) + Var(y)")
    require("`E_sigma D(P, V*)^2 - D(P, V)^2 = 2 Cov(x, y)`" in control_a,
            "control A must state E_sigma D^2 - D(P,V)^2 = 2 Cov(x,y)")
    require("reported as one test and not double-counted as two findings" in control_a,
            "control A's two rankings must be reported as one test")
    require("`9999` draws, NumPy `PCG64`, seed `3519`" in control_a,
            "control A must carry seed 3519 with 9999 draws and PCG64")
    require_absent(control_a, "3520",
                   "control B's seed 3520 must not appear in the control A section")

    # E3 control B, reproduction parameters and 5% trigger.
    s7 = section(text, "## 7. E3 control B and decision rule", "## 8.")
    require("seed `3519` for control A and seed `3520` for control B" in s7,
            "reproduction section must pair seed 3519 with control A and 3520 with control B")
    require_absent(s7, "seed `3520` for control A", "seed pairings must not be swapped")
    require_absent(s7, "seed `3519` for control B", "seed pairings must not be swapped")
    require("`9999` draws for each control, NumPy `PCG64`" in s7,
            "both controls must use 9999 draws and NumPy PCG64")
    require("`(1 + #{D* <= D_obs}) / 10000`" in s7,
            "p-value must be (1 + #{D* <= D_obs}) / 10000")
    require("within-stratum shuffles using the published fixed quartile strata" in s7,
            "control B primary must shuffle within published strata")
    require("unrestricted 74-way permutations as a sensitivity check" in s7,
            "control B must include unrestricted 74-way shuffles as sensitivity")
    require("`G = I` and `G = I + A^T` on the same draws" in s7,
            "network diagnostic must repeat with G = I and G = I + A^T on the same draws")
    require("`tau(W) = 1 - min_{i,k} sum_j min(W_ij, W_kj)`" in s7,
            "network diagnostic must publish tau(W)")
    require("least-overlapping row pair" in s7,
            "network diagnostic must publish the least-overlapping row pair")
    require("distribution of pairwise row overlap" in s7,
            "network diagnostic must publish the pairwise overlap distribution")
    require("retain all supplier columns" in s7,
            "restricting W rows to scored outputs must retain all supplier columns")
    require("reference `c = 1`" in s7 and "`H(G b, G c)`" in s7,
            "control B must declare c = 1 reference and evaluate H(G b, G c)")
    require("leave-one-output-out sensitivity" in s7,
            "control B must report leave-one-output-out sensitivity")
    require(
        "**Predeclared 5% trigger:** use the lower 5% tail under the primary control B" in s7,
        "predeclared trigger must be the lower 5% tail under primary control B",
    )
    require("require the same direction against the unrestricted 74-way median" in s7,
            "5% trigger must require the same direction against the unrestricted 74-way median")

    # Design-first / no-scores boundary.
    s8 = section(text, "## 8. What the source inventory records")
    require("contains no computed scores or results" in flat[:600],
            "document must declare it contains no computed scores or results")
    require("It contains no scores, correlations, control results or p-values." in s8,
            "source inventory section must declare no scores, correlations, controls or p-values")
    require(
        "No scoring, correlation, control computation, scorecard or result is produced by E1." in s8,
        "document must state E1 produces no scoring, correlation, control or result",
    )
    for synthetic_positive in (
        "synthetic sample: score = 0.42",
        "synthetic sample: correlation: -0.3",
        "synthetic sample: p_value=0.05",
    ):
        assert contains_numeric_score_value(synthetic_positive), (
            "numeric-score detector failed to fire on synthetic positive sample "
            f"{synthetic_positive!r}"
        )
    require(
        not contains_numeric_score_value(flat),
        "document must not report computed numeric score, correlation or p-value values",
    )

    print(
        "ok: DESIGN.md freezes provenance, samples, quantities, costs, strata, "
        "statistics, control A/B parameters, 5% trigger and the no-scores boundary"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
