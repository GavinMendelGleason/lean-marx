#!/usr/bin/env python3
"""Independently verify the product-35 all-tier exposure computation.

Reads only the stored Statistics Austria tables and computes the all-tier
exposure vector ``h`` two independent ways: by summing the Neumann path series
``d + B^T d + (B^T)^2 d + ...`` and from the official table-34 inverse row
normalised by its diagonal entry.  Prints a deterministic check report and
exits 0 only when every check passes.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.austria_stress.common import (
    load_product_table,
    manufacturing_crosswalk,
)

EXTRACT_DIR = Path(__file__).resolve().parent / "extracts" / "statistik_austria"
TABLE32_PATH = EXTRACT_DIR / "E_tab32.xlsx"
TABLE34_PATH = EXTRACT_DIR / "E_tab34.xlsx"

UTILITY_PRODUCT_CODE = "35"
FOOD_DIVISION = "C10"
PRINTING_DIVISION = "C18"

TERM_TOLERANCE = 1e-18
MAX_PATH_TERMS = 10000
PATH_RECURRENCE_THRESHOLD = 1e-12
OFFICIAL_RECURRENCE_THRESHOLD = 1e-10  # published table-34 coefficients are rounded
DISCREPANCY_THRESHOLD = 7e-11
PUBLISHED_SPECTRAL_RADIUS = 0.616


def _path_sum(B: np.ndarray, d: np.ndarray) -> tuple[np.ndarray, int, float, bool]:
    """Sum ``d + B^T d + (B^T)^2 d + ...`` until terms fall below tolerance."""

    term = np.asarray(d, dtype=np.float64).copy()
    total = term.copy()
    terms = 1
    converged = float(np.max(np.abs(term))) < TERM_TOLERANCE
    while not converged and terms < MAX_PATH_TERMS:
        term = B.T @ term
        total += term
        terms += 1
        converged = float(np.max(np.abs(term))) < TERM_TOLERANCE
    final_term_max = float(np.max(np.abs(term)))
    return total, terms, final_term_max, converged


def _check(
    results: list[tuple[str, bool, str, str, str]],
    name: str,
    passed: bool,
    observed: str,
    operator: str,
    threshold: str,
) -> None:
    results.append((name, passed, observed, operator, threshold))


def compute_check_report() -> tuple[list[str], bool]:
    """Run every verification check and return report lines and success status."""

    table32 = load_product_table(TABLE32_PATH)
    table34 = load_product_table(TABLE34_PATH)
    codes = table32.product_codes
    if table34.product_codes != codes:
        raise ValueError("stored tables 32 and 34 have different product codes")

    matches = [index for index, code in enumerate(codes) if code == UTILITY_PRODUCT_CODE]
    if len(matches) != 1:
        raise ValueError(
            f"expected exactly one product code {UTILITY_PRODUCT_CODE!r}, found {matches}"
        )
    utility_index = matches[0]
    other_indices = tuple(i for i in range(len(codes)) if i != utility_index)
    other_position = {full: position for position, full in enumerate(other_indices)}

    A = table32.coefficients
    B = A[np.ix_(other_indices, other_indices)]
    d = A[utility_index, other_indices]
    identity = np.eye(len(other_indices))

    h_path, terms, final_term_max, converged = _path_sum(B, d)
    path_residual = float(np.max(np.abs((identity - B.T) @ h_path - d)))

    L = table34.coefficients
    l_ee = float(L[utility_index, utility_index])
    h_inv = L[utility_index, other_indices] / l_ee
    official_residual = float(np.max(np.abs((identity - B.T) @ h_inv - d)))

    discrepancy = float(np.max(np.abs(h_path - h_inv)))
    spectral_radius = float(np.max(np.abs(np.linalg.eigvals(A))))

    crosswalk = manufacturing_crosswalk(codes)
    food_position = other_position[crosswalk[FOOD_DIVISION]]
    printing_position = other_position[crosswalk[PRINTING_DIVISION]]
    food_h_path = float(h_path[food_position])
    food_h_inv = float(h_inv[food_position])
    printing_h_path = float(h_path[printing_position])
    printing_h_inv = float(h_inv[printing_position])
    food_difference = abs(food_h_path - food_h_inv)
    printing_difference = abs(printing_h_path - printing_h_inv)

    checks: list[tuple[str, bool, str, str, str]] = []
    _check(
        checks,
        "Path-sum convergence within 10000 terms",
        converged,
        f"{final_term_max:.6e}",
        "<",
        f"{TERM_TOLERANCE:.0e} (terms={terms})",
    )
    _check(
        checks,
        "Path-sum recurrence residual at most 1e-12",
        path_residual <= PATH_RECURRENCE_THRESHOLD,
        f"{path_residual:.6e}",
        "<=",
        f"{PATH_RECURRENCE_THRESHOLD:.0e}",
    )
    _check(
        checks,
        "Official-inverse recurrence residual below 1e-10",
        official_residual <= OFFICIAL_RECURRENCE_THRESHOLD,
        f"{official_residual:.3e}",
        "<",
        f"{OFFICIAL_RECURRENCE_THRESHOLD:.0e}",
    )
    _check(
        checks,
        "Table 34 max absolute discrepancy below 7e-11",
        discrepancy < DISCREPANCY_THRESHOLD,
        f"{discrepancy:.3e}",
        "<",
        f"{DISCREPANCY_THRESHOLD:.0e}",
    )
    _check(
        checks,
        "Spectral radius of A",
        f"{spectral_radius:.3f}" == f"{PUBLISHED_SPECTRAL_RADIUS:.3f}" and spectral_radius < 1.0,
        f"{spectral_radius:.3f} (full {spectral_radius:.15f})",
        "matches rounded",
        f"{PUBLISHED_SPECTRAL_RADIUS:.3f} and < 1",
    )
    _check(
        checks,
        f"Food {FOOD_DIVISION} h path-sum vs official-inverse",
        food_difference < DISCREPANCY_THRESHOLD,
        f"{food_difference:.3e}",
        "<",
        f"{DISCREPANCY_THRESHOLD:.0e} (h_path={food_h_path:.12f}, h_inv={food_h_inv:.12f})",
    )
    _check(
        checks,
        f"Printing {PRINTING_DIVISION} h path-sum vs official-inverse",
        printing_difference < DISCREPANCY_THRESHOLD,
        f"{printing_difference:.3e}",
        "<",
        f"{DISCREPANCY_THRESHOLD:.0e} (h_path={printing_h_path:.12f}, h_inv={printing_h_inv:.12f})",
    )

    lines: list[str] = [
        "Austria energy-stress independent verification",
        "==============================================",
        f"Table 32 product codes: {len(codes)}",
        f"Table 34 product codes: {len(table34.product_codes)}",
        f"Product {UTILITY_PRODUCT_CODE} index: {utility_index}",
        f"Remaining products N: {len(other_indices)}",
        f"Table 34 L[e,e]: {l_ee:.10f}",
        f"Path-sum terms: {terms}",
        f"Path-sum final term max abs: {final_term_max:.6e}",
        f"Path-sum h Food {FOOD_DIVISION}: {food_h_path:.12f} ({food_h_path * 100.0:.10f}%)",
        f"Path-sum h Printing {PRINTING_DIVISION}: {printing_h_path:.12f} ({printing_h_path * 100.0:.10f}%)",
        f"Official-inverse h Food {FOOD_DIVISION}: {food_h_inv:.12f} ({food_h_inv * 100.0:.10f}%)",
        f"Official-inverse h Printing {PRINTING_DIVISION}: {printing_h_inv:.12f} ({printing_h_inv * 100.0:.10f}%)",
        "",
        "Checks",
        "------",
    ]
    failed_names: list[str] = []
    for name, passed, observed, operator, threshold in checks:
        status = "PASS" if passed else "FAIL"
        suffix = " ok" if passed else ""
        lines.append(
            f"{status} {name}: {observed} {operator} {threshold}{suffix}"
        )
        if not passed:
            failed_names.append(name)
    lines.append("")
    if failed_names:
        lines.append(f"Overall status: FAIL ({len(failed_names)} failing checks)")
        lines.append(f"Failing checks: {', '.join(failed_names)}")
    else:
        lines.append(f"Overall status: PASS ({len(checks)} checks)")
    lines.append(f"Exit code: {1 if failed_names else 0}")
    return lines, not failed_names


def main() -> int:
    lines, passed = compute_check_report()
    print("\n".join(lines))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
