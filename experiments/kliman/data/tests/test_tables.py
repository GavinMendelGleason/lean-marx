"""The public parser validates codes, inverse, scaling and denominators offline."""

from __future__ import annotations

from pathlib import Path
import importlib.util
import math
import sys

sys.dont_write_bytecode = True

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
TABLES_PATH = ROOT / "experiments" / "kliman" / "data" / "tables.py"
FORBIDDEN_KEYS = {"score", "correlation", "control", "p_value", "result"}


def load_tables_module():
    spec = importlib.util.spec_from_file_location("kliman_tables_validation", TABLES_PATH)
    assert spec is not None and spec.loader is not None, "could not create import spec for tables.py"
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def require_close(actual, expected, message: str, rtol: float = 1e-12, atol: float = 0.0) -> None:
    assert np.allclose(actual, expected, rtol=rtol, atol=atol), message


def check_forbidden_keys(value, path: str = "") -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            assert key not in FORBIDDEN_KEYS, f"forbidden score/result key {key!r} at {path or '<root>'}"
            check_forbidden_keys(item, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            check_forbidden_keys(item, f"{path}[{index}]")


def forbidden_key_rejected(value) -> bool:
    try:
        check_forbidden_keys(value)
    except AssertionError:
        return True
    return False


def verify_forbidden_key_detector() -> None:
    assert not forbidden_key_rejected({"schema_version": 1, "extracts": []}), (
        "forbidden-key detector must accept a report dict with no forbidden keys"
    )
    for key in sorted(FORBIDDEN_KEYS):
        assert forbidden_key_rejected({key: 1}), (
            f"forbidden-key detector failed to reject top-level key {key!r}"
        )
        assert forbidden_key_rejected({"extracts": [{"nested": {key: 1}}]}), (
            f"forbidden-key detector failed to reject nested key {key!r}"
        )


def main() -> int:
    module = load_tables_module()
    tables = module.load_tables()
    report = module.build_validation_report()
    stored = module.load_validation_report()
    rebuilt = module.build_validation_report()

    codes = tables.codes
    assert len(codes) == 74, f"expected 74 CPA codes, got {len(codes)}"
    assert len(set(codes)) == 74, "CPA codes must be unique"
    assert all(isinstance(code, str) and code == code.strip() for code in codes), (
        "CPA codes must be trimmed strings"
    )
    leading = {"01", "02", "03", "05-07", "08-09"}
    assert leading.issubset(set(codes)), f"leading-zero CPA codes missing: {leading - set(codes)}"
    assert "11-12" in codes and "19" in codes, "combined groups 11-12 and 19 must be present"

    code_match = report["code_match"]
    assert code_match["product_count"] == 74, "report product_count must be 74"
    assert code_match["unique_count"] == 74, "report unique_count must be 74"
    assert code_match["all_codes"] == list(codes), "report all_codes must match loaded table codes"
    expected_axes = {
        "table27_rows",
        "table29_rows",
        "table29_columns",
        "table32_rows",
        "table32_columns",
        "table34_rows",
        "table34_columns",
    }
    axis_matches = code_match["axis_matches"]
    assert set(axis_matches) == expected_axes, (
        f"axis_matches keys must be {sorted(expected_axes)}, got {sorted(axis_matches)}"
    )
    assert all(axis_matches[name] is True for name in expected_axes), (
        f"all axis matches across tables 27/29/32/34 must be true: {axis_matches}"
    )
    assert code_match["both_axes_verified"] is True, "both axes must be verified"
    assert code_match["cross_table_verified"] is True, "cross-table code match must be verified"
    assert code_match["all_tables_match"] is True, "all tables must match"
    assert code_match["leading_zeroes_preserved"] is True, "leading zeroes must be preserved"
    assert code_match["includes_11_12"] is True and code_match["includes_19"] is True, (
        "report must confirm 11-12 and 19 inclusion"
    )
    assert set(code_match["leading_zero_codes"]) == leading, (
        f"report leading_zero_codes must be {sorted(leading)}"
    )

    # Inverse error against table 34.
    recomputed_error = float(np.max(np.abs(tables.L - tables.official_inverse)))
    assert recomputed_error < 1e-7, f"inverse max abs error {recomputed_error} must be < 1e-7"
    inverse = report["inverse_check"]
    assert inverse["passed"] is True, "inverse_check.passed must be true"
    assert inverse["threshold"] == 1e-7, "inverse_check.threshold must be 1e-7"
    assert math.isclose(
        float(inverse["max_abs_error"]), recomputed_error, rel_tol=1e-12, abs_tol=1e-15
    ), (
        f"recorded inverse error {inverse['max_abs_error']} must equal recomputed {recomputed_error}"
    )

    # Thousands scaling and coefficient identity.
    scaling = report["thousands_scaling_check"]
    assert scaling["table27"]["unit"] == "1000 h", "table27 unit must be 1000 h"
    assert scaling["table27"]["conversion_factor"] == 1000, "table27 conversion factor must be 1000"
    assert scaling["table27"]["checks_passed"] is True, "table27 scaling checks must pass"
    assert scaling["table29"]["unit"] == "1000 €", "table29 unit must be 1000 €"
    assert scaling["table29"]["conversion_factor"] == 1000, "table29 conversion factor must be 1000"
    assert scaling["table29"]["checks_passed"] is True, "table29 scaling checks must pass"
    assert scaling["hours_per_euro"]["all_positive"] is True, "hours per euro must be positive"

    A_expected = tables.table29_D_raw / tables.table29_row94_raw[np.newaxis, :]
    assert np.allclose(tables.A, A_expected, rtol=0.0, atol=1e-9), "A must equal D / P"
    assert scaling["table29"]["A_equals_D_over_P_passed"] is True, (
        "report must record A equals D / P check passed"
    )
    assert float(scaling["table29"]["A_equals_D_over_P_max_abs_error"]) <= 1e-9, (
        "A equals D/P max abs error must be within 1e-9"
    )

    # Denominators all positive and available for all 74 products.
    denominators = report["denominators"]
    expected_denominators = ("P", "h", "employee_hours", "C0", "C_tax", "C_imp")
    assert set(denominators) == set(expected_denominators), (
        f"denominator keys must be {expected_denominators}, got {sorted(denominators)}"
    )
    for name in expected_denominators:
        entry = denominators[name]
        assert entry["available_count"] == 74, f"{name}: available_count must be 74"
        assert entry["nonpositive_codes"] == [], f"{name}: nonpositive_codes must be empty"
        assert entry["unavailable_codes"] == [], f"{name}: unavailable_codes must be empty"
        assert entry["missing_count"] == 0, f"{name}: missing_count must be 0"
        assert entry["all_positive_and_available"] is True, (
            f"{name}: all_positive_and_available must be true"
        )
    for array in (
        tables.P_euros,
        tables.h_hours,
        tables.employee_hours,
        tables.C0,
        tables.C_tax,
        tables.C_imp,
    ):
        assert bool(np.all(array > 0)), "all denominators must be positive for all 74 products"

    # Zero self-employed hours recorded, 21 products, zero imputation contribution.
    zero_mask = tables.self_employed_hours == 0
    zero_codes = [code for code, is_zero in zip(codes, zero_mask) if is_zero]
    assert len(zero_codes) == 21, f"expected 21 zero self-employed products, got {len(zero_codes)}"
    assert report["zero_self_employed_hours_count"] == 21, (
        "report zero_self_employed_hours_count must be 21"
    )
    assert report["zero_self_employed_hours"] == zero_codes, (
        "report zero self-employed codes must match loaded table"
    )
    assert report["zero_self_employed_hours_zero_imputation_contribution"] is True, (
        "zero self-employed hours must have zero imputation contribution"
    )
    assert bool(np.all(tables.impute_comp[zero_mask] == 0)), (
        "imputation contribution must be zero where self-employed hours are zero"
    )

    # Report contents, equality and no-scores boundary.
    assert report["contains_scores"] is False, "report contains_scores must be false"
    verify_forbidden_key_detector()
    check_forbidden_keys(report)
    assert stored == report, "stored validation_report.json must equal build_validation_report()"
    assert rebuilt == report, "repeated build_validation_report() must be deterministic"

    # Derived formula spot checks from the raw tables.
    require_close(tables.P_euros, tables.table29_row94_raw * 1000.0, "P must equal row94 * 1000")
    require_close(tables.h_hours, tables.table27_total_raw * 1000.0, "h must equal table27 col11 * 1000")
    require_close(tables.ell, tables.h_hours / tables.P_euros, "ell must equal h / P")
    require_close(tables.G, tables.L.T, "G must equal L.T")
    require_close(tables.v, tables.G @ tables.ell, "v must equal G @ ell")
    require_close(tables.H, tables.P_euros * tables.v, "H must equal P * v")
    expected_C0 = (
        tables.table29_row86_raw
        + tables.table29_row87_raw
        + tables.table29_row88_raw
        + tables.table29_row91_raw
    ) * 1000.0
    require_close(tables.C0, expected_C0, "C0 must equal (row86 + row87 + row88 + row91) * 1000")
    expected_C_tax = expected_C0 + (
        tables.table29_row89_raw + tables.table29_row90_raw
    ) * 1000.0
    require_close(tables.C_tax, expected_C_tax, "C_tax must equal C0 + (row89 + row90) * 1000")
    expected_impute = (
        ((tables.table29_row87_raw + tables.table29_row88_raw) * 1000.0 / tables.employee_hours)
        * tables.self_employed_hours
    )
    require_close(tables.impute_comp, expected_impute, "impute_comp must match design formula")
    require_close(tables.C_imp, expected_C0 + expected_impute, "C_imp must equal C0 + impute_comp")
    require_close(
        tables.net_production_taxes,
        (tables.table29_row89_raw + tables.table29_row90_raw) * 1000.0,
        "net production taxes must equal (row89 + row90) * 1000",
    )
    require_close(
        tables.operating_surplus_net,
        tables.table29_row92_raw * 1000.0,
        "operating surplus must equal row92 * 1000",
    )

    print(
        "ok: tables.py matches all 74 CPA codes, table-34 inverse error < 1e-7, "
        "1000 scaling, positive denominators, 21 zero self-employed hours and frozen report"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
