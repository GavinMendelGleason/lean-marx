#!/usr/bin/env python3
"""Reproduce the Austria energy-stress pilot from the stored extracts.

The script is both runnable (``python pilot.py`` with the repository root's
dependencies available) and importable.  It reads only the extracts stored
next to this file, computes the direct, common-mix, one-tier and all-tier
utility exposures, scores them against the stored Eurostat price and volume
outcomes, and prints a deterministic report mirroring handoff sections 1-3.
Every published number is compared with the observed value at its printed
precision; a mismatch is reported with its cause and makes the script exit
nonzero.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.austria_stress.common import (
    MANUFACTURING_DIVISIONS,
    annual_mean,
    load_product_table,
    manufacturing_crosswalk,
    read_eurostat_extract,
)

EXTRACT_DIR = Path(__file__).resolve().parent / "extracts"
TABLE32_PATH = EXTRACT_DIR / "statistik_austria" / "E_tab32.xlsx"
TABLE34_PATH = EXTRACT_DIR / "statistik_austria" / "E_tab34.xlsx"
PRICE_EXTRACT_PATH = EXTRACT_DIR / "eurostat" / "sts_inppd_m.json"
VOLUME_EXTRACT_PATH = EXTRACT_DIR / "eurostat" / "sts_inpr_m.json"

UTILITY_PRODUCT_CODE = "35"
FOOD_DIVISION = "C10"
PRINTING_DIVISION = "C18"
PAPER_DIVISION = "C17"
UTILITY_DIVISION = "D35"
AGRICULTURE_PRODUCT_CODE = "01"
PAPER_PRODUCT_CODE = "17"

ANNUAL_WINDOWS: tuple[tuple[int, int], ...] = (
    (2017, 2016),
    (2018, 2017),
    (2019, 2018),
    (2022, 2020),
    (2023, 2022),
)

TABLE34_DISCREPANCY_THRESHOLD = 7e-11


@dataclass(frozen=True)
class ExposureAnalysis:
    """Coefficient matrices and exposure vectors for the product-35 shock."""

    product_codes: tuple[str, ...]
    crosswalk: dict[str, int]
    utility_index: int
    non_utility_indices: tuple[int, ...]
    full_array: np.ndarray
    B: np.ndarray
    d: np.ndarray
    one_tier: np.ndarray
    all_tier: np.ndarray
    common_mix_B: np.ndarray
    common_mix: np.ndarray
    division_direct: np.ndarray
    division_common_mix: np.ndarray
    division_one_tier: np.ndarray
    division_all_tier: np.ndarray


def common_mix_matrix(B: np.ndarray) -> np.ndarray:
    """Return the common-supplier-mix synthetic coefficient matrix.

    Column sums ``s_j`` and row sums ``q_i`` are taken unweighted; the returned
    matrix ``q s^T`` has the same unweighted row and column sums as ``B``.
    """

    matrix = np.asarray(B, dtype=np.float64)
    if matrix.ndim != 2 or matrix.size == 0:
        raise ValueError(
            f"common_mix_matrix expects a nonempty 2-D array, got shape {matrix.shape}"
        )
    if not np.all(np.isfinite(matrix)):
        raise ValueError("common_mix_matrix expects a finite matrix")
    total = float(matrix.sum())
    if total == 0.0:
        raise ValueError("common_mix_matrix requires a nonzero matrix total")
    s = matrix.sum(axis=0)
    q = matrix.sum(axis=1) / matrix.sum()
    return np.outer(q, s)


def _division_vector(
    values: np.ndarray,
    crosswalk: dict[str, int],
    non_utility_indices: tuple[int, ...],
) -> np.ndarray:
    position = {full: k for k, full in enumerate(non_utility_indices)}
    return np.array(
        [values[position[crosswalk[division]]] for division in MANUFACTURING_DIVISIONS],
        dtype=np.float64,
    )


def compute_exposures(
    full_array: np.ndarray,
    product_codes: tuple[str, ...],
    utility_code: str = UTILITY_PRODUCT_CODE,
) -> ExposureAnalysis:
    """Compute direct, common-mix, one-tier and all-tier product-35 exposures."""

    matrix = np.asarray(full_array, dtype=np.float64)
    codes = tuple(str(code).strip() for code in product_codes)
    if matrix.shape != (len(codes), len(codes)):
        raise ValueError(
            f"coefficient matrix shape {matrix.shape} does not match "
            f"{len(codes)} product codes"
        )
    matches = [index for index, code in enumerate(codes) if code == utility_code]
    if len(matches) != 1:
        raise ValueError(
            f"expected exactly one product code {utility_code!r}, found {matches}"
        )
    utility_index = matches[0]
    non_utility_indices = tuple(i for i in range(len(codes)) if i != utility_index)
    crosswalk = manufacturing_crosswalk(codes)

    B = matrix[np.ix_(non_utility_indices, non_utility_indices)]
    d = matrix[utility_index, non_utility_indices]
    identity = np.eye(len(non_utility_indices))

    common_mix_B = common_mix_matrix(B)
    one_tier = d + B.T @ d
    all_tier = np.linalg.solve(identity - B.T, d)
    common_mix = np.linalg.solve(identity - common_mix_B.T, d)

    return ExposureAnalysis(
        product_codes=codes,
        crosswalk=crosswalk,
        utility_index=utility_index,
        non_utility_indices=non_utility_indices,
        full_array=matrix,
        B=B,
        d=d,
        one_tier=one_tier,
        all_tier=all_tier,
        common_mix_B=common_mix_B,
        common_mix=common_mix,
        division_direct=_division_vector(d, crosswalk, non_utility_indices),
        division_common_mix=_division_vector(common_mix, crosswalk, non_utility_indices),
        division_one_tier=_division_vector(one_tier, crosswalk, non_utility_indices),
        division_all_tier=_division_vector(all_tier, crosswalk, non_utility_indices),
    )


def rows_by_division(extract) -> dict[str, object]:
    """Index an Eurostat extract's rows by their ``nace_r2`` division code."""

    rows: dict[str, object] = {}
    for row in extract.rows:
        division = row.dimensions.get("nace_r2")
        if division is None:
            continue
        if division in rows:
            raise ValueError(f"duplicate nace_r2 row {division!r} in extract")
        rows[division] = row
    missing = [d for d in MANUFACTURING_DIVISIONS if d not in rows]
    if missing:
        raise ValueError(f"Eurostat extract is missing divisions: {', '.join(missing)}")
    return rows


def percentage_change(values: dict[str, float], later_year: int, earlier_year: int) -> float:
    """Percentage change of annual means, using complete twelve-month years."""

    earlier = annual_mean(values, earlier_year)
    if earlier == 0.0:
        raise ValueError(f"annual mean for {earlier_year} is zero")
    later = annual_mean(values, later_year)
    return (later / earlier - 1.0) * 100.0


def price_outcomes(rows_by_code: dict[str, object]) -> np.ndarray:
    """Domestic producer price percentage change, 2022 vs 2021, per division."""

    return np.array(
        [
            percentage_change(rows_by_code[division].values, 2022, 2021)
            for division in MANUFACTURING_DIVISIONS
        ],
        dtype=np.float64,
    )


def volume_outcomes(rows_by_code: dict[str, object]) -> np.ndarray:
    """Negative production-volume percentage change, 2023 vs 2021, per division."""

    return np.array(
        [
            -percentage_change(rows_by_code[division].values, 2023, 2021)
            for division in MANUFACTURING_DIVISIONS
        ],
        dtype=np.float64,
    )


def spearman_score(exposure: np.ndarray, outcome: np.ndarray) -> float:
    """Spearman rank correlation across the same divisions for both vectors."""

    exposure_array = np.asarray(exposure, dtype=np.float64)
    outcome_array = np.asarray(outcome, dtype=np.float64)
    if exposure_array.shape != outcome_array.shape:
        raise ValueError(
            f"exposure shape {exposure_array.shape} does not match "
            f"outcome shape {outcome_array.shape}"
        )
    return float(spearmanr(exposure_array, outcome_array).statistic)


def leave_one_out_differences(
    full: np.ndarray,
    direct: np.ndarray,
    outcome: np.ndarray,
) -> list[tuple[str, float]]:
    """Full-minus-direct Spearman difference omitting each division in turn."""

    full_array = np.asarray(full, dtype=np.float64)
    direct_array = np.asarray(direct, dtype=np.float64)
    outcome_array = np.asarray(outcome, dtype=np.float64)
    count = len(MANUFACTURING_DIVISIONS)
    results: list[tuple[str, float]] = []
    for index, division in enumerate(MANUFACTURING_DIVISIONS):
        keep = np.ones(count, dtype=bool)
        keep[index] = False
        difference = spearman_score(full_array[keep], outcome_array[keep]) - spearman_score(
            direct_array[keep], outcome_array[keep]
        )
        results.append((division, difference))
    return results


def descending_ranks(values: np.ndarray) -> np.ndarray:
    """Ranks with 1 assigned to the largest value."""

    array = np.asarray(values, dtype=np.float64)
    order = np.argsort(-array, kind="stable")
    ranks = np.empty(len(array), dtype=int)
    ranks[order] = np.arange(1, len(array) + 1)
    return ranks


def immediate_supplier_share(
    B: np.ndarray,
    d: np.ndarray,
    h: np.ndarray,
    supplier_position: int,
    customer_position: int,
) -> float:
    """Share of a customer's indirect exposure attributable to one supplier."""

    indirect = float(h[customer_position] - d[customer_position])
    if indirect == 0.0:
        raise ValueError("customer has zero indirect exposure")
    contribution = float(B[supplier_position, customer_position] * h[supplier_position])
    return contribution / indirect


def _format_number(value: float, spec: str) -> str:
    number = float(value)
    if number == 0.0:
        number = 0.0
    return format(number, spec)


@dataclass(frozen=True)
class PublishedCheck:
    """One published handoff number compared with the observed value."""

    label: str
    observed: str
    published: str
    matches: bool
    cause: str


@dataclass(frozen=True)
class PilotResults:
    exposures: ExposureAnalysis
    price_rows: dict[str, object]
    volume_rows: dict[str, object]
    price_outcome: np.ndarray
    volume_outcome: np.ndarray
    scores: dict[str, tuple[float, float]]
    loo_price: list[tuple[str, float]]
    loo_volume: list[tuple[str, float]]
    windows: list[tuple[int, int, float, float, float]]
    table34_discrepancy: float
    spectral_radius: float
    utility_price_rise: float
    paper_price_rise: float
    food_direct_share: float
    food_all_tier_sensitivity: float
    printing_direct_share: float
    printing_all_tier_sensitivity: float
    food_direct_rank: int
    food_full_rank: int
    printing_direct_rank: int
    printing_full_rank: int
    food_price_rise: float
    food_price_rank: int
    printing_price_rise: float
    printing_price_rank: int
    food_direct_cents_per_euro: float
    food_all_tier_coefficient: float
    food_pressure: float
    agriculture_indirect_share: float
    paper_indirect_share: float


def compute_results() -> PilotResults:
    """Load the stored extracts and compute every pilot quantity."""

    table32 = load_product_table(TABLE32_PATH)
    table34 = load_product_table(TABLE34_PATH)
    if tuple(table32.product_codes) != tuple(table34.product_codes):
        raise ValueError("stored tables 32 and 34 have different product codes")
    exposures = compute_exposures(table32.coefficients, table32.product_codes)

    price_extract = read_eurostat_extract(PRICE_EXTRACT_PATH)
    volume_extract = read_eurostat_extract(VOLUME_EXTRACT_PATH)
    price_rows = rows_by_division(price_extract)
    volume_rows = rows_by_division(volume_extract)
    price_outcome = price_outcomes(price_rows)
    volume_outcome = volume_outcomes(volume_rows)

    scores = {
        "direct": (
            spearman_score(exposures.division_direct, price_outcome),
            spearman_score(exposures.division_direct, volume_outcome),
        ),
        "common_mix": (
            spearman_score(exposures.division_common_mix, price_outcome),
            spearman_score(exposures.division_common_mix, volume_outcome),
        ),
        "one_tier": (
            spearman_score(exposures.division_one_tier, price_outcome),
            spearman_score(exposures.division_one_tier, volume_outcome),
        ),
        "all_tier": (
            spearman_score(exposures.division_all_tier, price_outcome),
            spearman_score(exposures.division_all_tier, volume_outcome),
        ),
    }

    loo_price = leave_one_out_differences(
        exposures.division_all_tier, exposures.division_direct, price_outcome
    )
    loo_volume = leave_one_out_differences(
        exposures.division_all_tier, exposures.division_direct, volume_outcome
    )

    windows: list[tuple[int, int, float, float, float]] = []
    for later_year, earlier_year in ANNUAL_WINDOWS:
        window_outcome = np.array(
            [
                percentage_change(
                    price_rows[division].values, later_year, earlier_year
                )
                for division in MANUFACTURING_DIVISIONS
            ],
            dtype=np.float64,
        )
        direct_score = spearman_score(exposures.division_direct, window_outcome)
        all_score = spearman_score(exposures.division_all_tier, window_outcome)
        windows.append(
            (later_year, earlier_year, direct_score, all_score, all_score - direct_score)
        )

    utility_index = exposures.utility_index
    inverse_full = np.linalg.inv(np.eye(len(exposures.product_codes)) - exposures.full_array)
    normalized_row = (
        inverse_full[utility_index, exposures.non_utility_indices]
        / inverse_full[utility_index, utility_index]
    )
    official_row = (
        table34.coefficients[utility_index, exposures.non_utility_indices]
        / table34.coefficients[utility_index, utility_index]
    )
    table34_discrepancy = float(np.max(np.abs(normalized_row - official_row)))
    spectral_radius = float(np.max(np.abs(np.linalg.eigvals(exposures.full_array))))

    utility_price_rise = percentage_change(
        price_rows[UTILITY_DIVISION].values, 2022, 2021
    )
    paper_price_rise = percentage_change(price_rows[PAPER_DIVISION].values, 2022, 2021)

    division_position = {
        division: index for index, division in enumerate(MANUFACTURING_DIVISIONS)
    }
    direct_ranks = descending_ranks(exposures.division_direct)
    full_ranks = descending_ranks(exposures.division_all_tier)
    price_ranks = descending_ranks(price_outcome)

    food_position = division_position[FOOD_DIVISION]
    printing_position = division_position[PRINTING_DIVISION]

    n_position = {
        full: k for k, full in enumerate(exposures.non_utility_indices)
    }
    food_product_position = n_position[exposures.crosswalk[FOOD_DIVISION]]
    printing_product_position = n_position[exposures.crosswalk[PRINTING_DIVISION]]
    agriculture_position = n_position[
        exposures.product_codes.index(AGRICULTURE_PRODUCT_CODE)
    ]
    paper_position = n_position[exposures.product_codes.index(PAPER_PRODUCT_CODE)]

    agriculture_indirect_share = immediate_supplier_share(
        exposures.B,
        exposures.d,
        exposures.all_tier,
        agriculture_position,
        food_product_position,
    )
    paper_indirect_share = immediate_supplier_share(
        exposures.B,
        exposures.d,
        exposures.all_tier,
        paper_position,
        printing_product_position,
    )
    food_pressure = float(exposures.all_tier[food_product_position]) * utility_price_rise

    return PilotResults(
        exposures=exposures,
        price_rows=price_rows,
        volume_rows=volume_rows,
        price_outcome=price_outcome,
        volume_outcome=volume_outcome,
        scores=scores,
        loo_price=loo_price,
        loo_volume=loo_volume,
        windows=windows,
        table34_discrepancy=table34_discrepancy,
        spectral_radius=spectral_radius,
        utility_price_rise=utility_price_rise,
        paper_price_rise=paper_price_rise,
        food_direct_share=float(exposures.division_direct[food_position] * 100.0),
        food_all_tier_sensitivity=float(
            exposures.division_all_tier[food_position] * 100.0
        ),
        printing_direct_share=float(exposures.division_direct[printing_position] * 100.0),
        printing_all_tier_sensitivity=float(
            exposures.division_all_tier[printing_position] * 100.0
        ),
        food_direct_rank=int(direct_ranks[food_position]),
        food_full_rank=int(full_ranks[food_position]),
        printing_direct_rank=int(direct_ranks[printing_position]),
        printing_full_rank=int(full_ranks[printing_position]),
        food_price_rise=float(price_outcome[food_position]),
        food_price_rank=int(price_ranks[food_position]),
        printing_price_rise=float(price_outcome[printing_position]),
        printing_price_rank=int(price_ranks[printing_position]),
        food_direct_cents_per_euro=float(
            exposures.d[food_product_position] * 100.0
        ),
        food_all_tier_coefficient=float(exposures.all_tier[food_product_position]),
        food_pressure=food_pressure,
        agriculture_indirect_share=float(agriculture_indirect_share),
        paper_indirect_share=float(paper_indirect_share),
    )


def build_published_checks(results: PilotResults) -> list[PublishedCheck]:
    """Bind every handoff sections 1-3 number to its observed value."""

    exposure_cause = (
        "stored extracts E_tab32.xlsx/E_tab34.xlsx or the exposure computation "
        "(A, B, d, transpose solve, common-mix substitution)"
    )
    price_cause = (
        "stored extract sts_inppd_m.json (2021/2022 annual means of nace_r2 rows, "
        "all twelve months) or the Spearman/percentage-change computation"
    )
    volume_cause = (
        "stored extract sts_inpr_m.json (2021/2023 annual means of nace_r2 rows, "
        "all twelve months) or the Spearman/percentage-change computation"
    )
    decomposition_cause = (
        "stored extract E_tab32.xlsx or the immediate-supplier decomposition "
        "B[i,j]*h[i]/(h[j]-d[j])"
    )
    table34_cause = (
        "stored extracts E_tab32.xlsx/E_tab34.xlsx or the inverse normalized-row "
        "computation L[e,j]/L[e,e]"
    )
    pressure_cause = (
        "stored extract sts_inppd_m.json (D35 2021/2022 annual means) or E_tab32.xlsx "
        "all-tier food coefficient"
    )

    checks: list[PublishedCheck] = []

    def numeric(label, observed, published, spec, cause):
        if spec.endswith("d"):
            observed_text = format(int(observed), spec)
            published_text = format(int(published), spec)
        else:
            observed_text = _format_number(observed, spec)
            published_text = _format_number(published, spec)
        checks.append(
            PublishedCheck(
                label=label,
                observed=observed_text,
                published=published_text,
                matches=observed_text == published_text,
                cause=cause,
            )
        )

    numeric(
        "Price score: direct utility share d",
        results.scores["direct"][0],
        0.622,
        ".3f",
        exposure_cause,
    )
    numeric(
        "Volume score: direct utility share d",
        results.scores["direct"][1],
        0.591,
        ".3f",
        exposure_cause,
    )
    numeric(
        "Price score: common supplier mix",
        results.scores["common_mix"][0],
        0.688,
        ".3f",
        exposure_cause,
    )
    numeric(
        "Volume score: common supplier mix",
        results.scores["common_mix"][1],
        0.566,
        ".3f",
        exposure_cause,
    )
    numeric(
        "Price score: one supplier tier d + B.T d",
        results.scores["one_tier"][0],
        0.697,
        ".3f",
        exposure_cause,
    )
    numeric(
        "Volume score: one supplier tier d + B.T d",
        results.scores["one_tier"][1],
        0.553,
        ".3f",
        exposure_cause,
    )
    numeric(
        "Price score: all domestic tiers h",
        results.scores["all_tier"][0],
        0.697,
        ".3f",
        exposure_cause,
    )
    numeric(
        "Volume score: all domestic tiers h",
        results.scores["all_tier"][1],
        0.553,
        ".3f",
        exposure_cause,
    )
    numeric(
        "Common-mix remaining price-rank advantage (full - mix)",
        results.scores["all_tier"][0] - results.scores["common_mix"][0],
        0.009,
        ".3f",
        exposure_cause,
    )
    numeric(
        "Full-minus-direct price score difference",
        results.scores["all_tier"][0] - results.scores["direct"][0],
        0.075,
        "+.3f",
        exposure_cause,
    )
    numeric(
        "Full-minus-direct volume score difference",
        results.scores["all_tier"][1] - results.scores["direct"][1],
        -0.038,
        ".3f",
        exposure_cause,
    )
    price_values = [value for _, value in results.loo_price]
    volume_values = [value for _, value in results.loo_volume]
    numeric(
        "Leave-one-out price difference minimum",
        min(price_values),
        0.036,
        "+.3f",
        price_cause,
    )
    numeric(
        "Leave-one-out price difference maximum",
        max(price_values),
        0.089,
        "+.3f",
        price_cause,
    )
    volume_all_negative = all(value < 0.0 for value in volume_values)
    checks.append(
        PublishedCheck(
            label="Leave-one-out volume difference negative in every omission",
            observed="yes" if volume_all_negative else "no",
            published="yes",
            matches=volume_all_negative,
            cause=volume_cause,
        )
    )

    published_windows = {
        (2017, 2016): (0.000, 0.005, 0.005),
        (2018, 2017): (0.356, 0.404, 0.048),
        (2019, 2018): (-0.330, -0.225, 0.105),
        (2022, 2020): (0.682, 0.743, 0.061),
        (2023, 2022): (-0.383, -0.344, 0.039),
    }
    for later_year, earlier_year, direct_score, all_score, difference in results.windows:
        published_direct, published_all, published_difference = published_windows[
            (later_year, earlier_year)
        ]
        numeric(
            f"Window {later_year} vs {earlier_year}: direct price score",
            direct_score,
            published_direct,
            ".3f",
            price_cause,
        )
        numeric(
            f"Window {later_year} vs {earlier_year}: all-tier price score",
            all_score,
            published_all,
            ".3f",
            price_cause,
        )
        numeric(
            f"Window {later_year} vs {earlier_year}: price score difference",
            difference,
            published_difference,
            "+.3f",
            price_cause,
        )

    numeric(
        "Food C10 direct share (%)",
        results.food_direct_share,
        1.65,
        ".2f",
        exposure_cause,
    )
    numeric(
        "Food C10 all-tier sensitivity (%)",
        results.food_all_tier_sensitivity,
        2.71,
        ".2f",
        exposure_cause,
    )
    numeric(
        "Food C10 direct rank",
        results.food_direct_rank,
        7,
        "d",
        exposure_cause,
    )
    numeric(
        "Food C10 full rank",
        results.food_full_rank,
        5,
        "d",
        exposure_cause,
    )
    numeric(
        "Food C10 observed price rise (%)",
        results.food_price_rise,
        14.70,
        ".2f",
        price_cause,
    )
    numeric(
        "Food C10 observed price rank",
        results.food_price_rank,
        4,
        "d",
        price_cause,
    )
    numeric(
        "Printing C18 direct share (%)",
        results.printing_direct_share,
        1.45,
        ".2f",
        exposure_cause,
    )
    numeric(
        "Printing C18 all-tier sensitivity (%)",
        results.printing_all_tier_sensitivity,
        2.21,
        ".2f",
        exposure_cause,
    )
    numeric(
        "Printing C18 direct rank",
        results.printing_direct_rank,
        10,
        "d",
        exposure_cause,
    )
    numeric(
        "Printing C18 full rank",
        results.printing_full_rank,
        7,
        "d",
        exposure_cause,
    )
    numeric(
        "Printing C18 observed price rise (%)",
        results.printing_price_rise,
        2.82,
        ".2f",
        price_cause,
    )
    numeric(
        "Printing C18 observed price rank",
        results.printing_price_rank,
        14,
        "d",
        price_cause,
    )
    numeric(
        "Agriculture share of food indirect exposure (%)",
        results.agriculture_indirect_share * 100.0,
        48.6,
        ".1f",
        decomposition_cause,
    )
    numeric(
        "Paper share of printing indirect exposure (%)",
        results.paper_indirect_share * 100.0,
        55.6,
        ".1f",
        decomposition_cause,
    )
    numeric(
        "Paper C17 price rise 2022 vs 2021 (%)",
        results.paper_price_rise,
        28.52,
        ".2f",
        price_cause,
    )
    numeric(
        "Utility D35 price rise 2022 vs 2021 (%)",
        results.utility_price_rise,
        49.35,
        ".2f",
        price_cause,
    )
    numeric(
        "Food C10 direct utility share (cents per euro)",
        results.food_direct_cents_per_euro,
        1.648,
        ".3f",
        exposure_cause,
    )
    numeric(
        "Food C10 all-tier coefficient per euro",
        results.food_all_tier_coefficient,
        0.02705,
        ".5f",
        exposure_cause,
    )
    pressure_matches = abs(results.food_pressure - 1.34) <= 0.01
    checks.append(
        PublishedCheck(
            label="Food modelled cost pressure (percentage points, about 1.34)",
            observed=_format_number(results.food_pressure, ".3f"),
            published="1.34",
            matches=pressure_matches,
            cause=pressure_cause,
        )
    )
    checks.append(
        PublishedCheck(
            label="Table 34 max absolute discrepancy below 7e-11",
            observed=format(results.table34_discrepancy, ".3e"),
            published="< 7e-11",
            matches=results.table34_discrepancy < TABLE34_DISCREPANCY_THRESHOLD,
            cause=table34_cause,
        )
    )
    numeric(
        "Spectral radius of A",
        results.spectral_radius,
        0.616,
        ".3f",
        table34_cause,
    )
    return checks


def format_report(results: PilotResults) -> str:
    """Render the deterministic plain-text report."""

    lines: list[str] = []
    append = lines.append

    append("Austria energy-stress pilot")
    append("===========================")
    append("")
    append("Design (software assumptions and data sources)")
    append("----------------------------------------------")
    append(
        f"Input structure: Statistics Austria 2019 table 32, domestic inputs at "
        f"basic prices, {len(results.exposures.product_codes)} products"
    )
    append(
        f"Stress: product {UTILITY_PRODUCT_CODE} price change = 1 unit "
        f"(treated as external); observed domestic PPI rise 2021->2022: "
        f"{results.utility_price_rise:.2f}%"
    )
    append(
        "Primary outcome: domestic producer price percentage change, "
        "2022 annual mean over 2021"
    )
    append(
        "Secondary outcome: negative calendar-adjusted production volume "
        "percentage change, 2023 annual mean over 2021"
    )
    append(
        f"Population: {len(MANUFACTURING_DIVISIONS)} matched manufacturing "
        f"divisions, equal weight, same sample for both outcomes"
    )
    append("")

    append("Exposure network (product 35 shock)")
    append("-----------------------------------")
    append(f"Product {UTILITY_PRODUCT_CODE} index: {results.exposures.utility_index}")
    append(f"Remaining products N: {len(results.exposures.non_utility_indices)}")
    append(
        "Food C10 direct domestic utility share: "
        f"{results.food_direct_cents_per_euro:.3f} cents per euro"
    )
    append(
        "Table 34 max absolute discrepancy: "
        f"{results.table34_discrepancy:.3e} "
        f"(threshold < {TABLE34_DISCREPANCY_THRESHOLD:.0e})"
    )
    append(f"Spectral radius of A: {results.spectral_radius:.3f}")
    append("")

    append("Exposure scores (Spearman rank correlation)")
    append("-------------------------------------------")
    append(f"{'Exposure':<34} {'Price':>8} {'Volume':>8}")
    score_rows = (
        ("Direct utility share d", "direct"),
        ("Common supplier mix", "common_mix"),
        ("Direct plus one tier d + B.T d", "one_tier"),
        ("All domestic tiers h", "all_tier"),
    )
    for label, key in score_rows:
        price_score, volume_score = results.scores[key]
        append(f"{label:<34} {price_score:>8.3f} {volume_score:>8.3f}")
    append(
        "Full minus direct (price): "
        f"{results.scores['all_tier'][0] - results.scores['direct'][0]:+.3f}"
    )
    append(
        "Full minus direct (volume): "
        f"{results.scores['all_tier'][1] - results.scores['direct'][1]:.3f}"
    )
    append("")

    append("Common-mix diagnostic")
    append("---------------------")
    append(
        "Remaining price-rank advantage (full - common mix): "
        f"{results.scores['all_tier'][0] - results.scores['common_mix'][0]:.3f}"
    )
    append("")

    append("Leave-one-out full minus direct differences")
    append("--------------------------------------------")
    append(f"{'Division':<10} {'Price':>10} {'Volume':>10}")
    for (division, price_difference), (_, volume_difference) in zip(
        results.loo_price, results.loo_volume
    ):
        append(
            f"{division:<10} {price_difference:>+10.3f} {volume_difference:>+10.3f}"
        )
    price_loo_values = [value for _, value in results.loo_price]
    volume_loo_values = [value for _, value in results.loo_volume]
    append(
        f"Price range: {min(price_loo_values):+.3f} to {max(price_loo_values):+.3f}; "
        f"Volume range: {min(volume_loo_values):+.3f} to "
        f"{max(volume_loo_values):+.3f}"
    )
    append(
        "Volume difference negative in every omission: "
        f"{'yes' if all(value < 0.0 for value in volume_loo_values) else 'no'}"
    )
    append("")

    append("Annual price windows (direct, all tiers, difference)")
    append("-----------------------------------------------------")
    append(f"{'Window':<18} {'Direct':>8} {'All tiers':>10} {'Difference':>11}")
    for later_year, earlier_year, direct_score, all_score, difference in results.windows:
        append(
            f"{later_year} vs {earlier_year:<10} "
            f"{direct_score:>8.3f} {all_score:>10.3f} {difference:>+11.3f}"
        )
    append("")

    append("Food and printing")
    append("-----------------")
    append(
        f"{'Division':<14} {'Direct share':>12} {'All-tier':>10} "
        f"{'Direct rank -> full rank':>25} {'Observed price rise and rank':>30}"
    )
    append(
        f"{'Food C10':<14} {results.food_direct_share:>11.2f}% "
        f"{results.food_all_tier_sensitivity:>9.2f}% "
        f"{results.food_direct_rank:>10} -> {results.food_full_rank:<6} "
        f"{results.food_price_rise:>19.2f}%, {results.food_price_rank}th"
    )
    append(
        f"{'Printing C18':<14} {results.printing_direct_share:>11.2f}% "
        f"{results.printing_all_tier_sensitivity:>9.2f}% "
        f"{results.printing_direct_rank:>7} -> {results.printing_full_rank:<6} "
        f"{results.printing_price_rise:>16.2f}%, {results.printing_price_rank}th"
    )
    append("")

    append("Immediate-supplier decomposition and observed prices")
    append("----------------------------------------------------")
    append(
        "Agriculture share of food indirect exposure: "
        f"{results.agriculture_indirect_share * 100.0:.1f}%"
    )
    append(
        "Paper share of printing indirect exposure: "
        f"{results.paper_indirect_share * 100.0:.1f}%"
    )
    append(f"Paper C17 price rise 2022 vs 2021: {results.paper_price_rise:.2f}%")
    append(
        f"Utility D35 price rise 2022 vs 2021: {results.utility_price_rise:.2f}%"
    )
    append(
        f"Food C10 all-tier coefficient per euro: "
        f"{results.food_all_tier_coefficient:.5f}"
    )
    append(
        "Food modelled cost pressure: "
        f"{results.food_all_tier_coefficient:.5f} * "
        f"{results.utility_price_rise:.2f}% = about {results.food_pressure:.3f} "
        "percentage points"
    )
    append("")

    checks = build_published_checks(results)
    append("Published-number comparison (handoff sections 2-3)")
    append("--------------------------------------------------")
    append(
        f"{'Quantity':<62} {'Observed':>12} {'Published':>12} {'Status':<8}"
    )
    failures = 0
    for check in checks:
        status = "ok" if check.matches else "MISMATCH"
        if not check.matches:
            failures += 1
        append(
            f"{check.label:<62} {check.observed:>12} {check.published:>12} {status:<8}"
        )
    for check in checks:
        if not check.matches:
            append(
                f"MISMATCH {check.label}: observed {check.observed}, "
                f"published {check.published}; cause: {check.cause}"
            )
    append("")
    if failures:
        append(f"Published-number comparison: {failures} mismatch(es)")
    else:
        append(f"Published-number comparison: all {len(checks)} checks ok")
    return "\n".join(lines)


def main() -> int:
    """Run the pilot, print the report, and return 0 only on a clean match."""

    try:
        results = compute_results()
        report = format_report(results)
        checks = build_published_checks(results)
    except Exception as error:  # top-level boundary: report failure loudly
        print(f"pilot failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    print(report)
    return 0 if all(check.matches for check in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
